# trace: FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, NFR-SC-03, AC-UC-004-001, AC-UC-004-002
# trace: AC-UC-004-003, AC-UC-004-004, AC-UC-004-005, AC-UC-004-006, AC-UC-004-007, AC-UC-004-008, AC-UC-004-009
# trace: AC-UC-004-010, AC-UC-004-011, AC-UC-004-012, AC-UC-004-013, AC-UC-004-014, AC-UC-004-015, AC-UC-004-016
# trace: AC-UC-004-017, AC-UC-004-018, AC-UC-004-019, AC-UC-004-020, AC-UC-004-021, AC-UC-004-022, AC-UC-004-025
# trace: AC-UC-004-027, AC-UC-005-001, AC-UC-005-002, AC-UC-005-003, AC-UC-005-004, AC-UC-005-005, AC-UC-005-006
# trace: AC-UC-005-007, AC-UC-005-008, AC-UC-005-009, AC-UC-005-010, AC-UC-005-011, AC-UC-005-012, AC-UC-005-013
# trace: AC-UC-005-014, AC-UC-005-015, AC-UC-005-016, AC-UC-005-017, AC-UC-005-018, AC-UC-005-019, AC-UC-005-020
# trace: AC-UC-005-021, AC-UC-005-022, AC-UC-005-023, AC-UC-005-024, AC-UC-005-025, AC-UC-005-029, AC-UC-005-030
# trace: DES-010, CMP-004, CMP-006, CMP-007, IF-001, IF-009, IF-010, IF-011, IF-012, IF-013, IF-014, SEQ-005, SEQ-006
# trace: EC-007, EC-008, EC-009, EC-015, EC-019
"""カート照会・明細追加・数量変更・削除・クーポン適用/解除の Web API と DB（カート・在庫単位・クーポン）の結合試験。"""

from __future__ import annotations

from datetime import timedelta

import pytest
from _helpers import (
    anonymous_api,
    api_for,
    at,
    error_of,
    fields_of,
    make_coupon,
    make_product,
    make_sku,
    make_supplier,
    make_user,
    place_order,
)

COUPON_EXAMPLES = [
    ("percent", 10, 5550, (5550, 555, 4995, 500, 549, 6044)),
    ("fixed", 1000, 6000, (6000, 1000, 5000, 0, 500, 5500)),
    ("fixed", 1000, 800, (800, 800, 0, 500, 50, 550)),
    ("percent", 15, 1999, (1999, 299, 1700, 500, 220, 2420)),
]


# trace: FR-021, DES-010
def _sku(code, price, stock=50):
    supplier = make_supplier("S-" + code)
    product = make_product("P-" + code, "商品" + code)
    return make_sku(product, supplier, code, price=price, stock=stock, spec="規格" + code)


# trace: FR-021, DES-010
def _add(api, sku, quantity):
    return api.post("/api/cart/items", {"sku_id": sku.pk if hasattr(sku, "pk") else sku, "quantity": quantity})


