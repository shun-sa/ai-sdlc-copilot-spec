# trace: FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025
# trace: FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, NFR-SC-03, NFR-SC-08
# trace: NFR-SC-10, NFR-EN-04, NFR-OM-18, CMP-002, CMP-004, IF-001, IF-002, IF-003, IF-004, IF-005, IF-006, IF-007
# trace: IF-008, IF-009, IF-010, IF-011, IF-012, IF-013, IF-014, IF-015, IF-016, IF-017, IF-018, IF-019, IF-020
# trace: IF-021, IF-022, IF-023, IF-024, IF-025
"""CMP-002 Web API（IF-001 共通契約と IF-002〜IF-0
25 の各操作）の単体試験（Django 試験クライアント・使い捨て試験用DB）。"""

from __future__ import annotations

import json
import re
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from _helpers import (
    DEFAULT_PASSWORD,
    allow_cart_quantity_over_limit,
    api_token,
    make_coupon,
    place_order_for,
    put_in_cart,
    set_status,
)

from orders.models import Order

ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00$")


# trace: FR-020, NFR-SC-03, CMP-002, IF-001
def call(client, method, path, token=None, body=None, raw=None, **headers):
    extra = {f"HTTP_{k.upper().replace('-', '_')}": v for k, v in headers.items()}
    if token:
        extra["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    data = raw if raw is not None else (json.dumps(body) if body is not None else "")
    return getattr(client, method.lower())(path, data=data, content_type="application/json", **extra)


# trace: FR-020, CMP-002, IF-001
def error_of(response):
    body = response.json()
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "details", "context"}
    return body["error"]


# trace: FR-001, FR-002, FR-003, FR-004, NFR-SC-08, CMP-002, IF-002, IF-003, IF-004, IF-005
@pytest.mark.django_db
def test_register_login_me_logout_flow(client, clock):
    """IF-002〜IF-005：会員登録 201、ログイン（トークン・有効期限・利用者情報）、本人照会、ログアウト 204 後は 401。"""

    created = call(client, "POST", "/api/auth/register", body={
        "email": "API.User@example.com", "password": "abc12345", "password_confirmation": "abc12345",
        "name": "API 会員"})
    assert created.status_code == 201
    assert created.json()["email"] == "api.user@example.com" and created.json()["role"] == "buyer"
    assert ISO.fullmatch(created.json()["registered_at"])
    login = call(client, "POST", "/api/auth/login", body={"email": "api.user@example.com", "password": "abc12345"})
    assert login.status_code == 200
    payload = login.json()
    assert payload["expires_at"] == (clock.now() + timedelta(hours=24)).isoformat()
    assert payload["user"]["email"] == "api.user@example.com" and payload["token"]
    me = call(client, "GET", "/api/auth/me", token=payload["token"])
    assert me.status_code == 200 and me.json()["name"] == "API 会員"
    assert call(client, "POST", "/api/auth/logout", token=payload["token"]).status_code == 204
    after = call(client, "GET", "/api/auth/me", token=payload["token"])
    assert after.status_code == 401 and error_of(after)["code"] == "AUTHENTICATION_REQUIRED"


# trace: FR-002, CMP-002, IF-003
@pytest.mark.django_db
def test_login_failure_and_input_error_bodies(client, clock, buyer):
    wrong = call(client, "POST", "/api/auth/login", body={"email": "buyer1@example.com", "password": "x"})
    assert wrong.status_code == 401 and error_of(wrong)["code"] == "INVALID_CREDENTIALS"
    missing = call(client, "POST", "/api/auth/login", body={})
    error = error_of(missing)
    assert missing.status_code == 400 and error["code"] == "VALIDATION_ERROR"
    assert {d["field"] for d in error["details"]} == {"email", "password"}
    assert call(client, "POST", "/api/auth/login",
                body={"email": "buyer1@example.com", "password": DEFAULT_PASSWORD}).status_code == 200


