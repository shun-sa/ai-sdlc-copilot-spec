# trace: FR-001, FR-002, FR-011, FR-012, FR-020, FR-021, FR-022, FR-024, FR-030, FR-031, FR-040, FR-041, FR-043
# trace: FR-060, NFR-SC-04, NFR-SC-16, NFR-SC-22
# trace: DES-008, DES-010, EC-032, EC-033, EC-034, EC-035, EC-036, EC-037, EC-015, EC-026, CMP-001, CMP-003, CMP-005
# trace: CMP-006, CMP-008, CMP-009, CMP-011, CMP-013, IF-002, IF-003, IF-007, IF-015, IF-016, IF-020, IF-021, IF-023
# trace: IF-027, IF-028, SCR-002, SCR-004, SCR-005, SCR-008
"""NUL（U+0000）を含む入力の扱い（DES-008「NUL（U+0000）を含む入力の扱い」、EC-032〜EC-037、DES-010 の検証方針
①〜⑦の単体試験部分）。期待値は要件（FR-001・FR-002・FR-011・FR-030・FR-040・FR-041・FR-060 の入力条件・例外、
画面要件の確定文言、NFR-SC-04 の『入力エラーまたは通常の処理で DB 操作のエラー0件』）と確定設計 DES-008 から導く。

いずれのケースも DB の DataError・500 にならないことを、例外の種類と照会の有無（CaptureQueriesContext）で確かめる。"""

from __future__ import annotations

import json
import re

import pytest
from _helpers import (
    DEFAULT_PASSWORD,
    actor_of,
    form_token,
    make_coupon,
    place_order_for,
    put_in_cart,
    set_status,
    shipping,
    web_login,
)
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test.utils import CaptureQueriesContext

from accounts import services as accounts
from accounts.models import ApiToken, AuditLog, User
from cart.models import Cart, CartItem
from catalog import services as catalog
from catalog.models import Category, Coupon, Product, Sku, Supplier
from core.access import Actor
from core.errors import AuthenticationRequired, InvalidCredentials, ValidationError
from operations import seed_loader
from orders import services as orders
from orders.models import Order, OrderStatusHistory, PaymentRecord
from payments import services as payments

NUL = "\x00"
INVALID_CHAR_SUFFIX = "に使用できない文字が含まれています。"


# trace: FR-001, FR-002, FR-011, FR-030, FR-040, FR-041, NFR-SC-04, DES-008
def _fields(error: ValidationError) -> dict:
    return {item.field: item.reason for item in error.details}


# trace: FR-002, FR-011, FR-040, FR-041, NFR-SC-04, DES-008
def _sql(queries) -> list[str]:
    return [query["sql"] for query in queries.captured_queries]


# trace: FR-002, NFR-SC-04, NFR-SC-22, DES-008, EC-032, CMP-003, IF-003
@pytest.mark.django_db
@pytest.mark.parametrize(
    "email",
    ["a\x00@example.com", "\x00", " BUYER1@EXAMPLE.COM\x00 ", "buyer1@example.com\x00"],
    ids=["nul-inside", "nul-only", "registered-email-with-nul-and-spaces", "registered-email-with-trailing-nul"],
)
def test_login_with_nul_email_is_authentication_failure_without_user_lookup(clock, buyer, email):
    """EC-032（DES-008 ①）：前後空白除去・英小文字化の後に NUL を含むメールアドレスは入力エラーにせず、
    利用者行を照会せず（FOR KEY SHARE の照合文を発行しない）利用者なしとして認証失敗
    （401 INVALID_CREDENTIALS）とし、監査ログ login_failure（user_id なし、結果 failure）を1件記録する
    （FR-002 E-002-02・NFR-SC-22）。トークンは発行しない。"""

    with CaptureQueriesContext(connection) as queries, pytest.raises(InvalidCredentials) as caught:
        accounts.login_api({"email": email, "password": DEFAULT_PASSWORD})
    assert caught.value.http_status == 401 and caught.value.code == "INVALID_CREDENTIALS"
    assert not [sql for sql in _sql(queries) if "FOR KEY SHARE" in sql and "accounts_user" in sql]
    logs = list(AuditLog.objects.values_list("event_type", "result", "user_id"))
    assert logs == [("login_failure", "failure", None)]
    assert ApiToken.objects.count() == 0
    # 対照：NUL を含まないメールアドレスでは照合文（FOR KEY SHARE）を発行する（上の「照会なし」の判定が有効であること）
    with CaptureQueriesContext(connection) as control:
        accounts.login_api({"email": "buyer1@example.com", "password": DEFAULT_PASSWORD})
    assert [sql for sql in _sql(control) if "FOR KEY SHARE" in sql and "accounts_user" in sql]


