# trace: NFR-SC-04, NFR-SC-03, NFR-SC-05, NFR-SC-16, NFR-SC-22, NFR-OM-18, FR-001, FR-002, FR-004, FR-011, FR-020
# trace: FR-021, FR-022, FR-024, FR-030, FR-031, FR-032, FR-033, FR-040, FR-041, FR-043, FR-060
# trace: DES-008, DES-010, IF-001, IF-002, IF-003, IF-007, IF-010, IF-011, IF-013, IF-015, IF-016, IF-017, IF-020
# trace: IF-021, IF-023, IF-027, IF-028, IF-029, CMP-001, CMP-013, CMP-015, EC-015, EC-026, EC-032, EC-033, EC-034
# trace: EC-035, EC-036, EC-037, CMP-011, CMP-012
"""GAP_FILL（結合試験 visit 3 / round 9 で追加）：NUL（U+0000）を含む入力の結合試験（DES-010 NUL 検証方針①〜⑦）。

追加理由：Security Review の DAST トリアージ観察 SEC-DAST-TRIAGE-OBS-01（検索条件の NUL で 500）を起点に、
Architecture が DES-008「NUL（U+0000）を含む入力の扱い」（EC-032〜EC-037）と DES-010 の NUL 検証方針を確定した。
DES-010 は「結合試験で同じ入力の API と画面が同じ判定・通知内容になること」を求めるが、開始時（INITIAL）の
結合ケースには NUL を含む入力のケースがなかった。単体試験からの引継ぎ SR-UT8-OBS-02（Authorization・csrftoken・
submission_token の NUL）と SR-UT8-OBS-03（NUL を含む管理者検索での未ログイン 401・購入者 403 の先行）も含める。

期待値は要件・確定設計から導く。NFR-SC-04：全外部入力をシステムが検証し、攻撃文字列に対して入力エラーまたは
通常の処理で DB 操作のエラーを0件とする。FR-002／BR-UC-002-002：ログインはメールアドレスの形式を検証せず、
該当利用者なしは認証失敗＋監査ログ。EC-033：検索条件の NUL は 200 の0件（UI-30 の0件メッセージ）。
EC-034：形式の定まった項目は既存の判定・既存の理由（NUL 専用の文言にしない）。EC-035：保存される自由文字列は
項目別の文言で入力エラー、初期データは文字種の違反。EC-036：パスワードは NUL を判定しない。EC-037：ヘッダー・
Cookie・パス・戻り先・トークンは既存の扱いで 500 にしない。製品の現在の挙動を正解と仮定しない。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from _helpers import (
    DEFAULT_PASSWORD,
    SHIPPING,
    anonymous_api,
    api_for,
    csrf_of,
    error_of,
    fields_of,
    make_coupon,
    messages_of,
    new_client,
    place_order,
    screen_client_for,
    screen_login,
    screen_post,
    set_status,
    stock_of,
    text_of,
)

NUL = "\x00"
SEED = Path(__file__).resolve().parent / "fixtures" / "it_seed.json"
AUTH_FAILURE = "メールアドレスまたはパスワードが正しくありません。"
FIELD_ERROR = re.compile(r'<p class="field-error" id="([a-z0-9-]+)-error">(.*?)</p>', re.S)
MESSAGE_ERROR = re.compile(r'<p class="message message-error"[^>]*>(.*?)</p>', re.S)
MESSAGE_ITEMS = re.compile(r'<ul class="message-items">(.*?)</ul>', re.S)


# trace: NFR-SC-04, DES-010
def _reasons(result):
    """API の結果を (status, {field: reason}) にする（400 以外は reasons=None）。"""

    status, body = result
    if status != 400:
        return status, None
    assert error_of(body) == "VALIDATION_ERROR", body
    return status, {item["field"]: item["reason"] for item in body["error"]["details"]}


# trace: NFR-SC-04, IF-028, DES-010
def _screen_errors(response):
    """画面の通知内容（項目近傍の理由・エラーメッセージ・検索条件の誤り一覧）を取り出す（入力値の再表示は除く）。"""

    html = text_of(response)
    items = [re.findall(r"<li>(.*?)</li>", block, re.S) for block in MESSAGE_ITEMS.findall(html)]
    return response.status_code, sorted(FIELD_ERROR.findall(html)), MESSAGE_ERROR.findall(html), items


# trace: NFR-SC-04, DES-010
def _no_server_error(app_logs):
    """500 応答・DB 操作のエラー（DataError）のログが出ていないこと（DES-010 NUL 検証方針の共通条件）。"""

    text = app_logs.text()
    records = app_logs.records()
    assert "DataError" not in text and "null character" not in text.lower()
    assert [r for r in records if r.get("level") in ("ERROR", "CRITICAL") or r.get("log_type") == "error"] == []


# trace: FR-060, DES-010
def _load(path, reset=False):
    from io import StringIO

    from django.core.management import call_command
    from django.core.management.base import CommandError

    out = StringIO()
    try:
        call_command("load_initial_data", str(path), reset=reset, stdout=out)
        return 0, out.getvalue()
    except CommandError as error:
        return error.returncode, str(error)


# trace: FR-060, DES-010
def _seed_variant(tmp_path, name, mutate):
    document = json.loads(SEED.read_text(encoding="utf-8"))
    mutate(document)
    path = tmp_path / name
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return path


# ---------------------------------------------------------------- ① ログインのメールアドレス（EC-032）


# trace: FR-002, NFR-SC-04, NFR-SC-22, IF-003, IF-028, CMP-012, EC-032, DES-008
@pytest.mark.django_db
def test_login_with_nul_email_is_authentication_failure_on_api_and_screen(clock, buyer, app_logs):
    # 検証する受入条件・関連設計: GAP_FILL（DES-010 NUL 検証方針①）, EC-032, IF-003, IF-028, BR-UC-002-002
    from accounts.models import ApiToken, AuditLog

    def failures():
        return list(AuditLog.objects.filter(event_type="login_failure").values_list("result", "user_id"))

    api = anonymous_api()
    unknown = api.post("/api/auth/login", {"email": "nobody@example.com", "password": "Wrong1Password"})
    assert unknown[0] == 401 and len(failures()) == 1
    for email in ("nul" + NUL + "user@example.com", NUL, " BUYER1" + NUL + "@Example.COM ",
                  "buyer1@example.com" + NUL):
        before = len(failures())
        result = api.post("/api/auth/login", {"email": email, "password": DEFAULT_PASSWORD})
        # 利用者なしと同じ認証失敗（区別できない）：401 INVALID_CREDENTIALS、監査ログ login_failure（user_id なし）を1件
        assert result == unknown, repr(email)
        assert failures()[before:] == [("failure", None)], repr(email)
    # 未入力との組合せは従来どおり 400（未入力の項目だけ。監査ログなし）
    before = len(failures())
    status, body = api.post("/api/auth/login", {"email": NUL, "password": ""})
    assert status == 400 and fields_of(body) == ["password"]
    status, body = api.post("/api/auth/login", {"email": "   ", "password": "Pass" + NUL + "word1"})
    assert status == 400 and fields_of(body) == ["email"]
    assert len(failures()) == before
    # 画面（SCR-004）：認証失敗の文言とメールアドレスの保持、ログイン状態を開始しない、監査ログ1件
    client = new_client()
    email = "nul" + NUL + "user@example.com"
    response = screen_login(client, email, DEFAULT_PASSWORD)
    html = text_of(response)
    assert response.status_code == 200 and AUTH_FAILURE in html
    assert 'value="' + email + '"' in html and DEFAULT_PASSWORD not in html
    assert failures()[before:] == [("failure", None)]
    assert client.get("/cart/").status_code == 302
    before = len(failures())
    response = screen_login(client, NUL, "")
    errors = dict(FIELD_ERROR.findall(text_of(response)))
    assert response.status_code == 200 and errors == {"login-password": "パスワードを入力してください。"}
    assert len(failures()) == before and ApiToken.objects.count() == 0
    _no_server_error(app_logs)


# ---------------------------------------------------------------- ② パスワード（EC-036）


# trace: FR-001, FR-002, FR-060, NFR-SC-16, IF-002, IF-003, IF-027, IF-028, EC-036, DES-008
@pytest.mark.django_db
def test_passwords_containing_nul_are_registered_and_logged_in(clock, tmp_path, app_logs):
    # 検証する受入条件・関連設計: GAP_FILL（DES-010 NUL 検証方針②）, EC-036, IF-002, IF-003, IF-027
    from accounts.models import User

    api = anonymous_api()
    password = "Abc" + NUL + "defg1"
    status, body = api.post("/api/auth/register", {"email": "nul.pw@example.com", "password": password,
                                                   "password_confirmation": password, "name": "NUL 確認"})
    assert status == 201 and body["email"] == "nul.pw@example.com"
    stored = User.objects.get(email="nul.pw@example.com").password
    assert NUL not in stored and password not in stored
    assert api.post("/api/auth/login", {"email": "nul.pw@example.com", "password": password})[0] == 200
    assert api.post("/api/auth/login", {"email": "nul.pw@example.com", "password": "Abcdefg1"})[0] == 401
    # 要件の条件だけで判定する（NUL を理由に加えない）：短すぎる・確認の不一致は従来の理由
    short = _reasons(api.post("/api/auth/register", {"email": "s1@example.com", "password": "A" + NUL + "b1",
                                                     "password_confirmation": "A" + NUL + "b1", "name": "短"}))
    reference = _reasons(api.post("/api/auth/register", {"email": "s2@example.com", "password": "Aab1",
                                                         "password_confirmation": "Aab1", "name": "短"}))
    assert short == reference and set(short[1]) == {"password"}
    status, body = api.post("/api/auth/register", {"email": "s3@example.com", "password": password,
                                                   "password_confirmation": "Abcdefg1", "name": "不一致"})
    assert status == 400 and fields_of(body) == ["password_confirmation"]
    # 画面（SCR-003→SCR-004）でも同じパスワードで登録・ログインできる
    client = new_client()
    screen_password = "Scr" + NUL + "een12345"
    response = screen_post(client, "/register/", "/register/", {"email": "nul.screen@example.com",
                                                                "password": screen_password,
                                                                "password_confirmation": screen_password,
                                                                "name": "画面 NUL"})
    assert response.status_code == 302 and response["Location"] == "/login/"
    response = screen_login(client, "nul.screen@example.com", screen_password)
    assert response.status_code == 302 and response["Location"] == "/"
    assert client.get("/cart/").status_code == 200
    # 初期データ（IF-027）の利用者のパスワードも同様に投入でき、記載したパスワードでログインできる
    seed_password = "SeedBuy3r" + NUL + "Pass"

    def nul_password(document):
        document["users"][1]["password"] = seed_password

    code, output = _load(_seed_variant(tmp_path, "nul-password.json", nul_password))
    assert code == 0 and "初期データ一括投入に成功しました" in output and NUL not in output
    status, body = anonymous_api().post("/api/auth/login", {"email": "seed.buyer@example.com",
                                                             "password": seed_password})
    assert status == 200 and body["user"]["role"] == "buyer"
    _no_server_error(app_logs)


# ---------------------------------------------------------------- ③ 検索条件（EC-033）


# trace: FR-011, FR-040, FR-041, NFR-SC-04, NFR-SC-03, IF-007, IF-020, IF-021, IF-028, IF-029, EC-033, DES-008
@pytest.mark.django_db
def test_search_conditions_with_nul_return_zero_results_on_api_and_screen(clock, buyer, admin, catalog_data,
                                                                          app_logs):
    # 検証する受入条件・関連設計: GAP_FILL（DES-010 NUL 検証方針③、SR-UT8-OBS-03）, EC-033, UI-30
    place_order(api_for(buyer), catalog_data["mug_blue"], 1)
    anon, buyer_api, admin_api = anonymous_api(), api_for(buyer), api_for(admin)
    # 正の対照（NUL なしでは該当あり）
    assert anon.get("/api/products?keyword=Mug")[1]["total_count"] >= 1
    assert admin_api.get("/api/admin/skus?sku=MUG")[1]["total_count"] == 2
    assert admin_api.get("/api/admin/orders?buyer_email=buyer1")[1]["total_count"] == 1

    def empty(page, size):
        return {"results": [], "page": page, "page_size": size, "total_count": 0, "total_pages": 0}

    for path, size in (("/api/products?keyword=Mug%00", 20), ("/api/products?keyword=%00", 20),
                       ("/api/admin/skus?sku=MUG%00", 50), ("/api/admin/skus?product_name=Stone%00Mug", 50),
                       ("/api/admin/orders?buyer_email=buyer1%00", 20)):
        caller = admin_api if path.startswith("/api/admin") else anon
        assert caller.get(path) == (200, empty(1, size)), path
        assert caller.get(path + "&page=3") == (200, empty(3, size)), path
    # 入力エラーがあれば NUL の有無にかかわらず従来どおり 400（NUL を理由に加えない）
    pairs = (
        (anon, "/api/products?keyword=" + "k" * 50 + "%00", "/api/products?keyword=" + "k" * 51),
        (anon, "/api/products?keyword=Mug%00&page=0", "/api/products?keyword=Mug&page=0"),
        (anon, "/api/products?keyword=Mug%00&category_id=999999", "/api/products?keyword=Mug&category_id=999999"),
        (admin_api, "/api/admin/skus?sku=" + "s" * 32 + "%00", "/api/admin/skus?sku=" + "s" * 33),
        (admin_api, "/api/admin/skus?product_name=" + "p" * 100 + "%00", "/api/admin/skus?product_name=" + "p" * 101),
        (admin_api, "/api/admin/skus?sku=M%00&supplier_id=999999", "/api/admin/skus?sku=M&supplier_id=999999"),
        (admin_api, "/api/admin/orders?buyer_email=" + "e" * 254 + "%00", "/api/admin/orders?buyer_email=" + "e" * 255),
        (admin_api, "/api/admin/orders?buyer_email=b%00&status=lost", "/api/admin/orders?buyer_email=b&status=lost"),
    )
    for caller, with_nul, reference in pairs:
        result, expected = _reasons(caller.get(with_nul)), _reasons(caller.get(reference))
        assert result == expected and result[0] == 400, with_nul
        assert all("使用できない文字" not in reason for reason in result[1].values()), with_nul
    # 管理者照会：未ログイン 401・購入者 403 が入力判定・NUL の扱いより先（SR-UT8-OBS-03）
    for path in ("/api/admin/skus?sku=%00", "/api/admin/skus?product_name=%00&page=0",
                 "/api/admin/orders?buyer_email=%00", "/api/admin/orders?buyer_email=%00&status=lost"):
        status, body = anon.get(path)
        assert status == 401 and error_of(body) == "AUTHENTICATION_REQUIRED", path
        status, body = buyer_api.get(path)
        assert status == 403 and error_of(body) == "PERMISSION_DENIED", path
    # 画面：該当0件の通常表示（UI-30）。キーワードは入力値のまま自動エスケープで表示
    page = new_client().get("/", {"keyword": "<b>" + NUL})
    html = text_of(page)
    assert page.status_code == 200 and "該当する商品はありません。" in html and "Stone Mug" not in html
    assert "&lt;b&gt;" in html and "<b>" + NUL not in html and MESSAGE_ERROR.findall(html) == []
    long_keyword = _screen_errors(new_client().get("/", {"keyword": "k" * 50 + NUL}))
    assert long_keyword == _screen_errors(new_client().get("/", {"keyword": "k" * 51}))
    assert "キーワード：キーワードは50文字以内で入力してください。" in long_keyword[2]
    staff = screen_client_for(admin)
    no_skus, no_orders = "該当する在庫単位はありません。", "該当する注文はありません。"
    for path, params, message, hidden in (("/admin/skus/", {"sku": "MUG" + NUL}, no_skus, "MUG-BL"),
                                          ("/admin/skus/", {"product_name": "Stone" + NUL}, no_skus, "MUG-BL"),
                                          ("/admin/orders/", {"buyer_email": "buyer1" + NUL}, no_orders,
                                           "buyer1@example.com")):
        response = staff.get(path, params)
        html = text_of(response)
        assert response.status_code == 200 and message in html and hidden not in html, params
        assert MESSAGE_ERROR.findall(html) == [], params
    buyer_screen = screen_client_for(buyer)
    for path, params in (("/admin/skus/", {"sku": NUL}), ("/admin/orders/", {"buyer_email": NUL})):
        response = buyer_screen.get(path, params)
        assert response.status_code == 403 and "権限" in text_of(response), path
        response = new_client().get(path, params)
        assert response.status_code == 302 and response["Location"].startswith("/login/?next="), path
    _no_server_error(app_logs)


# ---------------------------------------------------------------- ④ 形式・値域・選択肢が定められた項目（EC-034）


# trace: NFR-SC-04, FR-001, FR-011, FR-021, FR-022, FR-024, FR-030, FR-031, FR-032, FR-040, FR-041, FR-043, EC-034
@pytest.mark.django_db
def test_format_fields_with_nul_use_existing_field_reasons_on_api_and_screen(clock, buyer, admin, catalog_data,
                                                                            app_logs):
    # 検証する受入条件・関連設計: GAP_FILL（DES-010 NUL 検証方針④）, EC-034, DES-008
    # 関連設計: IF-002, IF-007, IF-010, IF-011, IF-013, IF-015, IF-016, IF-017, IF-020, IF-021, IF-023, IF-028
    from cart.models import Cart, CartItem
    from orders.models import Order, PaymentRecord

    buyer_api, admin_api, anon = api_for(buyer), api_for(admin), anonymous_api()
    order = place_order(buyer_api, catalog_data["board_l"], 1)
    paid = place_order(buyer_api, catalog_data["note_grid"], 1)
    set_status(paid["order_id"], "paid")
    status, cart = buyer_api.post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 2})
    assert status == 200
    item_id = cart["items"][0]["cart_item_id"]
    make_coupon("OK100", value=100)

    # (呼出し, NUL を含む値の要求, 同じ項目の NUL を含まない不備の要求, 項目, 要件の理由（確定しているもの）)
    sku_id = catalog_data["mug_white"].id
    oid, pid = order["order_id"], paid["order_id"]
    api_cases = [
        (anon, ("GET", "/api/products?category_id=%00"), ("GET", "/api/products?category_id=x"), "category_id", None),
        (anon, ("GET", "/api/products?sort=price_asc%00"), ("GET", "/api/products?sort=bogus"), "sort", None),
        (anon, ("GET", "/api/products?page=1%00"), ("GET", "/api/products?page=abc"), "page", None),
        (buyer_api, ("POST", "/api/cart/items", {"sku_id": sku_id, "quantity": "1" + NUL}),
         ("POST", "/api/cart/items", {"sku_id": sku_id, "quantity": "abc"}), "quantity",
         "数量は1以上の整数で入力してください。"),
        (buyer_api, ("POST", "/api/cart/items", {"sku_id": str(sku_id) + NUL, "quantity": 1}),
         ("POST", "/api/cart/items", {"sku_id": "abc", "quantity": 1}), "sku_id", None),
        (buyer_api, ("PATCH", f"/api/cart/items/{item_id}", {"quantity": "3" + NUL}),
         ("PATCH", f"/api/cart/items/{item_id}", {"quantity": "abc"}), "quantity",
         "数量は1以上の整数で入力してください。"),
        (buyer_api, ("POST", "/api/cart/coupon", {"coupon_code": "OK100" + NUL}),
         ("POST", "/api/cart/coupon", {"coupon_code": "OK!100"}), "coupon_code",
         "クーポンコードは英字・数字・ハイフンの20文字以内で入力してください。"),
        (buyer_api, ("POST", "/api/orders", dict(SHIPPING, postal_code="123-4567" + NUL)),
         ("POST", "/api/orders", dict(SHIPPING, postal_code="123-456a")), "postal_code", None),
        (buyer_api, ("POST", "/api/orders", dict(SHIPPING, prefecture_code="13" + NUL)),
         ("POST", "/api/orders", dict(SHIPPING, prefecture_code="ab")), "prefecture_code", None),
        (buyer_api, ("POST", "/api/orders", dict(SHIPPING, phone_number="03-1234-5678" + NUL)),
         ("POST", "/api/orders", dict(SHIPPING, phone_number="03-1234-567a")), "phone_number", None),
        (buyer_api, ("POST", f"/api/orders/{oid}/payment", {"mock_instruction": "approve" + NUL}),
         ("POST", f"/api/orders/{oid}/payment", {"mock_instruction": "maybe"}), "mock_instruction", None),
        (buyer_api, ("GET", "/api/orders?page=1%00"), ("GET", "/api/orders?page=abc"), "page", None),
        (admin_api, ("GET", "/api/admin/skus?supplier_id=1%00"), ("GET", "/api/admin/skus?supplier_id=x"),
         "supplier_id", None),
        (admin_api, ("GET", "/api/admin/skus?low_stock_only=true%00"), ("GET", "/api/admin/skus?low_stock_only=yes"),
         "low_stock_only", None),
        (admin_api, ("GET", "/api/admin/skus?page=1%00"), ("GET", "/api/admin/skus?page=abc"), "page", None),
        (admin_api, ("GET", "/api/admin/orders?order_number=PO-12345678%00"),
         ("GET", "/api/admin/orders?order_number=PO-123"), "order_number", None),
        (admin_api, ("GET", "/api/admin/orders?status=paid%00"), ("GET", "/api/admin/orders?status=lost"), "status",
         None),
        (admin_api, ("GET", "/api/admin/orders?ordered_from=2027-04-01%00"),
         ("GET", "/api/admin/orders?ordered_from=2027-02-30"), "ordered_from", None),
        (admin_api, ("GET", "/api/admin/orders?ordered_to=2027-04-01%00"),
         ("GET", "/api/admin/orders?ordered_to=2027/04/01"), "ordered_to", None),
        (admin_api, ("GET", "/api/admin/orders?page=1%00"), ("GET", "/api/admin/orders?page=abc"), "page", None),
        (admin_api, ("POST", f"/api/admin/orders/{pid}/shipment", {"tracking_number": "TRK-1" + NUL}),
         ("POST", f"/api/admin/orders/{pid}/shipment", {"tracking_number": "a" * 31}), "tracking_number",
         "配送伝票番号は英数字とハイフンの30文字以内で入力してください。"),
        (anon, ("POST", "/api/auth/register", {"email": "nul" + NUL + "@example.com", "password": "Abcdefg1",
                                                "password_confirmation": "Abcdefg1", "name": "形式"}),
         ("POST", "/api/auth/register", {"email": "not-an-email", "password": "Abcdefg1",
                                          "password_confirmation": "Abcdefg1", "name": "形式"}), "email", None),
    ]
    api_reasons = {}
    for caller, with_nul, reference, field, requirement_text in api_cases:
        result = _reasons(caller.json(*with_nul))
        expected = _reasons(caller.json(*reference))
        assert result[0] == 400 and set(result[1]) == {field}, (with_nul[1], field, result)
        assert result == expected, (with_nul[1], field)
        assert "使用できない文字" not in result[1][field], (with_nul[1], field)
        if requirement_text:
            assert result[1][field] == requirement_text, (with_nul[1], field)
        api_reasons[(with_nul[1].split("?")[0], field)] = result[1][field]
    # データを変更しない
    assert CartItem.objects.get(pk=item_id).quantity == 2
    assert Cart.objects.get(buyer=buyer, status="active").coupon_id is None
    assert Order.objects.count() == 2 and PaymentRecord.objects.count() == 0
    assert Order.objects.get(pk=pid).status == "paid" and Order.objects.get(pk=oid).status == "created"
    assert stock_of(catalog_data["mug_white"]) == 3

    # 画面：同じ項目の既存の不備と同じ通知内容（項目近傍の理由・メッセージ）
    client, staff, visitor = screen_client_for(buyer), screen_client_for(admin), new_client()
    detail = f"/products/{catalog_data['mug'].id}/"
    pay_url = f"/orders/{oid}/payment/"
    admin_detail = f"/admin/orders/{pid}/"
    posts = [
        (client, detail, detail + "cart-items", {"sku_id": str(sku_id), "quantity": "1" + NUL},
         {"sku_id": str(sku_id), "quantity": "abc"}, "数量は1以上の整数で入力してください。"),
        (client, "/cart/", f"/cart/items/{item_id}/quantity", {"quantity": "3" + NUL}, {"quantity": "abc"},
         "数量は1以上の整数で入力してください。"),
        (client, "/cart/", "/cart/coupon", {"coupon_code": "OK100" + NUL}, {"coupon_code": "OK!100"},
         "クーポンコードは英字・数字・ハイフンの20文字以内で入力してください。"),
        (client, "/checkout/", "/checkout/", dict(SHIPPING, postal_code="123-4567" + NUL),
         dict(SHIPPING, postal_code="123-456a"), None),
        (client, "/checkout/", "/checkout/", dict(SHIPPING, prefecture_code="13" + NUL),
         dict(SHIPPING, prefecture_code="ab"), None),
        (client, "/checkout/", "/checkout/", dict(SHIPPING, phone_number="03-1234-5678" + NUL),
         dict(SHIPPING, phone_number="03-1234-567a"), None),
        (client, pay_url, pay_url, {"mock_instruction": "approve" + NUL}, {"mock_instruction": "maybe"},
         "模擬決済の結果を選択してください。"),
        (staff, admin_detail, admin_detail + "shipment", {"tracking_number": "TRK-1" + NUL},
         {"tracking_number": "a" * 31}, "配送伝票番号は英数字とハイフンの30文字以内で入力してください。"),
        (visitor, "/register/", "/register/", {"email": "nul" + NUL + "@example.com", "password": "Abcdefg1",
                                               "password_confirmation": "Abcdefg1", "name": "形式"},
         {"email": "not-an-email", "password": "Abcdefg1", "password_confirmation": "Abcdefg1", "name": "形式"},
         None),
    ]
    for actor, form_url, action, with_nul, reference, requirement_text in posts:
        result = _screen_errors(screen_post(actor, form_url, action, with_nul))
        expected = _screen_errors(screen_post(actor, form_url, action, reference))
        assert result == expected and result[0] == 200 and (result[1] or result[2]), (action, with_nul)
        shown = " ".join([text for _, text in result[1]] + result[2])
        assert "使用できない文字" not in shown, action
        if requirement_text:
            assert requirement_text in shown, action
    # 画面と API の理由が同じ（形式の定まった項目）
    checkout = dict(_screen_errors(screen_post(client, "/checkout/", "/checkout/",
                                               dict(SHIPPING, postal_code="123-4567" + NUL)))[1])
    assert checkout["postal-code"] == api_reasons[("/api/orders", "postal_code")]
    register = dict(_screen_errors(screen_post(visitor, "/register/", "/register/", posts[-1][3]))[1])
    assert register["register-email"] == api_reasons[("/api/auth/register", "email")]
    gets = [
        (visitor, "/", {"category_id": NUL}, {"category_id": "x"}, None),
        (visitor, "/", {"sort": "price_asc" + NUL}, {"sort": "bogus"}, None),
        (visitor, "/", {"page": "1" + NUL}, {"page": "abc"}, None),
        (client, "/orders/", {"page": "1" + NUL}, {"page": "abc"}, None),
        (staff, "/admin/skus/", {"supplier_id": "1" + NUL}, {"supplier_id": "x"}, None),
        (staff, "/admin/skus/", {"low_stock_only": "true" + NUL}, {"low_stock_only": "yes"}, None),
        (staff, "/admin/skus/", {"page": "1" + NUL}, {"page": "abc"}, None),
        (staff, "/admin/orders/", {"order_number": "PO-12345678" + NUL}, {"order_number": "PO-123"},
         "注文番号は「PO-」と数字8桁で入力してください。"),
        (staff, "/admin/orders/", {"status": "paid" + NUL}, {"status": "lost"}, None),
        (staff, "/admin/orders/", {"ordered_from": "2027-04-01" + NUL}, {"ordered_from": "2027-02-30"},
         "日付を正しく入力してください。"),
        (staff, "/admin/orders/", {"ordered_to": "2027-04-01" + NUL}, {"ordered_to": "2027/04/01"},
         "日付を正しく入力してください。"),
        (staff, "/admin/orders/", {"page": "1" + NUL}, {"page": "abc"}, None),
    ]
    for actor, path, with_nul, reference, requirement_text in gets:
        result = _screen_errors(actor.get(path, with_nul))
        expected = _screen_errors(actor.get(path, reference))
        assert result == expected and (result[1] or result[2]), (path, with_nul)
        shown = " ".join([text for _, text in result[1]] + result[2] + [i for block in result[3] for i in block])
        assert "使用できない文字" not in shown, (path, with_nul)
        if requirement_text:
            assert requirement_text in shown, (path, with_nul)
    assert CartItem.objects.get(pk=item_id).quantity == 2 and Order.objects.count() == 2
    assert Order.objects.get(pk=pid).status == "paid" and PaymentRecord.objects.count() == 0
    _no_server_error(app_logs)


# ---------------------------------------------------------------- ⑤ 保存される自由文字列（EC-035）


# trace: FR-001, FR-030, NFR-SC-04, IF-002, IF-015, IF-028, EC-035, DES-008
@pytest.mark.django_db
def test_saved_free_text_with_nul_is_rejected_with_item_reasons(clock, buyer, catalog_data, app_logs):
    # 検証する受入条件・関連設計: GAP_FILL（DES-010 NUL 検証方針⑤）, EC-035, IF-002, IF-015, IF-028
    from accounts.models import User
    from cart.models import CartItem
    from orders.models import Order

    anon = anonymous_api()
    base = {"email": "free.text@example.com", "password": "Abcdefg1", "password_confirmation": "Abcdefg1"}
    status, reasons = _reasons(anon.post("/api/auth/register", dict(base, name=" 氏" + NUL + "名 ")))
    assert status == 400 and reasons == {"name": "氏名に使用できない文字が含まれています。"}
    # 文字数超過はその理由を優先（1項目に1理由）、他項目の不備と合わせて全項目を列挙
    over = _reasons(anon.post("/api/auth/register", dict(base, name="名" * 50 + NUL)))
    assert over == _reasons(anon.post("/api/auth/register", dict(base, name="名" * 51)))
    status, reasons = _reasons(anon.post("/api/auth/register", dict(base, email="bad", name="名" + NUL)))
    assert status == 400 and set(reasons) == {"email", "name"}
    assert reasons["name"] == "氏名に使用できない文字が含まれています。"
    assert User.objects.filter(email="free.text@example.com").count() == 0

    api = api_for(buyer)
    status, cart = api.post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 2})
    assert status == 200
    expected = {
        "recipient_name": "受取人氏名に使用できない文字が含まれています。",
        "address1": "住所1（市区町村・番地）に使用できない文字が含まれています。",
        "address2": "住所2（建物名・部屋番号）に使用できない文字が含まれています。",
    }
    for field, reason in expected.items():
        status, reasons = _reasons(api.post("/api/orders", dict(SHIPPING, **{field: "架空" + NUL + "値"})))
        assert status == 400 and reasons == {field: reason}, field
    status, reasons = _reasons(api.post("/api/orders", dict(SHIPPING, recipient_name="受" + NUL, address1="住" + NUL,
                                                            address2="建" + NUL, postal_code="12-34567")))
    assert status == 400 and set(reasons) == {"recipient_name", "address1", "address2", "postal_code"}
    assert {key: reasons[key] for key in expected} == expected
    for field, limit in (("recipient_name", 50), ("address1", 100), ("address2", 100)):
        over = _reasons(api.post("/api/orders", dict(SHIPPING, **{field: "あ" * limit + NUL})))
        assert over == _reasons(api.post("/api/orders", dict(SHIPPING, **{field: "あ" * (limit + 1)}))), field
        assert over[0] == 400 and "使用できない文字" not in over[1][field], field
    blank = _reasons(api.post("/api/orders", dict(SHIPPING, recipient_name="   ", address1=NUL)))
    assert blank[0] == 400 and set(blank[1]) == {"recipient_name", "address1"}
    assert blank[1]["recipient_name"] == _reasons(api.post("/api/orders", dict(SHIPPING, recipient_name="   ")))[1][
        "recipient_name"]
    assert blank[1]["address1"] == expected["address1"]
    assert Order.objects.count() == 0 and CartItem.objects.filter(cart__buyer=buyer).count() == 1
    assert stock_of(catalog_data["mug_blue"]) == 20

    # 画面：項目近傍に同じ理由を表示し、入力値を保持する
    visitor = new_client()
    response = screen_post(visitor, "/register/", "/register/", dict(base, name="画面" + NUL + "氏名"))
    html = text_of(response)
    assert response.status_code == 200
    assert dict(FIELD_ERROR.findall(html)) == {"register-name": "氏名に使用できない文字が含まれています。"}
    assert 'value="画面' + NUL + '氏名"' in html and User.objects.count() == 1
    client = screen_client_for(buyer)
    response = screen_post(client, "/checkout/", "/checkout/", dict(SHIPPING, recipient_name="受取" + NUL,
                                                                     address1="住所" + NUL, address2="建物" + NUL))
    html = text_of(response)
    assert response.status_code == 200
    assert dict(FIELD_ERROR.findall(html)) == {"recipient-name": expected["recipient_name"],
                                               "address1": expected["address1"], "address2": expected["address2"]}
    assert 'value="受取' + NUL + '"' in html and 'value="住所' + NUL + '"' in html
    assert Order.objects.count() == 0 and CartItem.objects.filter(cart__buyer=buyer).count() == 1
    _no_server_error(app_logs)


# ---------------------------------------------------------------- ⑥ 初期データの自由文字列・コード（EC-035、EC-034）


# trace: FR-060, NFR-SC-04, IF-027, CMP-011, CMP-012, EC-034, EC-035, DES-008
@pytest.mark.django_db
def test_initial_data_with_nul_reports_all_violations_and_loads_nothing(clock, tmp_path, app_logs):
    # 検証する受入条件・関連設計: GAP_FILL（DES-010 NUL 検証方針⑥）, EC-034, EC-035, IF-027
    from accounts.models import AuditLog, User
    from catalog.models import Category, Coupon, Product, Sku, Supplier

    def counts():
        return [model.objects.count() for model in (User, Supplier, Category, Product, Sku, Coupon)]

    def bad_code(document):
        document["coupons"][0]["code"] = "IT COUPON!"

    code, reference = _load(_seed_variant(tmp_path, "bad-code.json", bad_code))
    coupon_code_line = next(line for line in reference.splitlines() if line.startswith("クーポン 1 code "))
    assert code == 1

    def with_nul(document):
        document["users"][1]["name"] = "髙橋" + NUL + "𠮷子"
        document["suppliers"][0]["name"] = "結合" + NUL + "仕入"
        document["categories"][1]["name"] = "親" + NUL + "分類"
        document["products"][0]["name"] = "投入" + NUL + "商品"
        document["products"][0]["description"] = "説明" + NUL
        document["skus"][0]["spec_name"] = "標" + NUL + "準"
        document["coupons"][0]["name"] = "結合" + NUL + "用"
        document["coupons"][0]["code"] = "IT-COUPON" + NUL

    audits = AuditLog.objects.filter(event_type="initial_data_load", result="failure").count()
    code, message = _load(_seed_variant(tmp_path, "nul.json", with_nul))
    lines = message.splitlines()
    reason = "使用できない文字が含まれています。"
    assert code == 1 and lines[-1] == "何も投入しませんでした。"
    for expected in (f"利用者 2 name {reason}", f"仕入先 1 name {reason}", f"商品分類 2 name {reason}",
                     f"商品 1 name {reason}", f"商品 1 description {reason}", f"在庫単位 1 spec_name {reason}",
                     f"クーポン 1 name {reason}", coupon_code_line):
        assert expected in lines, (expected, lines)
    assert NUL not in message and "髙橋" not in message and "IT-COUPON" not in message
    assert counts() == [0, 0, 0, 0, 0, 0]
    assert AuditLog.objects.filter(event_type="initial_data_load", result="failure").count() == audits + 1
    # 正の対照：同じ定義から NUL を除けば投入できる
    assert _load(SEED)[0] == 0 and counts() == [2, 1, 2, 3, 3, 1]
    _no_server_error(app_logs)


# ---------------------------------------------------------------- ⑦ ヘッダー・Cookie・パス・戻り先・トークン（EC-037）


# trace: NFR-SC-04, NFR-SC-05, NFR-OM-18, FR-002, FR-004, FR-020, FR-021, FR-022, FR-033, FR-043, EC-037
@pytest.mark.django_db
def test_nul_in_cookies_tokens_paths_and_return_paths_never_causes_server_error(clock, buyer, admin, catalog_data,
                                                                              app_logs):
    # 検証する受入条件・関連設計: GAP_FILL（DES-010 NUL 検証方針⑦、SR-UT8-OBS-02）, EC-037, EC-015, EC-026
    # 関連設計: IF-001, IF-028, CMP-001, CMP-015, DES-008
    from cart.models import CartItem
    from orders.models import Order

    api = api_for(buyer)
    order = place_order(api, catalog_data["mug_blue"], 1)
    # Authorization：不正なトークン（認証要は 401、認証不要は来訪者）
    broken = api.token[:20] + NUL + api.token[21:]
    status, body = api.get("/api/auth/me", token=broken)
    assert status == 401 and error_of(body) == "AUTHENTICATION_REQUIRED"
    assert api.get("/api/cart", token=broken)[0] == 401
    assert api.get("/api/products", token=broken)[0] == 200
    assert api.get("/api/auth/me")[0] == 200
    # X-Request-ID：破棄して新しい識別子（UUID4）を生成する（EC-026）
    response = api.call("GET", "/api/products", headers={"X-Request-ID": "req" + NUL + "id"})
    issued = response["X-Request-ID"]
    assert response.status_code == 200 and NUL not in issued
    assert re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", issued)
    # パス引数：識別子として解釈できず 404（EC-015）
    admin_api = api_for(admin)
    oid = order["order_id"]
    for caller, method, path, data in ((api, "GET", f"/api/products/{catalog_data['mug'].id}%00", None),
                                       (api, "GET", f"/api/orders/{oid}%00", None),
                                       (api, "POST", f"/api/orders/{oid}%00/payment", None),
                                       (api, "PATCH", "/api/cart/items/1%00", {"quantity": 1}),
                                       (admin_api, "GET", f"/api/admin/orders/{oid}%00", None),
                                       (admin_api, "POST", f"/api/admin/orders/{oid}%00/shipment", None)):
        status, body = caller.json(method, path, data)
        assert status == 404 and error_of(body) == "NOT_FOUND", path
    client = screen_client_for(buyer)
    for path in (f"/products/{catalog_data['mug'].id}%00/", f"/orders/{oid}%00/", f"/orders/{oid}%00/payment/"):
        response = client.get(path)
        assert response.status_code == 404 and "エラー｜MiniCommerce" in text_of(response), path
    assert Order.objects.get(pk=oid).status == "created"
    # セッション Cookie：存在しないセッション（未ログイン）として扱う
    valid_key = client.cookies["sessionid"].value
    for value in (valid_key + NUL, NUL, valid_key[:10] + NUL + valid_key[11:]):
        stranger = new_client()
        stranger.cookies["sessionid"] = value
        response = stranger.get("/cart/")
        assert response.status_code == 302 and response["Location"] == "/login/?next=%2Fcart%2F", repr(value)
        assert stranger.get("/").status_code == 200, repr(value)
    assert client.get("/cart/").status_code == 200
    # ログインの戻り先 next：IF-028 の条件を満たさないため破棄して既定画面へ
    for user, default in ((buyer, "/"), (admin, "/admin/orders/")):
        visitor = new_client()
        response = screen_post(visitor, "/login/?next=%2Fcart%2F%00", "/login/",
                               {"email": user.email, "password": DEFAULT_PASSWORD, "next": "/cart/" + NUL})
        assert response.status_code == 302 and response["Location"] == default, user.email
    # csrftoken：Cookie の CSRF 秘密値が NUL を含むと 403 の SCR-901（データ変更・ログイン状態の開始なし）
    detail = f"/products/{catalog_data['mug'].id}/"
    data = {"sku_id": str(catalog_data["mug_white"].id), "quantity": "1"}
    csrf, token = csrf_of(client, detail)
    secret = client.cookies["csrftoken"].value
    client.cookies["csrftoken"] = secret[:5] + NUL + secret[6:]
    response = client.post(detail + "cart-items", dict(data, csrfmiddlewaretoken=csrf, submission_token=token))
    assert response.status_code == 403 and "権限" in text_of(response)
    visitor = new_client()
    login_csrf, login_token = csrf_of(visitor, "/login/")
    login_secret = visitor.cookies["csrftoken"].value
    visitor.cookies["csrftoken"] = NUL + login_secret[1:]
    response = visitor.post("/login/", {"email": buyer.email, "password": DEFAULT_PASSWORD, "next": "",
                                        "csrfmiddlewaretoken": login_csrf, "submission_token": login_token})
    assert response.status_code == 403 and "sessionid" not in response.cookies
    visitor.cookies["csrftoken"] = login_secret
    assert visitor.get("/cart/").status_code == 302
    # csrfmiddlewaretoken（フォームの値）の NUL も同じく 403
    client.cookies["csrftoken"] = secret
    csrf, token = csrf_of(client, detail)
    response = client.post(detail + "cart-items", dict(data, csrfmiddlewaretoken=csrf[:-1] + NUL,
                                                       submission_token=token))
    assert response.status_code == 403 and "権限" in text_of(response)
    # submission_token：CMP-015 の既存の扱い（形式不正の送信トークンは 403 の SCR-901、業務処理なし）
    csrf, token = csrf_of(client, detail)
    response = client.post(detail + "cart-items", dict(data, csrfmiddlewaretoken=csrf,
                                                       submission_token=token[:31] + NUL))
    assert response.status_code == 403 and "権限" in text_of(response)
    assert CartItem.objects.filter(sku=catalog_data["mug_white"]).count() == 0
    # 正の対照：同じセッションの正しい両トークンは受け付ける
    csrf, token = csrf_of(client, detail)
    response = client.post(detail + "cart-items", dict(data, csrfmiddlewaretoken=csrf, submission_token=token))
    assert response.status_code == 302 and "カートに追加しました" in "".join(messages_of(client.get(detail)))
    assert CartItem.objects.filter(sku=catalog_data["mug_white"]).count() == 1
    _no_server_error(app_logs)