# trace: NFR-SC-03, NFR-SC-08, CMP-004, IF-001
@pytest.mark.django_db
def test_authentication_and_role_checks(client, clock, buyer, admin):
    """CMN-02・CMN-03：未ログイン・期限切れ・失効は401、区分違いは403。認証不要の操作では不正トークンを無視する。"""

    buyer_token, admin_token = api_token(buyer), api_token(admin)
    expired = api_token(buyer, issued_at=clock.now() - timedelta(hours=24))
    assert call(client, "GET", "/api/cart").status_code == 401
    assert call(client, "GET", "/api/cart", token=expired).status_code == 401
    assert call(client, "GET", "/api/cart", token="garbage").status_code == 401
    forbidden = call(client, "GET", "/api/cart", token=admin_token)
    assert forbidden.status_code == 403 and error_of(forbidden)["code"] == "PERMISSION_DENIED"
    assert call(client, "GET", "/api/admin/skus", token=buyer_token).status_code == 403
    assert call(client, "GET", "/api/categories", token="garbage").status_code == 200
    basic = client.get("/api/auth/me", HTTP_AUTHORIZATION="Basic abc")
    assert basic.status_code == 401
    assert call(client, "GET", "/api/admin/skus", token=admin_token).status_code == 200


# trace: NFR-SC-10, NFR-EN-04, NFR-OM-18, CMP-002, IF-001
@pytest.mark.django_db
def test_common_contract_headers_and_undefined_paths(client, clock):
    """IF-001：UTF-8 の JSON、要求ID（X-Request-ID）の引継ぎ、no-store、未定義パス 404・未定義メソッド 405。"""

    response = call(client, "GET", "/api/categories", **{"X-Request-ID": "trace-0001"})
    assert response["Content-Type"] == "application/json; charset=utf-8"
    assert response["X-Request-ID"] == "trace-0001" and response["Cache-Control"] == "no-store"
    assert call(client, "GET", "/api/categories", **{"X-Request-ID": "bad id"})["X-Request-ID"] != "bad id"
    for path in ("/api/nothing", "/api", "/api/admin/unknown/path"):
        missing = call(client, "GET", path)
        assert missing.status_code == 404 and error_of(missing)["code"] == "NOT_FOUND"
    put = call(client, "PUT", "/api/categories")
    assert put.status_code == 405 and error_of(put)["code"] == "METHOD_NOT_ALLOWED"


# trace: FR-021, NFR-SC-10, CMP-002, IF-001, IF-010
@pytest.mark.django_db
@pytest.mark.parametrize("raw", ["{bad", "[1, 2]", "", "null", "NaN", "\"text\""])
def test_unparseable_body_is_validation_error_on_body(client, clock, buyer, raw):
    response = call(client, "POST", "/api/cart/items", token=api_token(buyer), raw=raw)
    error = error_of(response)
    assert response.status_code == 400 and error["details"] == [
        {"field": "body", "reason": "要求本文をJSONオブジェクトとして解釈できません。"}]


# trace: FR-021, NFR-SC-10, CMP-002, IF-001
@pytest.mark.django_db
def test_system_error_hides_internal_details(client, clock, buyer):
    """NFR-SC-10：システムエラーは利用者向けの文言だけを返し、例外メッセージ・スタックトレースを含めない。"""

    with mock.patch("cart.services.get_cart", side_effect=RuntimeError("SELECT * FROM secret_table")):
        response = call(client, "GET", "/api/cart", token=api_token(buyer))
    error = error_of(response)
    assert response.status_code == 500 and error["code"] == "INTERNAL_ERROR"
    assert "secret_table" not in response.content.decode() and "Traceback" not in response.content.decode()


# trace: FR-010, FR-011, FR-012, NFR-EN-04, CMP-002, IF-006, IF-007, IF-008
@pytest.mark.django_db
def test_catalog_endpoints(client, catalog_data):
    categories = call(client, "GET", "/api/categories").json()
    assert [c["category_code"] for c in categories][:3] == ["kitchen", "tableware", "mugs"]
    page = call(client, "GET", "/api/products?sort=price_asc&page=1").json()
    assert set(page) == {"results", "page", "page_size", "total_count", "total_pages"}
    assert page["results"][0]["product_code"] == "P-3" and page["results"][0]["min_price_incl_tax"] == 440
    bad = call(client, "GET", "/api/products?sort=popular&page=0")
    assert bad.status_code == 400 and {d["field"] for d in error_of(bad)["details"]} == {"sort", "page"}
    detail = call(client, "GET", f"/api/products/{catalog_data['mug'].id}")
    assert detail.json()["skus"][0]["price_incl_tax"] == 1650 and "陶器" in detail.content.decode("utf-8")
    missing = call(client, "GET", f"/api/products/{catalog_data['hidden'].id}")
    assert missing.status_code == 404 and error_of(missing)["message"] == "指定した商品が見つかりません。"