# trace: FR-002, NFR-SC-22, DES-008, EC-032, CMP-003, IF-003
@pytest.mark.django_db
def test_login_with_nul_email_and_missing_password_is_input_error_without_audit(clock):
    """EC-032（DES-008 ①）：メールアドレスまたはパスワードが未入力なら NUL の有無にかかわらず従来どおり
    入力エラー（400）で、監査ログを記録しない（FR-002 E-002-01）。NUL を理由に加えない。"""

    with pytest.raises(ValidationError) as missing_password:
        accounts.login_api({"email": "a\x00@example.com", "password": ""})
    assert _fields(missing_password.value) == {"password": "パスワードを入力してください。"}
    with pytest.raises(ValidationError) as missing_email:
        accounts.login_api({"email": " \u3000", "password": "pass\x00word1"})
    assert _fields(missing_email.value) == {"email": "メールアドレスを入力してください。"}
    assert missing_password.value.http_status == 400
    assert AuditLog.objects.count() == 0 and ApiToken.objects.count() == 0


# trace: FR-002, NFR-SC-22, DES-008, EC-032, SCR-004, CMP-001, IF-028
@pytest.mark.django_db
def test_login_screen_with_nul_email_shows_authentication_failure_and_keeps_email(client, clock, buyer):
    """EC-032（DES-008 ①、IF-028）：SCR-004 で NUL を含むメールアドレスを送信すると、400・500 にせず認証失敗の文言
    「メールアドレスまたはパスワードが正しくありません。」を表示し、入力したメールアドレスを保持する。ログイン状態は
    開始せず、監査ログ login_failure（user_id なし）を1件記録する。"""

    token = form_token(client, "/login/")
    response = client.post("/login/", {"submission_token": token, "email": "buyer1\x00@example.com",
                                       "password": DEFAULT_PASSWORD})
    html = response.content.decode()
    assert response.status_code == 200
    assert "メールアドレスまたはパスワードが正しくありません。" in html
    assert 'value="buyer1\x00@example.com"' in html
    assert "_auth_user_id" not in client.session
    assert list(AuditLog.objects.values_list("event_type", "result", "user_id")) == [
        ("login_failure", "failure", None)]


# trace: FR-001, FR-002, NFR-SC-16, DES-008, EC-036, CMP-003, IF-002, IF-003
@pytest.mark.django_db
def test_register_and_login_with_nul_password_use_only_password_rules(clock):
    """EC-036（DES-008 ②）：パスワード・パスワード（確認）は NUL を判定せず、要件の条件（8〜64文字・
    英字と数字を各1以上・メールアドレスと異なる・確認の一致。FR-001 6.1.3、NFR-SC-16）だけで判定する。
    条件を満たせば登録し（平文を保存せずハッシュのみ）、同じパスワードでログインできる（FR-002）。
    異なるパスワードは通常の照合で認証失敗（監査ログは当該利用者）。"""

    from accounts import validators

    password = "abc\x0012345"
    view = accounts.register(Actor.anonymous(), {"email": "nul.pw@example.com", "password": password,
                                                 "password_confirmation": password, "name": "試験 花子"})
    user = User.objects.get(pk=view.user_id)
    assert user.password != password and NUL not in user.password and user.check_password(password)
    result = accounts.login_api({"email": "nul.pw@example.com", "password": password})
    assert result.user.user_id == user.id and result.token
    with pytest.raises(InvalidCredentials):
        accounts.login_api({"email": "nul.pw@example.com", "password": "abc\x0012346"})
    assert list(AuditLog.objects.order_by("id").values_list("event_type", "user_id")) == [
        ("login_success", user.id), ("login_failure", user.id)]
    # 要件の条件だけで判定する：NUL を含む8文字は可、7文字は文字数違反、英字なしは文字種違反（NUL を理由にしない）
    assert validators.password_reason("abc\x001234", "x@example.com") is None
    assert (validators.password_reason("ab\x001234", "x@example.com")
            == "パスワードは8文字以上64文字以下で入力してください。")
    assert (validators.password_reason("\x001234567", "x@example.com")
            == "パスワードには英字と数字をそれぞれ1文字以上含めてください。")


