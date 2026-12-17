# trace: FR-001, FR-002, FR-003, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-030
# trace: FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, NFR-LG-02, NFR-LG-06
# trace: NFR-SC-03, NFR-SC-05, NFR-SC-09, NFR-SC-19, NFR-SC-21, NFR-US-04, NFR-US-10, AC-UC-001-002, AC-UC-001-014
# trace: AC-UC-001-018, AC-UC-002-003, AC-UC-002-015, AC-UC-002-016, AC-UC-002-017, AC-UC-002-018, AC-UC-002-021
# trace: AC-UC-003-018, AC-UC-003-019, AC-UC-003-021, AC-UC-004-023, AC-UC-004-024, AC-UC-005-026, AC-UC-005-027
# trace: AC-UC-006-024, AC-UC-006-026, AC-UC-006-028, AC-UC-007-002, AC-UC-007-005, AC-UC-008-008, AC-UC-008-009
# trace: AC-UC-008-010, AC-UC-008-011, AC-UC-008-013, AC-UC-009-003, AC-UC-010-001, AC-UC-010-010, AC-UC-011-011
# trace: AC-UC-011-018, AC-UC-012-003, CMP-001, CMP-004, CMP-015, IF-028, SEQ-001, SEQ-002, SEQ-003, SEQ-004, SEQ-005
# trace: SEQ-006, SEQ-007, SEQ-008, SEQ-009, SEQ-010, SEQ-011, SEQ-012, SEQ-014, SEQ-015, EC-013, EC-025, EC-027
# trace: EC-028
"""画面（IF-028）とサービス・DB の結合試験：フォーム・遷移・表示先・CSRF・二重送信・セッション。"""

from __future__ import annotations

import re
from datetime import timedelta

import pytest
from _helpers import (
    DEFAULT_PASSWORD,
    SHIPPING,
    api_for,
    at,
    csrf_of,
    make_coupon,
    messages_of,
    new_client,
    screen_client_for,
    screen_login,
    screen_post,
    stock_of,
    text_of,
)

NOTICE = "稼働確認用：決済・出荷は模擬です。実際の支払・商品発送は行いません。"


# trace: FR-001, NFR-US-04, IF-028, SEQ-001, CMP-001
@pytest.mark.django_db
def test_register_screen_completes_and_shows_all_field_errors(clock):
    # 検証する受入条件・関連設計: AC-UC-001-002, AC-UC-001-018
    from accounts.models import User

    client = new_client()
    page = client.get("/register/")
    assert page.status_code == 200 and "会員登録｜MiniCommerce" in text_of(page) and NOTICE in text_of(page)
    response = screen_post(client, "/register/", "/register/", {"email": "bad", "password": "short",
                                                                "password_confirmation": "x", "name": "名" * 51})
    html = text_of(response)
    assert response.status_code == 200 and User.objects.count() == 0
    errors = re.findall(r'<p class="field-error" id="([a-z-]+)-error">', html)
    assert sorted(errors) == ["register-email", "register-name", "register-password",
                              "register-password-confirmation"]
    assert 'value="bad"' in html and 'value="' + "名" * 51 + '"' in html and 'value="short"' not in html
    data = {"email": "Screen@Example.com", "password": "Abcdefg1", "password_confirmation": "Abcdefg1",
            "name": "画面 登録"}
    response = screen_post(client, "/register/", "/register/", data)
    assert response.status_code == 302 and response["Location"] == "/login/"
    follow = client.get("/login/")
    assert "会員登録が完了しました。ログインしてください。" in messages_of(follow)
    assert User.objects.get(email="screen@example.com").role == "buyer"
    response = screen_post(client, "/register/", "/register/", {"email": "screen@example.com", "password": "Abcdefg1",
                                                                "password_confirmation": "Abcdefg1", "name": "重複"})
    assert response.status_code == 200 and "既に登録されています" in text_of(response)
    assert 'value="screen@example.com"' in text_of(response)