# trace: FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, CMP-002, IF-009, IF-010, IF-011, IF-012, IF-013, IF-014
@pytest.mark.django_db
def test_cart_endpoints(client, clock, buyer, catalog_data):
    token = api_token(buyer)
    make_coupon("SAVE500", value=500)
    added = call(client, "POST", "/api/cart/items", token=token, body={"sku_id": catalog_data["mug_blue"].id,
                                                                       "quantity": 2})
    assert added.status_code == 200 and added.json()["total_quantity"] == 2
    item_id = added.json()["items"][0]["cart_item_id"]
    limit = call(client, "POST", "/api/cart/items", token=token, body={"sku_id": catalog_data["mug_blue"].id,
                                                                       "quantity": 9})
    assert limit.status_code == 409 and error_of(limit)["context"]["requested_quantity"] == 11
    changed = call(client, "PATCH", f"/api/cart/items/{item_id}", token=token, body={"quantity": 3})
    assert changed.json()["items"][0]["quantity"] == 3
    coupon = call(client, "POST", "/api/cart/coupon", token=token, body={"coupon_code": "save500"})
    assert coupon.json()["coupon"]["coupon_code"] == "SAVE500" and coupon.json()["amounts"]["discount_amount"] == 500
    assert call(client, "DELETE", "/api/cart/coupon", token=token).json()["coupon"] is None
    assert call(client, "GET", "/api/cart", token=token).json()["amounts"]["subtotal"] == 4500
    removed = call(client, "DELETE", f"/api/cart/items/{item_id}", token=token)
    assert removed.json()["items"] == []
    again = call(client, "DELETE", f"/api/cart/items/{item_id}", token=token)
    assert again.status_code == 404 and error_of(again)["message"] == "指定したカート明細が見つかりません。"


# trace: FR-021, CMP-002, IF-001, IF-010
@pytest.mark.django_db
def test_add_with_4300_digit_quantity_whose_combined_quantity_has_4301_digits_is_limit_error(
        client, clock, buyer, catalog_data):
    """FR-021 手順7・E-021-05／IF-010（SR-IMPL-001）：同一在庫単位が既にカートにある状態で
    4300桁の整数の数量を追加すると、合算数量（4301桁）が10を超えるため 409 QUANTITY_LIMIT_EXCEEDED
    （対象の在庫単位ID・上限10・現在の数量・合算数量）とし、カートを変更しない（500 にしない）。"""

    token = api_token(buyer)
    sku_id = catalog_data["mug_blue"].id
    assert call(client, "POST", "/api/cart/items", token=token,
                body={"sku_id": sku_id, "quantity": 1}).status_code == 200
    quantity = "9" * 4300
    response = call(client, "POST", "/api/cart/items", token=token,
                    raw=f'{{"sku_id": {sku_id}, "quantity": {quantity}}}')
    assert response.status_code == 409
    body = json.loads(response.content.decode("utf-8"), parse_int=Decimal)
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "details", "context"}
    assert body["error"]["code"] == "QUANTITY_LIMIT_EXCEEDED"
    combined = Decimal("1" + "0" * 4300)  # 既存1個＋(10^4300−1)個＝合算数量 10^4300（4301桁）
    assert body["error"]["context"] == {"sku_id": sku_id, "limit": 10, "current_quantity": 1,
                                        "requested_quantity": combined}
    cart = call(client, "GET", "/api/cart", token=token).json()
    assert [item["quantity"] for item in cart["items"]] == [1] and cart["total_quantity"] == 1