# trace: FR-001, NFR-SC-04, DES-008, EC-034, EC-035, CMP-003, IF-002
@pytest.mark.django_db
def test_register_with_nul_name_or_email_is_input_error_with_item_reasons(clock):
    """EC-035／EC-034（DES-008 ④⑤）：会員登録の氏名は要件の判定（未入力・50文字以内）を満たした値が NUL を含む場合に
    「氏名に使用できない文字が含まれています。」、文字数超過はその理由を優先（1項目に1理由）。メールアドレスの NUL は
    既存の形式違反「メールアドレスの形式で入力してください。」。全項目を列挙し、利用者を登録しない。"""

    base = {"email": "ok@example.com", "password": "abc12345", "password_confirmation": "abc12345"}
    with pytest.raises(ValidationError) as both:
        accounts.register(Actor.anonymous(), dict(base, email="a\x00@example.com", name="試験\x00太郎"))
    assert _fields(both.value) == {"email": "メールアドレスの形式で入力してください。",
                                   "name": "氏名" + INVALID_CHAR_SUFFIX}
    assert both.value.http_status == 400
    with pytest.raises(ValidationError) as only_nul:
        accounts.register(Actor.anonymous(), dict(base, name=" \x00 "))
    assert _fields(only_nul.value) == {"name": "氏名" + INVALID_CHAR_SUFFIX}
    with pytest.raises(ValidationError) as boundary:
        accounts.register(Actor.anonymous(), dict(base, name="あ" * 49 + NUL))
    assert _fields(boundary.value) == {"name": "氏名" + INVALID_CHAR_SUFFIX}
    with pytest.raises(ValidationError) as too_long:
        accounts.register(Actor.anonymous(), dict(base, name="あ" * 50 + NUL))
    assert _fields(too_long.value) == {"name": "氏名は50文字以内で入力してください。"}
    assert User.objects.count() == 0


# trace: FR-011, NFR-SC-04, DES-008, EC-033, EC-034, CMP-005, IF-007
@pytest.mark.django_db
def test_product_search_with_nul_keyword_returns_empty_page_without_product_query(catalog_data):
    """EC-033（DES-008 ③）：キーワードが入力条件（50文字以内）を満たし NUL を含む場合、他の全項目の判定を
    通常どおり行い、入力エラーがなければ商品を照会せず0件のページング形式（results=[]、total_count=0、
    total_pages=0、page＝指定値）を返す。文字数超過・他項目の不備は従来どおり入力エラーで、NUL を理由に
    加えない（FR-011 E-011-01）。EC-034：分類ID・並び順・ページの NUL は既存の判定の理由
    （NUL を含まない不正値と同じ理由）。"""

    with CaptureQueriesContext(connection) as queries:
        page = catalog.search_products({"keyword": "Mug\x00", "page": "3", "sort": "price_asc",
                                        "category_id": str(catalog_data["kitchen"].id)})
    assert (page.results, page.page, page.total_count, page.total_pages) == ([], 3, 0, 0)
    assert not [sql for sql in _sql(queries) if "catalog_product" in sql or "catalog_sku" in sql]
    with CaptureQueriesContext(connection) as control:  # 対照：NUL なしの同じ語は商品を照会し該当あり
        assert catalog.search_products({"keyword": "Mug"}).total_count == 1
    assert [sql for sql in _sql(control) if "catalog_product" in sql]

    def reasons(query):
        with pytest.raises(ValidationError) as caught:
            catalog.search_products(query)
        return _fields(caught.value)

    assert reasons({"keyword": "a" * 50 + NUL}) == {"keyword": "キーワードは50文字以内で入力してください。"}
    assert reasons({"keyword": NUL, "sort": "bad"}) == reasons({"keyword": "", "sort": "bad"})
    assert set(reasons({"keyword": NUL, "sort": "bad"})) == {"sort"}
    assert reasons({"category_id": "1\x00"}) == reasons({"category_id": "x"}) != {}
    assert reasons({"sort": "name\x00"}) == reasons({"sort": "bad"})
    assert reasons({"page": "1\x00"}) == reasons({"page": "0"})
    assert reasons({"page": NUL})["page"] == "ページは1以上の整数で指定してください。"