# trace: FR-002, FR-003, IF-028, SEQ-002, SEQ-003, SEQ-014, EC-025, CMP-001
@pytest.mark.django_db
def test_login_screen_return_path_failure_and_logout(clock, buyer, admin, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-002-016, AC-UC-002-017, AC-UC-002-018, AC-UC-004-024
    client = new_client()
    response = client.get("/cart/")
    assert response.status_code == 302 and response["Location"] == "/login/?next=%2Fcart%2F"
    assert "ログインが必要です" in "".join(messages_of(client.get(response["Location"])))
    response = screen_login(client, "buyer1@example.com", "Wrong1Password", next_path="/cart/")
    assert response.status_code == 200 and "メールアドレスまたはパスワードが正しくありません。" in text_of(response)
    assert 'value="buyer1@example.com"' in text_of(response) and "Wrong1Password" not in text_of(response)
    response = screen_login(client, "buyer1@example.com", next_path="/cart/")
    assert response.status_code == 302 and response["Location"] == "/cart/"
    for unsafe in ("//other.example/", "https://other.example/", "/api/cart", "/\\evil"):
        other = new_client()
        response = screen_login(other, "buyer1@example.com", next_path=unsafe)
        assert response.status_code == 302 and response["Location"] == "/", unsafe
    staff = new_client()
    response = screen_login(staff, "admin1@example.com")
    assert response.status_code == 302 and response["Location"] == "/admin/orders/"
    response = screen_post(client, "/cart/", "/logout/", {})
    assert response.status_code == 302 and response["Location"] == "/"
    assert "ログアウトしました。" in messages_of(client.get("/"))
    assert client.get("/cart/").status_code == 302
    anon = new_client()
    detail = f"/products/{catalog_data['mug'].id}/"
    response = screen_post(anon, detail, f"/products/{catalog_data['mug'].id}/cart-items",
                           {"sku_id": catalog_data["mug_blue"].id, "quantity": "1"})
    assert response.status_code == 302 and response["Location"] == "/login/?next=" + detail.replace("/", "%2F")
    response = screen_login(anon, "buyer1@example.com", next_path=detail)
    assert response["Location"] == detail


# trace: FR-002, NFR-SC-09, NFR-SC-19, IF-028, EC-013, CMP-001
@pytest.mark.django_db
def test_session_idle_timeout_cookie_flags_and_rotation(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-002-015, AC-UC-002-021
    client = new_client()
    client.get("/login/")
    before = client.cookies.get("sessionid")
    response = screen_login(client, "buyer1@example.com")
    cookie = response.cookies["sessionid"]
    assert cookie["httponly"] is True and cookie["samesite"] == "Lax"
    assert before is None or before.value != cookie.value
    stale = new_client()
    if before is not None:
        stale.cookies["sessionid"] = before.value
        assert stale.get("/cart/").status_code == 302
    clock.set(clock.now() + timedelta(minutes=29))
    assert client.get("/cart/").status_code == 200
    clock.set(clock.now() + timedelta(minutes=29, seconds=59))
    assert client.get("/orders/").status_code == 200
    clock.set(clock.now() + timedelta(minutes=31))
    response = client.get("/orders/")
    assert response.status_code == 302 and response["Location"].startswith("/login/?next=")


# trace: FR-010, FR-011, FR-012, NFR-LG-02, IF-028, SEQ-004
@pytest.mark.django_db
def test_product_screens_paging_price_display_and_admin_view(clock, catalog_data, admin):
    # 検証する受入条件・関連設計: AC-UC-003-018, AC-UC-003-019, AC-UC-003-021
    from _helpers import make_product, make_sku

    for number in range(21):
        product = make_product(f"PG-{number:02d}", f"頁商品{number:02d}", registered_at=at(2026, 1, 1))
        make_sku(product, catalog_data["sup_a"], f"PG-{number:02d}", price=999)
    client = new_client()
    page = client.get("/")
    html = text_of(page)
    assert page.status_code == 200 and "商品一覧｜MiniCommerce" in html and NOTICE in html
    assert "1,098円（税込）／999円（税抜）" in html or "1,320円（税込）／1,200円（税抜）" in html
    assert "page=2" in html and "キッチン" in html and "マグ" in html
    page2 = client.get("/?page=2")
    assert page2.status_code == 200 and "頁商品" in text_of(page2)
    detail = client.get(f"/products/{catalog_data['mug'].id}/")
    assert "1,650円（税込）／1,500円（税抜）" in text_of(detail) and "カートに入れる" in text_of(detail)
    assert "仕入エー" not in text_of(detail)
    staff = screen_client_for(admin)
    detail = staff.get(f"/products/{catalog_data['mug'].id}/")
    assert detail.status_code == 200 and "カートに入れる" not in text_of(detail)
    assert staff.get("/").status_code == 200
    assert new_client().get(f"/products/{catalog_data['hidden'].id}/").status_code == 404


# trace: FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, NFR-LG-02, IF-028, SEQ-005, SEQ-006
@pytest.mark.django_db
def test_cart_screen_add_change_coupon_and_amounts(clock, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-004-023, AC-UC-005-026, AC-UC-005-027
    client = screen_client_for(buyer)
    detail = f"/products/{catalog_data['mug'].id}/"
    response = screen_post(client, detail, detail + "cart-items", {"sku_id": catalog_data["mug_blue"].id,
                                                                    "quantity": "2"})
    assert response.status_code == 302 and response["Location"] == detail
    page = client.get(detail)
    assert "カートに追加しました（ブルー、2個）。" in messages_of(page) and "カート（2点）" in text_of(page)
    cart = text_of(client.get("/cart/"))
    assert "1,650円（税込）／1,500円（税抜）" in cart and "3,000円" in cart and "合計点数：2点" in cart
    make_coupon("BIG", value=100, minimum=10000)
    response = screen_post(client, "/cart/", "/cart/coupon", {"coupon_code": "big"})
    assert response.status_code == 200
    message = " ".join(re.findall(r'<p class="message message-error">(.*?)</p>', text_of(response)))
    assert "最低購入金額" in message and "10,000円" in message and "3,000円" in message
    make_coupon("OK100", value=100)
    response = screen_post(client, "/cart/", "/cart/coupon", {"coupon_code": " ok100 "})
    assert response.status_code == 302
    cart = text_of(client.get("/cart/"))
    assert "OK100" in cart and "100円引き" in cart and "適用中" in cart and "2,900円" in cart
    item_id = re.search(r'/cart/items/(\d+)/quantity', cart).group(1)
    response = screen_post(client, "/cart/", f"/cart/items/{item_id}/quantity", {"quantity": "11"})
    assert response.status_code == 200 and "10個まで" in text_of(response)
    response = screen_post(client, "/cart/", f"/cart/items/{item_id}/quantity", {"quantity": "abc"})
    assert response.status_code == 200 and 'aria-invalid="true"' in text_of(response)
    response = screen_post(client, "/cart/", f"/cart/items/{item_id}/quantity", {"quantity": "3"})
    assert response.status_code == 302 and "数量を変更しました。" in messages_of(client.get("/cart/"))
    assert screen_post(client, "/cart/", "/cart/coupon/delete", {}).status_code == 302
    assert "クーポンを解除しました。" in messages_of(client.get("/cart/"))
    response = screen_post(client, "/cart/", f"/cart/items/{item_id}/delete", {})
    assert response.status_code == 302 and "カートから削除しました。" in messages_of(client.get("/cart/"))
    assert stock_of(catalog_data["mug_blue"]) == 20


# trace: FR-030, FR-033, NFR-US-04, NFR-LG-02, IF-028, SEQ-007
@pytest.mark.django_db
def test_checkout_screen_validation_completion_and_login_return(clock, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-006-024, AC-UC-006-026, AC-UC-006-028
    from orders.models import Order

    anon = new_client()
    response = anon.get("/checkout/")
    assert response.status_code == 302 and response["Location"] == "/login/?next=%2Fcheckout%2F"
    api_for(buyer).post("/api/cart/items", {"sku_id": catalog_data["board_l"].id, "quantity": 1})
    response = screen_login(anon, "buyer1@example.com", next_path="/checkout/")
    assert response["Location"] == "/checkout/"
    page = anon.get("/checkout/")
    html = text_of(page)
    assert page.status_code == 200 and 'value="購入 一郎"' in html and "3,520円（税込）／3,200円（税抜）" in html
    assert 'data-confirm="合計（税込）4,070円で注文を確定します。よろしいですか？"' in html
    bad = dict(SHIPPING, postal_code="12-34567", phone_number="12", address1="")
    response = screen_post(anon, "/checkout/", "/checkout/", bad)
    errors = re.findall(r'<p class="field-error" id="([a-z0-9-]+)-error">', text_of(response))
    assert response.status_code == 200 and sorted(errors) == ["address1", "phone-number", "postal-code"]
    assert 'value="12-34567"' in text_of(response) and Order.objects.count() == 0
    response = screen_post(anon, "/checkout/", "/checkout/", SHIPPING)
    order = Order.objects.get()
    assert response.status_code == 302 and response["Location"] == f"/orders/{order.id}/complete/"
    complete = text_of(anon.get(response["Location"]))
    assert order.order_number in complete and "4,070円" in complete
    assert Order.objects.count() == 1 and anon.get(response["Location"]).status_code == 200


# trace: FR-030, NFR-US-10, NFR-LG-06, IF-028, EC-028, CMP-015, SEQ-015
@pytest.mark.django_db(transaction=True)
def test_repeated_submission_with_same_token_is_processed_once(clock, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-006-026
    from _helpers import build_catalog, make_user

    from orders.models import Order, PaymentRecord

    catalog = build_catalog()
    user = make_user("twice@example.com")
    client = screen_client_for(user)
    api_for(user).post("/api/cart/items", {"sku_id": catalog["mug_blue"].id, "quantity": 1})
    csrf, token = csrf_of(client, "/checkout/")
    payload = dict(SHIPPING, csrfmiddlewaretoken=csrf, submission_token=token)
    results = sdlc_test_support.parallel_start(
        [close_connections(lambda: client.post("/checkout/", payload)) for _ in range(3)])
    assert {r["value"].status_code for r in results} == {302}
    assert len({r["value"]["Location"] for r in results}) == 1 and Order.objects.count() == 1
    order = Order.objects.get()
    csrf, token = csrf_of(client, f"/orders/{order.id}/payment/")
    payload = {"mock_instruction": "approve", "csrfmiddlewaretoken": csrf, "submission_token": token}
    results = sdlc_test_support.parallel_start(
        [close_connections(lambda: client.post(f"/orders/{order.id}/payment/", payload)) for _ in range(3)])
    assert {r["value"].status_code for r in results} == {302}
    assert PaymentRecord.objects.filter(order=order).count() == 1 and stock_of(catalog["mug_blue"]) == 19


# trace: FR-031, FR-032, FR-033, FR-034, IF-028, SEQ-008, SEQ-009, SEQ-010
@pytest.mark.django_db
def test_payment_history_detail_and_cancel_screens(clock, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-007-002, AC-UC-007-005, AC-UC-008-008, AC-UC-008-013, AC-UC-009-003
    # 検証する受入条件・関連設計: AC-UC-008-009
    api = api_for(buyer)
    api.post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 1})
    order = api.post("/api/orders", SHIPPING)[1]
    oid = order["order_id"]
    client = screen_client_for(buyer)
    detail = text_of(client.get(f"/orders/{oid}/"))
    assert "2027/04/15 10:00" in detail and "注文受付" in detail and f"/orders/{oid}/payment/" in detail
    assert "－" in detail and "123-4567" in detail and "クーポンなし" in detail
    pay_url = f"/orders/{oid}/payment/"
    response = screen_post(client, pay_url, pay_url, {"mock_instruction": "decline"})
    assert response.status_code == 200 and "決済が承認されませんでした" in text_of(response)
    response = screen_post(client, pay_url, pay_url, {"mock_instruction": "approve"})
    assert response.status_code == 302 and response["Location"] == f"/orders/{oid}/"
    detail = client.get(f"/orders/{oid}/")
    assert "支払が完了しました。" in messages_of(detail) and "支払済" in text_of(detail)
    assert f"/orders/{oid}/payment/" not in text_of(detail)
    history = text_of(client.get("/orders/"))
    assert order["order_number"] in history and "2,200円" in history and "支払済" in history
    response = screen_post(client, f"/orders/{oid}/", f"/orders/{oid}/cancel", {})
    assert response.status_code == 302 and stock_of(catalog_data["mug_blue"]) == 20
    after = client.get(f"/orders/{oid}/")
    assert any("注文をキャンセルしました。" in m for m in messages_of(after)) and "キャンセル済" in text_of(after)
    assert f"/orders/{oid}/cancel" not in text_of(after)


# trace: FR-033, FR-040, FR-041, FR-042, NFR-SC-03, IF-028, SEQ-014, CMP-004
@pytest.mark.django_db
def test_screen_access_control_and_error_screen(clock, buyer, other_buyer, admin, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-008-010, AC-UC-008-011, AC-UC-010-010, AC-UC-011-018
    api = api_for(buyer)
    api.post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 1})
    oid = api.post("/api/orders", SHIPPING)[1]["order_id"]
    other = screen_client_for(other_buyer)
    for path in (f"/orders/{oid}/", f"/orders/{oid}/payment/", f"/orders/{oid}/complete/", "/orders/999999/",
                 "/orders/abc/"):
        response = other.get(path)
        assert response.status_code == 404 and "エラー｜MiniCommerce" in text_of(response), path
    for path in ("/admin/skus/", "/admin/orders/", f"/admin/orders/{oid}/"):
        response = other.get(path)
        assert response.status_code == 403 and "権限" in text_of(response), path
    staff = screen_client_for(admin)
    for path in ("/cart/", "/checkout/", "/orders/", f"/orders/{oid}/"):
        assert staff.get(path).status_code == 403, path
    for path in ("/admin/skus/", "/admin/orders/", f"/admin/orders/{oid}/", "/orders/", "/cart/"):
        response = new_client().get(path)
        assert response.status_code == 302 and response["Location"].startswith("/login/?next="), path
    response = screen_post(other, "/", f"/orders/{oid}/cancel", {})
    assert response.status_code == 404
    response = screen_post(staff, "/admin/orders/", f"/orders/{oid}/cancel", {})
    assert response.status_code == 403
    from orders.models import Order

    assert Order.objects.get(pk=oid).status == "created"


# trace: FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, IF-028, SEQ-011, SEQ-012, SEQ-010
@pytest.mark.django_db
def test_admin_screens_list_detail_ship_deliver_cancel(clock, buyer, admin, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-002-003, AC-UC-011-011, AC-UC-012-003, AC-UC-010-001
    api = api_for(buyer)
    api.post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 2})
    oid = api.post("/api/orders", SHIPPING)[1]["order_id"]
    api.post(f"/api/orders/{oid}/payment")
    staff = screen_client_for(admin)
    skus = text_of(staff.get("/admin/skus/"))
    assert "管理 一郎さん" in skus and "POT-WH" in skus and "在庫単位一覧（管理）｜MiniCommerce" in skus
    orders = text_of(staff.get("/admin/orders/?status=paid"))
    assert "buyer1@example.com" in orders and "購入 一郎" in orders
    detail = text_of(staff.get(f"/admin/orders/{oid}/"))
    assert "購入 一郎" in detail and "承認" in detail and "出荷登録" in detail and "支払う" not in detail
    response = screen_post(staff, f"/admin/orders/{oid}/", f"/admin/orders/{oid}/shipment",
                           {"tracking_number": "a" * 31})
    assert response.status_code == 200 and 'id="tracking-number-error"' in text_of(response)
    response = screen_post(staff, f"/admin/orders/{oid}/", f"/admin/orders/{oid}/shipment",
                           {"tracking_number": "TRK-1"})
    assert response.status_code == 302 and "出荷登録しました。" in messages_of(staff.get(f"/admin/orders/{oid}/"))
    response = screen_post(staff, f"/admin/orders/{oid}/", f"/admin/orders/{oid}/delivery", {})
    assert response.status_code == 302
    assert "配達完了を登録しました。" in messages_of(staff.get(f"/admin/orders/{oid}/"))
    api.post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 1})
    second = api.post("/api/orders", SHIPPING)[1]["order_id"]
    response = screen_post(staff, f"/admin/orders/{second}/", f"/admin/orders/{second}/cancel", {})
    assert response.status_code == 302 and stock_of(catalog_data["mug_blue"]) == 18
    assert "注文をキャンセルしました。在庫を戻しました。" in messages_of(staff.get(f"/admin/orders/{second}/"))