# trace: FR-022, CMP-002, IF-001, IF-011
@pytest.mark.django_db
def test_change_to_4300_digit_quantity_is_limit_error_with_requested_quantity(client, clock, buyer, catalog_data):
    """FR-022 手順5・E-022-05／IF-011（SR-IMPL-10）：数量1の明細を4300桁の整数の数量へ変更すると、変更後の数量が
    10を超えるため 409 QUANTITY_LIMIT_EXCEEDED（対象の在庫単位ID・上限10・変更前の数量・変更後の数量）とし、
    明細の数量を変更しない（500 にしない）。"""

    token = api_token(buyer)
    sku_id = catalog_data["mug_blue"].id
    added = call(client, "POST", "/api/cart/items", token=token, body={"sku_id": sku_id, "quantity": 1})
    assert added.status_code == 200
    item_id = added.json()["items"][0]["cart_item_id"]
    quantity = "9" * 4300
    response = call(client, "PATCH", f"/api/cart/items/{item_id}", token=token, raw=f'{{"quantity": {quantity}}}')
    assert response.status_code == 409
    body = json.loads(response.content.decode("utf-8"), parse_int=Decimal)
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "details", "context"}
    assert body["error"]["code"] == "QUANTITY_LIMIT_EXCEEDED"
    assert body["error"]["context"] == {"sku_id": sku_id, "limit": 10, "current_quantity": 1,
                                        "requested_quantity": Decimal(quantity)}
    cart = call(client, "GET", "/api/cart", token=token).json()
    assert [item["quantity"] for item in cart["items"]] == [1] and cart["total_quantity"] == 1


# trace: FR-030, FR-031, FR-032, FR-033, FR-034, CMP-002, IF-015, IF-016, IF-017, IF-018, IF-019
@pytest.mark.django_db
def test_order_endpoints(client, clock, buyer, other_buyer, catalog_data):
    token = api_token(buyer)
    call(client, "POST", "/api/cart/items", token=token, body={"sku_id": catalog_data["board_l"].id, "quantity": 2})
    created = call(client, "POST", "/api/orders", token=token, body={
        "recipient_name": "受取", "postal_code": "1234567", "prefecture_code": "27", "address1": "架空1",
        "phone_number": "0612345678"})
    assert created.status_code == 201
    order = created.json()
    assert order["status"] == "created" and order["amounts"]["total"] == 7040 and "payments" not in order
    assert order["shipping_address"]["prefecture_name"] == "大阪府" and order["shipping_address"]["address2"] is None
    assert ISO.fullmatch(order["ordered_at"]) and order["paid_at"] is None
    empty = call(client, "POST", "/api/orders", token=token, body={
        "recipient_name": "受取", "postal_code": "1234567", "prefecture_code": "27", "address1": "架空1",
        "phone_number": "0612345678"})
    assert empty.status_code == 409 and error_of(empty)["code"] == "CART_EMPTY"
    listing = call(client, "GET", "/api/orders?page=1", token=token).json()
    assert listing["total_count"] == 1 and listing["results"][0]["total_quantity"] == 2
    order_id = order["order_id"]
    assert call(client, "GET", f"/api/orders/{order_id}", token=token).json()["order_number"] == order["order_number"]
    assert call(client, "GET", f"/api/orders/{order_id}", token=api_token(other_buyer)).status_code == 404
    paid = call(client, "POST", f"/api/orders/{order_id}/payment", token=token)
    assert paid.status_code == 200 and paid.json()["status"] == "paid" and ISO.fullmatch(paid.json()["paid_at"])
    again = call(client, "POST", f"/api/orders/{order_id}/payment", token=token, body={"mock_instruction": "approve"})
    assert again.status_code == 409 and error_of(again)["context"] == {"current_status": "paid"}
    cancelled = call(client, "POST", f"/api/orders/{order_id}/cancel", token=token)
    assert cancelled.json()["status"] == "cancelled"


# trace: FR-031, CMP-002, IF-016
@pytest.mark.django_db
def test_payment_error_statuses(client, clock, buyer, catalog_data):
    from core import testhooks

    token = api_token(buyer)
    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    declined = call(client, "POST", f"/api/orders/{order.order_id}/payment", token=token,
                    body={"mock_instruction": "decline"})
    assert declined.status_code == 409 and error_of(declined)["code"] == "PAYMENT_DECLINED"
    testhooks.set_payment_fault("connection_error")
    failed = call(client, "POST", f"/api/orders/{order.order_id}/payment", token=token, body=None)
    assert failed.status_code == 502 and error_of(failed)["code"] == "PAYMENT_SERVICE_ERROR"
    assert Order.objects.get(pk=order.order_id).status == "created"