# trace: FR-040, NFR-SC-04, DES-008, EC-033, EC-034, CMP-005, IF-020
@pytest.mark.django_db
def test_admin_sku_search_with_nul_conditions_returns_empty_page_after_actor_and_input_checks(admin, catalog_data):
    """EC-033（DES-008 ③）：在庫単位一覧の SKU・商品名が入力条件（32文字・100文字以内）を満たし NUL を
    含む場合、要求者の確認と入力判定の後に在庫単位を照会せず0件のページ（page＝指定値）を返す。
    要求者が存在しなければ NUL の有無にかかわらず認証エラーが先。文字数超過・他項目の不備は従来どおり
    入力エラー。EC-034：仕入先・低在庫のみ・ページの NUL は既存の判定の理由。"""

    actor = actor_of(admin)
    for query in ({"sku": "MUG\x00", "page": "2"}, {"product_name": "Mug\x00", "page": "2"},
                  {"sku": NUL, "product_name": NUL, "page": "2"}):
        with CaptureQueriesContext(connection) as queries:
            page = catalog.list_skus_admin(actor, query)
        assert (page.results, page.page, page.total_count, page.total_pages) == ([], 2, 0, 0), query
        assert not [sql for sql in _sql(queries) if "catalog_sku" in sql], query
    with CaptureQueriesContext(connection) as control:  # 対照：NUL なしの同じ条件は在庫単位を照会し該当あり
        assert catalog.list_skus_admin(actor, {"sku": "MUG"}).total_count == 2
    assert [sql for sql in _sql(control) if "catalog_sku" in sql]
    with pytest.raises(AuthenticationRequired):
        catalog.list_skus_admin(Actor.anonymous(), {"sku": "MUG\x00"})

    def reasons(query):
        with pytest.raises(ValidationError) as caught:
            catalog.list_skus_admin(actor, query)
        return _fields(caught.value)

    assert reasons({"sku": "A" * 32 + NUL}) == {"sku": "SKUは32文字以内で入力してください。"}
    assert reasons({"product_name": "a" * 100 + NUL}) == {"product_name": "商品名は100文字以内で入力してください。"}
    assert reasons({"sku": NUL, "supplier_id": "1\x00"}) == reasons({"supplier_id": "x"}) != {}
    assert reasons({"low_stock_only": "true\x00"}) == reasons({"low_stock_only": "maybe"}) != {}
    assert reasons({"page": "\x00"}) == {"page": "ページは1以上の整数で指定してください。"}


# trace: FR-041, NFR-SC-04, DES-008, EC-033, EC-034, CMP-008, IF-021
@pytest.mark.django_db
def test_admin_order_search_with_nul_buyer_email_returns_empty_page_and_format_items_keep_reasons(
        clock, admin, buyer, catalog_data):
    """EC-033（DES-008 ③）：注文一覧の購入者のメールアドレスが254文字以内で NUL を含む場合、要求者の確認と
    入力判定の後に注文を照会せず0件のページ（page＝指定値）を返す。254文字超過はその理由。
    EC-034：注文番号・注文状態・注文日・ページの NUL は画面要件・要件で定めた既存の理由
    （例「注文番号は「PO-」と数字8桁で入力してください。」「日付を正しく入力してください。」）。"""

    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    actor = actor_of(admin)
    with CaptureQueriesContext(connection) as queries:
        page = orders.search_orders_admin(actor, {"buyer_email": "buyer1\x00", "page": "4"})
    assert (page.results, page.page, page.total_count, page.total_pages) == ([], 4, 0, 0)
    assert not [sql for sql in _sql(queries) if "orders_order" in sql]
    with CaptureQueriesContext(connection) as control:  # 対照：NUL なしの同じ条件は注文を照会し該当あり
        found = orders.search_orders_admin(actor, {"buyer_email": "buyer1"})
    assert [row.order_number for row in found.results] == [order.order_number]
    assert [sql for sql in _sql(control) if "orders_order" in sql]
    with pytest.raises(AuthenticationRequired):
        orders.search_orders_admin(Actor.anonymous(), {"buyer_email": "buyer1\x00"})

    def reasons(query):
        with pytest.raises(ValidationError) as caught:
            orders.search_orders_admin(actor, query)
        return _fields(caught.value)

    assert reasons({"buyer_email": "a" * 254 + NUL}) == {
        "buyer_email": "購入者のメールアドレスは254文字以内で入力してください。"}
    assert reasons({"order_number": order.order_number + NUL}) == {
        "order_number": "注文番号は「PO-」と数字8桁で入力してください。"}
    assert reasons({"status": ["paid\x00"]}) == reasons({"status": ["unknown"]}) != {}
    assert reasons({"ordered_from": "2027-04-15\x00", "ordered_to": "\x00"}) == {
        "ordered_from": "日付を正しく入力してください。", "ordered_to": "日付を正しく入力してください。"}
    assert reasons({"buyer_email": NUL, "page": "1\x00"}) == {"page": "ページは1以上の整数で指定してください。"}