# trace: FR-020, FR-021, IF-009, IF-010, CMP-006, SEQ-005
@pytest.mark.django_db
def test_add_items_merges_quantity_up_to_limit_without_reserving_stock(clock, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-004-001, AC-UC-004-002, AC-UC-004-003, AC-UC-004-004, AC-UC-004-007
    # 検証する受入条件・関連設計: AC-UC-004-020
    from cart.models import Cart

    api = api_for(buyer)
    status, cart = api.get("/api/cart")
    assert status == 200 and cart["items"] == [] and cart["total_quantity"] == 0 and cart["coupon"] is None
    assert cart["amounts"] == {"subtotal": 0, "discount_amount": 0, "discounted_subtotal": 0, "shipping_fee": 0,
                               "tax_amount": 0, "total": 0}
    api.get("/api/cart")
    assert Cart.objects.filter(buyer=buyer, status="active").count() == 1
    blue, white = catalog_data["mug_blue"], catalog_data["mug_white"]
    status, cart = _add(api, blue, 8)
    assert status == 200 and [(i["sku"], i["quantity"]) for i in cart["items"]] == [("MUG-BL", 8)]
    assert set(cart["items"][0]) == {"cart_item_id", "sku_id", "sku", "product_id", "product_name", "spec_name",
                                     "unit_price", "quantity", "line_amount", "stock_quantity"}
    assert _add(api, blue, 2)[1]["items"][0]["quantity"] == 10
    status, body = _add(api, blue, 1)
    assert status == 409 and error_of(body) == "QUANTITY_LIMIT_EXCEEDED"
    assert body["error"]["context"] == {"sku_id": blue.id, "limit": 10, "current_quantity": 10,
                                        "requested_quantity": 11}
    status, body = _add(api, catalog_data["board_l"], 11)
    assert status == 409 and error_of(body) == "QUANTITY_LIMIT_EXCEEDED"
    assert body["error"]["context"]["current_quantity"] == 0
    status, cart = _add(api, white, 3)
    assert status == 200 and cart["total_quantity"] == 13 and [i["sku"] for i in cart["items"]] == ["MUG-BL", "MUG-WH"]
    assert (blue.__class__.objects.get(pk=blue.pk).stock_quantity, white.__class__.objects.get(pk=white.pk)
            .stock_quantity) == (20, 3)


# trace: FR-021, FR-022, IF-010, IF-011, CMP-006
@pytest.mark.django_db
def test_stock_and_limit_judgement_on_add_and_change(clock, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-004-005, AC-UC-004-006, AC-UC-004-008, AC-UC-004-009, AC-UC-004-010
    # 検証する受入条件・関連設計: AC-UC-004-011, AC-UC-004-027
    api = api_for(buyer)
    white, dot = catalog_data["mug_white"], catalog_data["note_dot"]
    status, cart = _add(api, white, 3)
    assert status == 200
    status, body = _add(api, white, 1)
    assert status == 409 and error_of(body) == "OUT_OF_STOCK"
    assert body["error"]["context"] == {"items": [{"sku_id": white.id, "sku": "MUG-WH", "requested_quantity": 4,
                                                   "stock_quantity": 3}]}
    status, body = _add(api, dot, 1)
    assert status == 409 and error_of(body) == "OUT_OF_STOCK"
    status, body = _add(api, white, 11)
    assert status == 409 and error_of(body) == "QUANTITY_LIMIT_EXCEEDED"
    item_id = cart["items"][0]["cart_item_id"]
    white.__class__.objects.filter(pk=white.pk).update(stock_quantity=1)
    status, body = api.patch(f"/api/cart/items/{item_id}", {"quantity": 2})
    assert status == 409 and error_of(body) == "OUT_OF_STOCK"
    blue = catalog_data["mug_blue"]
    status, cart = _add(api, blue, 2)
    blue_id = next(i["cart_item_id"] for i in cart["items"] if i["sku"] == "MUG-BL")
    status, cart = api.patch(f"/api/cart/items/{blue_id}", {"quantity": 10})
    line = next(i for i in cart["items"] if i["sku"] == "MUG-BL")
    assert status == 200 and (line["quantity"], line["line_amount"]) == (10, 15000)
    status, body = api.patch(f"/api/cart/items/{blue_id}", {"quantity": 11})
    assert status == 409 and error_of(body) == "QUANTITY_LIMIT_EXCEEDED"
    assert body["error"]["context"]["current_quantity"] == 10
    assert next(i for i in api.get("/api/cart")[1]["items"] if i["sku"] == "MUG-BL")["quantity"] == 10


# trace: FR-021, FR-022, FR-023, IF-010, IF-011, IF-012, IF-001, EC-015, EC-019
@pytest.mark.django_db
def test_input_validation_precedes_not_found_and_foreign_items_are_not_found(clock, buyer, other_buyer,
                                                                            catalog_data):
    # 検証する受入条件・関連設計: AC-UC-004-012, AC-UC-004-013, AC-UC-004-014
    api, other = api_for(buyer), api_for(other_buyer)
    for quantity in (0, -1, 1.5, "1", True, None):
        status, body = _add(api, 999999, quantity)
        assert status == 400 and fields_of(body) == ["quantity"], quantity
    status, body = api.post("/api/cart/items", {})
    assert status == 400 and set(fields_of(body)) == {"sku_id", "quantity"}
    status, body = api.call("POST", "/api/cart/items", raw="not json").status_code, None
    assert status == 400
    for sku_id in (999999, catalog_data["pot"].id):
        status, body = _add(api, sku_id, 1)
        assert status == 404 and error_of(body) == "NOT_FOUND"
    status, cart = _add(other, catalog_data["mug_blue"], 1)
    foreign = cart["items"][0]["cart_item_id"]
    for target in (foreign, 999999, "abc", "1x"):
        assert api.patch(f"/api/cart/items/{target}", {"quantity": 2})[0] == 404, target
        assert api.delete(f"/api/cart/items/{target}")[0] == 404, target
    status, body = api.patch(f"/api/cart/items/{foreign}", {"quantity": 0})
    assert status == 400 and fields_of(body) == ["quantity"]
    order = place_order(other, catalog_data["note_grid"], 1)
    assert order["status"] == "created"
    assert api_for(other_buyer).patch(f"/api/cart/items/{foreign}", {"quantity": 2})[0] == 404
    status, cart = _add(api, catalog_data["mug_blue"], 1)
    own = cart["items"][0]["cart_item_id"]
    assert api.delete(f"/api/cart/items/{own}")[0] == 200
    assert api.delete(f"/api/cart/items/{own}")[0] == 404
    assert api.patch(f"/api/cart/items/{own}", {"quantity": 1})[0] == 404


# trace: FR-023, FR-026, IF-012, CMP-007, EC-008
@pytest.mark.django_db
def test_amounts_shipping_boundary_delete_and_current_price(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-004-015, AC-UC-004-016, AC-UC-004-017, AC-UC-004-018, AC-UC-004-019
    api = api_for(buyer)
    a, b = _sku("A4999", 4999), _sku("B1", 1)
    status, cart = _add(api, a, 1)
    assert cart["amounts"] == {"subtotal": 4999, "discount_amount": 0, "discounted_subtotal": 4999,
                               "shipping_fee": 500, "tax_amount": 549, "total": 6048}
    status, cart = _add(api, b, 1)
    assert cart["amounts"] == {"subtotal": 5000, "discount_amount": 0, "discounted_subtotal": 5000,
                               "shipping_fee": 0, "tax_amount": 500, "total": 5500}
    a.__class__.objects.filter(pk=a.pk).update(price=5001)
    line = next(i for i in api.get("/api/cart")[1]["items"] if i["sku"] == "A4999")
    assert (line["unit_price"], line["line_amount"]) == (5001, 5001)
    make_coupon("KEEP", value=100)
    assert api.post("/api/cart/coupon", {"coupon_code": "KEEP"})[0] == 200
    for item in api.get("/api/cart")[1]["items"]:
        status, cart = api.delete(f"/api/cart/items/{item['cart_item_id']}")
        assert status == 200
    assert cart["items"] == [] and cart["coupon"]["coupon_code"] == "KEEP"
    assert cart["coupon"]["is_applicable"] is False and cart["coupon"]["inapplicable_reason"] == "empty_cart"
    assert set(cart["amounts"].values()) == {0}
    assert (a.__class__.objects.get(pk=a.pk).stock_quantity, b.__class__.objects.get(pk=b.pk).stock_quantity) == (50,
                                                                                                                50)


# trace: FR-024, FR-026, IF-013, CMP-007, EC-009, SEQ-006
@pytest.mark.django_db
@pytest.mark.parametrize(("dtype", "value", "price", "expected"), COUPON_EXAMPLES)
def test_coupon_discount_examples(clock, buyer, dtype, value, price, expected):
    # 検証する受入条件・関連設計: AC-UC-005-001, AC-UC-005-002, AC-UC-005-003, AC-UC-005-004, AC-UC-005-005
    # 検証する受入条件・関連設計: AC-UC-005-006
    api = api_for(buyer)
    _add(api, _sku("C" + str(price), price), 1)
    make_coupon("AB-12-CD34-EF56-GH78", discount_type=dtype, value=value)
    status, cart = api.post("/api/cart/coupon", {"coupon_code": "  ab-12-cd34-ef56-gh78 "})
    assert status == 200
    amounts = cart["amounts"]
    assert tuple(amounts[k] for k in ("subtotal", "discount_amount", "discounted_subtotal", "shipping_fee",
                                      "tax_amount", "total")) == expected
    assert cart["coupon"]["coupon_code"] == "AB-12-CD34-EF56-GH78" and cart["coupon"]["is_applicable"] is True


# trace: FR-024, IF-013
@pytest.mark.django_db
def test_coupon_validation_and_judgement_order(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-005-007, AC-UC-005-008, AC-UC-005-009, AC-UC-005-010, AC-UC-005-011
    # 検証する受入条件・関連設計: AC-UC-005-030
    api = api_for(buyer)
    make_coupon("FIRST")
    make_coupon("SECOND")
    for code in ("A" * 21, "AB_C", "   ", None):
        status, body = api.post("/api/cart/coupon", {"coupon_code": code} if code is not None else {})
        assert status == 400 and fields_of(body) == ["coupon_code"], code
    status, body = api.post("/api/cart/coupon", {"coupon_code": "FIRST"})
    assert status == 409 and error_of(body) == "CART_EMPTY" and body["error"]["context"] == {}
    _add(api, _sku("X1", 1000), 1)
    assert api.post("/api/cart/coupon", {"coupon_code": "NOPE"})[1]["error"]["code"] == "COUPON_NOT_FOUND"
    assert api.post("/api/cart/coupon", {"coupon_code": "FIRST"})[0] == 200
    for code in ("SECOND", "FIRST", "NOPE"):
        status, body = api.post("/api/cart/coupon", {"coupon_code": code})
        assert status == 409 and error_of(body) == "COUPON_ALREADY_APPLIED"
        assert body["error"]["context"] == {"coupon_code": "FIRST"}
    assert api.get("/api/cart")[1]["coupon"]["coupon_code"] == "FIRST"


# trace: FR-024, IF-013, EC-007
@pytest.mark.django_db
def test_coupon_period_and_minimum_boundaries(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-005-012, AC-UC-005-013, AC-UC-005-014, AC-UC-005-015, AC-UC-005-016
    # 検証する受入条件・関連設計: AC-UC-005-017, AC-UC-005-029, AC-UC-005-030
    api = api_for(buyer)

    def move(value):
        clock.set(value)
        api.login(buyer.email)

    _add(api, _sku("M3000", 3000), 1)
    start, end = at(2027, 5, 1, 0, 0, 0), at(2027, 5, 31, 23, 59, 59)
    make_coupon("PERIOD", valid_from=start, valid_to=end, minimum=3000)
    make_coupon("MIN", minimum=3001)
    make_coupon("BOTH", valid_from=start, valid_to=end, minimum=9999)
    move(start - timedelta(seconds=1))
    status, body = api.post("/api/cart/coupon", {"coupon_code": "PERIOD"})
    assert status == 409 and error_of(body) == "COUPON_NOT_STARTED"
    assert body["error"]["context"] == {"valid_from": "2027-05-01T00:00:00+09:00",
                                        "valid_to": "2027-05-31T23:59:59+09:00"}
    assert error_of(api.post("/api/cart/coupon", {"coupon_code": "BOTH"})[1]) == "COUPON_NOT_STARTED"
    move(start)
    assert api.post("/api/cart/coupon", {"coupon_code": "PERIOD"})[0] == 200
    api.delete("/api/cart/coupon")
    move(end + timedelta(microseconds=999000))
    assert api.post("/api/cart/coupon", {"coupon_code": "PERIOD"})[0] == 200
    api.delete("/api/cart/coupon")
    move(end + timedelta(seconds=1))
    assert error_of(api.post("/api/cart/coupon", {"coupon_code": "PERIOD"})[1]) == "COUPON_EXPIRED"
    move(at(2027, 5, 10))
    status, body = api.post("/api/cart/coupon", {"coupon_code": "MIN"})
    assert status == 409 and error_of(body) == "COUPON_MINIMUM_NOT_MET"
    assert body["error"]["context"] == {"minimum_amount": 3001, "subtotal": 3000}


# trace: FR-025, FR-026, IF-014, IF-009, CMP-007
@pytest.mark.django_db
def test_coupon_release_and_applicability_recomputed_on_view(clock, buyer, other_buyer):
    # 検証する受入条件・関連設計: AC-UC-005-018, AC-UC-005-019, AC-UC-005-020, AC-UC-005-021, AC-UC-005-022
    # 検証する受入条件・関連設計: AC-UC-005-023
    api = api_for(buyer)

    def move(value):
        clock.set(value)
        api.login(buyer.email)

    status, cart = api.delete("/api/cart/coupon")
    assert status == 200 and cart["coupon"] is None
    sku = _sku("R2000", 2000)
    status, cart = _add(api, sku, 3)
    make_coupon("MIN5", value=500, minimum=5000, valid_to=at(2027, 4, 30, 23, 59, 59))
    assert api.post("/api/cart/coupon", {"coupon_code": "MIN5"})[1]["amounts"]["discount_amount"] == 500
    item = cart["items"][0]["cart_item_id"]
    status, cart = api.patch(f"/api/cart/items/{item}", {"quantity": 2})
    assert cart["coupon"]["coupon_code"] == "MIN5" and cart["amounts"]["discount_amount"] == 0
    assert cart["coupon"]["is_applicable"] is False and cart["coupon"]["inapplicable_reason"] == "below_minimum"
    status, cart = api.patch(f"/api/cart/items/{item}", {"quantity": 3})
    assert cart["coupon"]["is_applicable"] is True and cart["amounts"]["discount_amount"] == 500
    move(at(2027, 5, 1, 0, 0, 0))
    cart = api.get("/api/cart")[1]
    assert cart["coupon"]["inapplicable_reason"] == "expired" and cart["amounts"]["discount_amount"] == 0
    move(at(2027, 4, 15, 10))
    status, cart = api.delete("/api/cart/coupon")
    assert cart["coupon"] is None and cart["amounts"]["discount_amount"] == 0 and cart["amounts"]["subtotal"] == 6000
    assert api.delete("/api/cart/coupon")[0] == 200
    other = api_for(other_buyer)
    _add(other, sku, 3)
    assert other.post("/api/cart/coupon", {"coupon_code": "MIN5"})[0] == 200
    assert api.post("/api/cart/coupon", {"coupon_code": "MIN5"})[0] == 200
    status, order = other.post("/api/orders", {"recipient_name": "受取 花子", "postal_code": "1234567",
                                               "prefecture_code": "13", "address1": "架空区1",
                                               "phone_number": "0312345678"})
    assert status == 201 and order["coupon"]["coupon_code"] == "MIN5"
    _add(other, sku, 3)
    assert other.post("/api/cart/coupon", {"coupon_code": "MIN5"})[0] == 200


# trace: FR-020, FR-021, FR-024, FR-025, NFR-SC-03, IF-001, CMP-004
@pytest.mark.django_db
def test_cart_operations_require_buyer_and_auth_precedes_validation(clock, buyer, admin, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-004-021, AC-UC-004-022, AC-UC-005-024, AC-UC-005-025
    anon, admin_api = anonymous_api(), api_for(admin)
    operations = [("GET", "/api/cart", None), ("POST", "/api/cart/items", {"quantity": "bad"}),
                  ("PATCH", "/api/cart/items/1", {"quantity": "bad"}), ("DELETE", "/api/cart/items/1", None),
                  ("POST", "/api/cart/coupon", {"coupon_code": "!!"}), ("DELETE", "/api/cart/coupon", None)]
    from cart.models import Cart

    for method, path, data in operations:
        status, body = anon.json(method, path, data)
        assert status == 401 and error_of(body) == "AUTHENTICATION_REQUIRED", path
        status, body = admin_api.json(method, path, data)
        assert status == 403 and error_of(body) == "PERMISSION_DENIED", path
    assert Cart.objects.count() == 0


# trace: FR-021, IF-010, CMP-006
@pytest.mark.django_db(transaction=True)
def test_concurrent_adds_to_same_cart_never_exceed_limit(clock, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-004-025
    from cart.models import CartItem

    user = make_user("race.cart@example.com")
    sku = _sku("RACE", 100, stock=100)
    apis = [api_for(user) for _ in range(6)]
    apis[0].get("/api/cart")
    results = sdlc_test_support.parallel_start([close_connections(lambda a=a: _add(a, sku, 3)[0]) for a in apis])
    statuses = sorted(item["value"] for item in results)
    assert statuses == [200, 200, 200, 409, 409, 409]
    assert CartItem.objects.get(sku=sku).quantity == 9