# trace: NFR-SC-05, NFR-SC-21, IF-028, EC-027, CMP-001
@pytest.mark.django_db
def test_cross_site_posts_without_csrf_are_rejected_on_all_forms(clock, buyer, admin, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-001-014
    from accounts.models import ApiToken, User
    from cart.models import CartItem

    anon = new_client()
    response = screen_post(anon, "/register/", "/register/", {"email": "csrf@example.com", "password": "Abcdefg1",
                                                              "password_confirmation": "Abcdefg1", "name": "x"},
                           with_csrf=False)
    assert response.status_code == 403 and not User.objects.filter(email="csrf@example.com").exists()
    response = screen_post(anon, "/login/", "/login/", {"email": "buyer1@example.com", "password": DEFAULT_PASSWORD},
                           with_csrf=False)
    assert response.status_code == 403 and "sessionid" not in response.cookies
    client = screen_client_for(buyer)
    detail = f"/products/{catalog_data['mug'].id}/"
    forged = [(detail, detail + "cart-items", {"sku_id": catalog_data["mug_blue"].id, "quantity": "1"}),
              ("/cart/", "/cart/coupon", {"coupon_code": "X"}), ("/cart/", "/cart/coupon/delete", {}),
              ("/cart/", "/logout/", {})]
    for form_url, action, data in forged:
        response = screen_post(client, form_url, action, data, with_csrf=False)
        assert response.status_code == 403 and "権限" in text_of(response), action
    wrong = screen_post(client, detail, detail + "cart-items",
                        {"sku_id": catalog_data["mug_blue"].id, "quantity": "1", "csrfmiddlewaretoken": "x" * 64},
                        with_csrf=False)
    assert wrong.status_code == 403 and CartItem.objects.count() == 0
    assert client.get("/cart/").status_code == 200
    assert ApiToken.objects.count() == 0