# trace: FR-030, NFR-SC-04, DES-008, EC-034, EC-035, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_with_nul_shipping_values_is_input_error_without_changes(clock, buyer, catalog_data):
    """EC-035（DES-008 ⑤）：受取人氏名・住所1・住所2が要件の判定（未入力・50／100文字以内）を満たし
    NUL を含む場合は該当 field の入力エラー（「受取人氏名に使用できない文字が含まれています。」
    「住所1（市区町村・番地）に…」「住所2（建物名・部屋番号）に…」）、文字数超過はその理由を優先。
    EC-034：郵便番号・都道府県コード・電話番号の NUL は既存の形式の理由。全項目を列挙し、注文・在庫・
    カートを変更しない（FR-030 E-030-03、6.15.6 異常終了）。"""

    put_in_cart(buyer, catalog_data["mug_blue"], 2)
    actor = actor_of(buyer)

    def reasons(**overrides):
        with pytest.raises(ValidationError) as caught:
            orders.place_order(actor, shipping(**overrides))
        return _fields(caught.value)

    assert reasons(recipient_name="受取\x00花子", address1="架空区\x00町1-2", address2=NUL) == {
        "recipient_name": "受取人氏名" + INVALID_CHAR_SUFFIX,
        "address1": "住所1（市区町村・番地）" + INVALID_CHAR_SUFFIX,
        "address2": "住所2（建物名・部屋番号）" + INVALID_CHAR_SUFFIX,
    }
    assert reasons(recipient_name="あ" * 50 + NUL, address1="あ" * 100 + NUL, address2="あ" * 100 + NUL) == {
        "recipient_name": "受取人氏名は50文字以内で入力してください。",
        "address1": "住所1（市区町村・番地）は100文字以内で入力してください。",
        "address2": "住所2（建物名・部屋番号）は100文字以内で入力してください。",
    }
    formats = reasons(postal_code="123-4567\x00", prefecture_code="13\x00", phone_number="03-1234-5678\x00")
    assert formats == reasons(postal_code="12-34567", prefecture_code="48", phone_number="03-1234-567")
    assert set(formats) == {"postal_code", "prefecture_code", "phone_number"}
    assert not any(INVALID_CHAR_SUFFIX in reason for reason in formats.values())
    assert Order.objects.count() == 0 and OrderStatusHistory.objects.count() == 0
    assert Sku.objects.get(pk=catalog_data["mug_blue"].id).stock_quantity == 20
    cart = Cart.objects.get(buyer=buyer)
    assert cart.status == "active" and list(cart.items.values_list("quantity", flat=True)) == [2]