# trace: FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, CMP-002, IF-020, IF-021, IF-022, IF-023, IF-024, IF-025
@pytest.mark.django_db
def test_admin_endpoints(client, clock, buyer, admin, catalog_data):
    token = api_token(admin)
    first = place_order_for(buyer, catalog_data["mug_blue"], 1)
    second = place_order_for(buyer, catalog_data["mug_white"], 1)
    set_status(first.order_id, "paid")
    skus = call(client, "GET", "/api/admin/skus?low_stock_only=true", token=token).json()
    assert [row["sku"] for row in skus["results"]] == ["JAR-500", "MUG-WH", "NOTE-DT", "POT-WH"]
    assert skus["page_size"] == 50
    orders = call(client, "GET", "/api/admin/orders?status=paid&status=created", token=token).json()
    assert orders["total_count"] == 2 and orders["results"][0]["buyer_email"] == "buyer1@example.com"
    only_paid = call(client, "GET", "/api/admin/orders?status=paid", token=token).json()
    assert [row["order_id"] for row in only_paid["results"]] == [first.order_id]
    detail = call(client, "GET", f"/api/admin/orders/{first.order_id}", token=token).json()
    assert detail["buyer"]["email"] == "buyer1@example.com" and detail["can_ship"] is True
    shipped = call(client, "POST", f"/api/admin/orders/{first.order_id}/shipment", token=token)
    assert shipped.json()["status"] == "shipped" and shipped.json()["tracking_number"] is None
    bad_tracking = call(client, "POST", f"/api/admin/orders/{second.order_id}/shipment", token=token,
                        body={"tracking_number": "番号"})
    assert bad_tracking.status_code == 400
    delivered = call(client, "POST", f"/api/admin/orders/{first.order_id}/delivery", token=token)
    assert delivered.json()["status"] == "delivered"
    cancelled = call(client, "POST", f"/api/admin/orders/{second.order_id}/cancel", token=token)
    assert cancelled.json()["status"] == "cancelled" and cancelled.json()["payments"] == []
    invalid = call(client, "GET", "/api/admin/orders?ordered_from=2027-04-10&ordered_to=2027-04-09", token=token)
    assert invalid.status_code == 400


# trace: FR-033, CMP-002, IF-018
@pytest.mark.django_db
def test_order_id_with_more_than_4300_digits_is_not_found(client, clock, buyer):
    """CMN-18：識別子として解釈できない（桁数過多の）注文IDは対象なし 404 とし、500 にしない。"""

    response = call(client, "GET", "/api/orders/" + "9" * 4301, token=api_token(buyer))
    assert response.status_code == 404 and error_of(response)["code"] == "NOT_FOUND"


# trace: FR-004, CMP-002, IF-005
@pytest.mark.django_db
def test_deleted_user_token_is_authentication_error(client, clock, buyer):
    """--reset 等で利用者が削除された後のトークンは認証エラー。"""

    token = api_token(buyer)
    from accounts.models import User

    User.objects.filter(pk=buyer.pk).delete()
    assert call(client, "GET", "/api/auth/me", token=token).status_code == 401


# trace: FR-030, CMP-002, IF-015
@pytest.mark.django_db
def test_order_with_line_over_quantity_limit_is_409_quantity_limit_exceeded(client, clock, buyer, catalog_data):
    """FR-030 手順6・E-030-06／IF-015 Error Contract（QR-UT-001）：数量11の明細がある利用中カートの注文確定は
    409 QUANTITY_LIMIT_EXCEEDED、context は IF-010 と同形で requested_quantity＝current_quantity。注文を作成せず
    カート・在庫数量を変更しない。数量11の明細は試験トランザクション内でだけ数量の検査制約を外して準備する。"""

    from catalog.models import Sku

    allow_cart_quantity_over_limit()
    token = api_token(buyer)
    sku = catalog_data["mug_blue"]
    put_in_cart(buyer, sku, 11)
    response = call(client, "POST", "/api/orders", token=token, body={
        "recipient_name": "受取", "postal_code": "1234567", "prefecture_code": "27", "address1": "架空1",
        "phone_number": "0612345678"})
    assert response.status_code == 409
    error = error_of(response)
    assert error["code"] == "QUANTITY_LIMIT_EXCEEDED"
    assert error["context"] == {"sku_id": sku.id, "limit": 10, "current_quantity": 11, "requested_quantity": 11}
    assert Order.objects.count() == 0 and Sku.objects.get(pk=sku.pk).stock_quantity == 20
    cart = call(client, "GET", "/api/cart", token=token).json()
    assert [(item["sku_id"], item["quantity"]) for item in cart["items"]] == [(sku.id, 11)]