# trace: FR-021, FR-022, FR-024, NFR-SC-04, DES-008, EC-034, SCR-002, SCR-005, CMP-001, CMP-006, IF-028
@pytest.mark.django_db
def test_cart_screens_with_nul_quantity_or_coupon_code_show_existing_reasons(client, clock, buyer, catalog_data):
    """EC-034（DES-008 ④）：画面の数量（SCR-002 カートに入れる・SCR-005 数量変更）とクーポンコード
    （SCR-005）の NUL は既存の形式判定の不備とし、画面要件の文言「数量は1以上の整数で入力してください。」
    「クーポンコードは英字・数字・ハイフンの20文字以内で入力してください。」を表示する
    （NUL 専用の文言・500 にしない）。カート・クーポンの適用は変更しない。"""

    web_login(client, buyer, clock.now())
    make_coupon("OK100", value=100)
    detail = f"/products/{catalog_data['mug'].id}/"
    added = client.post(detail + "cart-items", {"submission_token": form_token(client, detail),
                                                "sku_id": catalog_data["mug_blue"].id, "quantity": "1\x00"},
                        follow=True)
    assert added.status_code == 200 and "数量は1以上の整数で入力してください。" in added.content.decode()
    assert not CartItem.objects.exists()
    item = put_in_cart(buyer, catalog_data["mug_white"], 1).items.get()
    changed = client.post(f"/cart/items/{item.id}/quantity",
                          {"submission_token": form_token(client, "/cart/"), "quantity": "2\x00"}, follow=True)
    assert changed.status_code == 200 and "数量は1以上の整数で入力してください。" in changed.content.decode()
    assert CartItem.objects.get(pk=item.id).quantity == 1
    coupon = client.post("/cart/coupon", {"submission_token": form_token(client, "/cart/"),
                                          "coupon_code": "OK100\x00"}, follow=True)
    text = coupon.content.decode()
    assert coupon.status_code == 200
    assert "クーポンコードは英字・数字・ハイフンの20文字以内で入力してください。" in text
    assert "使用できない文字" not in text
    assert Cart.objects.get(buyer=buyer, status="active").coupon_id is None


# trace: FR-031, FR-043, NFR-SC-04, DES-008, EC-034, SCR-008, CMP-001, CMP-008, CMP-009, IF-016, IF-023
@pytest.mark.django_db
def test_payment_instruction_and_tracking_number_with_nul_keep_existing_reasons(client, clock, buyer, admin,
                                                                              catalog_data):
    """EC-034（DES-008 ④）：模擬決済の結果（SCR-008・IF-016）の NUL は選択肢外の不備
    「模擬決済の結果を選択してください。」、配送伝票番号（IF-023）の NUL は形式の不備
    「配送伝票番号は英数字とハイフンの30文字以内で入力してください。」。決済要求を送信せず決済記録を
    作らない（FR-031）、注文の状態・出荷日時・配送伝票番号を変更しない（FR-043）。"""

    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    with pytest.raises(ValidationError) as instruction:
        payments.pay(actor_of(buyer), order.order_id, {"mock_instruction": "approve\x00"})
    assert _fields(instruction.value) == {"mock_instruction": "模擬決済の結果を選択してください。"}
    web_login(client, buyer, clock.now())
    url = f"/orders/{order.order_id}/payment/"
    screen = client.post(url, {"submission_token": form_token(client, url), "mock_instruction": "approve\x00"},
                         follow=True)
    assert screen.status_code == 200 and "模擬決済の結果を選択してください。" in screen.content.decode()
    assert PaymentRecord.objects.count() == 0
    assert Order.objects.get(pk=order.order_id).status == "created"
    set_status(order.order_id, "paid")
    with pytest.raises(ValidationError) as tracking:
        orders.ship_order(actor_of(admin), order.order_id, {"tracking_number": "TRK-1\x00"})
    assert _fields(tracking.value) == {
        "tracking_number": "配送伝票番号は英数字とハイフンの30文字以内で入力してください。"}
    stored = Order.objects.get(pk=order.order_id)
    assert (stored.status, stored.shipped_at, stored.tracking_number) == ("paid", None, None)


# trace: FR-060, DES-008, EC-035, EC-034, EC-036, CMP-011, IF-027
def _seed_document(**overrides):
    base = {
        "users": [{"email": "ops.admin@example.com", "password": "Adm1nPassw0rd", "name": "管理 花子",
                   "role": "admin"}],
        "suppliers": [{"code": "SUP-01", "name": "架空仕入"}],
        "categories": [{"code": "top", "name": "トップ"}],
        "products": [{"code": "PRD-1", "name": "商品1", "description": "説明", "category_codes": ["top"]}],
        "skus": [{"sku": "SKU-1", "product_code": "PRD-1", "supplier_code": "SUP-01", "spec_name": "標準",
                  "price": 1000, "stock_quantity": 10}],
        "coupons": [{"code": "CP-1", "name": "クーポン", "discount_type": "fixed", "discount_value": 100,
                     "valid_from": "2027-01-01T00:00:00", "valid_to": "2027-12-31T23:59:59"}],
    }
    base.update(overrides)
    return base


# trace: FR-060, DES-008, EC-035, EC-036, CMP-011, IF-027
def _write(tmp_path, value):
    path = tmp_path / "seed.json"
    path.write_bytes(json.dumps(value, ensure_ascii=True).encode("utf-8"))
    return path


# trace: FR-060, NFR-SC-04, DES-008, EC-035, EC-034, CMP-011, IF-027
@pytest.mark.django_db
def test_initial_data_with_nul_values_reports_all_violations_and_loads_nothing(clock, tmp_path):
    """EC-035（DES-008 ⑥）：初期データの自由文字列（利用者の氏名、仕入先名、分類名、商品名・説明、規格名、
    クーポン名）の NUL は FR-060 の値域違反のうち文字種の違反「使用できない文字が含まれています。」として
    全件報告する。文字数超過はその理由を優先。EC-034：コード・メールアドレス・利用者区分・割引方式・日時・
    分類コード配列の NUL は既存の形式・値域の違反。何も投入せず、管理コマンドは終了コード1・
    監査ログ initial_data_load（failure）・通知に値を含めない（E-060-04）。"""

    bad = _seed_document(
        users=[{"email": "nul\x00@example.com", "password": "Adm1nPassw0rd", "name": "管理\x00花子",
                "role": "admin\x00"}],
        suppliers=[{"code": "SUP-01\x00", "name": "架空\x00仕入"}],
        categories=[{"code": "top", "name": "トッ\x00プ"}],
        products=[{"code": "PRD-1", "name": "商品\x001", "description": "説\x00明", "category_codes": ["top\x00"]},
                  {"code": "PRD-2", "name": "商品2", "description": "x" * 2000 + NUL}],
        skus=[{"sku": "SKU-1", "product_code": "PRD-1", "supplier_code": "SUP-01", "spec_name": "標\x00準",
               "price": 1000, "stock_quantity": 10}],
        coupons=[{"code": "CP-1", "name": "クー\x00ポン", "discount_type": "fixed\x00", "discount_value": 100,
                  "valid_from": "2027-01-01T00:00:00\x00", "valid_to": "2027-12-31T23:59:59"}],
    )
    with pytest.raises(seed_loader.SeedError) as caught:
        seed_loader.load(_write(tmp_path, bad), do_reset=False)
    found = {(v.data, v.row, v.field): v.reason for v in caught.value.violations}
    chars = "使用できない文字が含まれています。"
    for key in [("users", 1, "name"), ("suppliers", 1, "name"), ("categories", 1, "name"), ("products", 1, "name"),
                ("products", 1, "description"), ("skus", 1, "spec_name"), ("coupons", 1, "name")]:
        assert found.get(key) == chars, key
    assert found[("users", 1, "email")] == "メールアドレスの形式で入力してください。"
    assert found[("products", 2, "description")] == "0文字以上2000文字以下で記載してください。"
    for key in [("users", 1, "role"), ("suppliers", 1, "code"), ("products", 1, "category_codes"),
                ("coupons", 1, "discount_type"), ("coupons", 1, "valid_from")]:
        assert key in found, key
    assert ("users", 1, "password") not in found
    assert User.objects.count() == 0 and Supplier.objects.count() == 0 and Category.objects.count() == 0
    assert Product.objects.count() == 0 and Sku.objects.count() == 0 and Coupon.objects.count() == 0
    with pytest.raises(CommandError) as command:
        call_command("load_initial_data", str(_write(tmp_path, bad)))
    assert command.value.returncode == 1
    text = str(command.value)
    assert "利用者 1 name 使用できない文字が含まれています。" in text and "何も投入しませんでした。" in text
    assert NUL not in text and "nul" not in text and "管理" not in text
    log = AuditLog.objects.get()
    assert (log.event_type, log.result, log.user_id) == ("initial_data_load", "failure", None)
    assert User.objects.count() == 0


# trace: FR-060, FR-002, DES-008, EC-036, CMP-011, CMP-003, IF-027, IF-003
@pytest.mark.django_db
def test_initial_data_user_password_with_nul_is_loaded_and_can_log_in(clock, tmp_path):
    """EC-036（DES-008 ②）：初期データの利用者のパスワードは NUL を判定せず要件の条件だけで判定し、満たせば投入する
    （平文を保存せずハッシュのみ）。投入した利用者は同じパスワードでログインできる（FR-002）。"""

    password = "Adm1n\x00Passw0rd"
    document = _seed_document(users=[{"email": "ops.admin@example.com", "password": password, "name": "管理 花子",
                                      "role": "admin"}])
    counts = seed_loader.load(_write(tmp_path, document), do_reset=False)
    assert counts["users"] == 1
    user = User.objects.get(email="ops.admin@example.com")
    assert user.password != password and NUL not in user.password and user.check_password(password)
    assert accounts.login_api({"email": "ops.admin@example.com", "password": password}).user.role == "admin"


# trace: NFR-SC-04, FR-002, FR-012, FR-020, DES-008, EC-037, EC-015, EC-026, CMP-001, CMP-013, SCR-004, IF-028
@pytest.mark.django_db
def test_nul_in_session_cookie_next_path_and_request_id_is_not_a_system_error(client, rf, clock, buyer,
                                                                             catalog_data, settings):
    """EC-037（DES-008 ⑦）：セッション Cookie の NUL は DB を照会せず未ログインとして扱い（ログイン要の
    SCR-005 は SCR-004 へ、来訪者も可の SCR-001 は表示）、ログインの戻り先 next の NUL は破棄して既定画面へ
    遷移（FR-002）、パス引数の NUL は対象なし 404（EC-015）、X-Request-ID の NUL は破棄して再生成（EC-026）。
    いずれも 500 にしない（NFR-SC-04）。"""

    from django.http import HttpResponse

    from web.middleware import LoginStateSessionMiddleware
    from web.views.auth import safe_next

    request = rf.get("/cart/")
    request.COOKIES = {settings.SESSION_COOKIE_NAME: "abc\x00def"}
    with CaptureQueriesContext(connection) as queries:
        LoginStateSessionMiddleware(lambda _request: HttpResponse()).process_request(request)
        assert request.session.get("_auth_user_id") is None
    assert request.session.session_key is None and len(queries.captured_queries) == 0
    control = rf.get("/cart/")  # 対照：NUL を含まないセッションキーはセッション行を照会する
    control.COOKIES = {settings.SESSION_COOKIE_NAME: "abcdefghijklmnopqrstuvwxyz012345"}
    with CaptureQueriesContext(connection) as control_queries:
        LoginStateSessionMiddleware(lambda _request: HttpResponse()).process_request(control)
        assert control.session.get("_auth_user_id") is None
    assert [q for q in _sql(control_queries) if "django_session" in q]

    client.cookies[settings.SESSION_COOKIE_NAME] = "abc\x00def"
    cart = client.get("/cart/")
    assert cart.status_code == 302 and cart["Location"].startswith("/login/?next=")
    client.cookies[settings.SESSION_COOKIE_NAME] = "abc\x00def"
    assert client.get("/").status_code == 200

    assert safe_next("/cart/\x00") is None
    page = client.get("/login/?next=/cart/%00")
    assert page.status_code == 200 and 'name="next" value=""' in page.content.decode()
    token = form_token(client, "/login/")
    login = client.post("/login/", {"submission_token": token, "email": "buyer1@example.com",
                                    "password": DEFAULT_PASSWORD, "next": "/cart/\x00"})
    assert login.status_code == 302 and login["Location"] == "/"

    assert client.get(f"/products/{catalog_data['mug'].id}%00/").status_code == 404
    assert client.get("/orders/1%00/").status_code == 404
    response = client.get("/", HTTP_X_REQUEST_ID="abc\x00def")
    assert response.status_code == 200
    assert re.fullmatch(r"[A-Za-z0-9._:\-]{1,128}", response["X-Request-ID"])
    assert response["X-Request-ID"] != "abc\x00def"
