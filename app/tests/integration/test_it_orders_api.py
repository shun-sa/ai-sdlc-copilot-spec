# trace: FR-030, FR-031, FR-032, FR-033, FR-034, FR-045, NFR-LG-06, NFR-OM-06, NFR-PF-07, NFR-SC-03, NFR-SC-24
# trace: NFR-US-10, IFR-001, AC-UC-006-001, AC-UC-006-002, AC-UC-006-003, AC-UC-006-004, AC-UC-006-005, AC-UC-006-006
# trace: AC-UC-006-007, AC-UC-006-008, AC-UC-006-009, AC-UC-006-010, AC-UC-006-011, AC-UC-006-012, AC-UC-006-013
# trace: AC-UC-006-014, AC-UC-006-015, AC-UC-006-016, AC-UC-006-017, AC-UC-006-018, AC-UC-006-019, AC-UC-006-020
# trace: AC-UC-006-021, AC-UC-006-022, AC-UC-006-024, AC-UC-006-025, AC-UC-006-031, AC-UC-006-032, AC-UC-007-001
# trace: AC-UC-007-003, AC-UC-007-004, AC-UC-007-006, AC-UC-007-007, AC-UC-007-008, AC-UC-007-009, AC-UC-007-010
# trace: AC-UC-007-011, AC-UC-007-012, AC-UC-007-013, AC-UC-007-014, AC-UC-007-015, AC-UC-007-016, AC-UC-007-018
# trace: AC-UC-007-019, AC-UC-008-001, AC-UC-008-002, AC-UC-008-003, AC-UC-008-004, AC-UC-008-005, AC-UC-008-006
# trace: AC-UC-008-007, AC-UC-008-008, AC-UC-008-009, AC-UC-008-010, AC-UC-008-011, AC-UC-008-012, AC-UC-008-015
# trace: AC-UC-009-001, AC-UC-009-002, AC-UC-009-005, AC-UC-009-006, AC-UC-009-007, AC-UC-009-008, AC-UC-009-009
# trace: AC-UC-009-010, AC-UC-012-011, DES-010, CMP-004, CMP-007, CMP-008, CMP-009, CMP-010, CMP-013, IF-015, IF-016
# trace: IF-017, IF-018, IF-019, IF-026, SEQ-007, SEQ-008, SEQ-009, SEQ-010, DF-007, DF-008, DF-009, EC-001, EC-002
# trace: EC-003, EC-004, EC-005, EC-006, EC-014, EC-016, EC-017, EC-018
"""注文確定・支払（模擬決済）・注文履歴・注文詳細・購入者キャンセルの Web API と DB・決済模擬の結合試験。"""

from __future__ import annotations

import re
from datetime import timedelta

import pytest
from _helpers import (
    SHIPPING,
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
    set_status,
    stock_of,
)


# trace: FR-030, DES-010
def _sku(code, price, stock=50, product=None):
    supplier = make_supplier("S-" + code)
    product = product or make_product("P-" + code, "商品" + code)
    return make_sku(product, supplier, code, price=price, stock=stock, spec="規格" + code)


# trace: FR-030, DES-010
def _add(api, sku, quantity):
    status, body = api.post("/api/cart/items", {"sku_id": sku.pk, "quantity": quantity})
    assert status == 200, body
    return body


# trace: FR-030, FR-033, IF-015, IF-018, CMP-008, CMP-007, SEQ-007, DF-007
@pytest.mark.django_db
def test_place_order_creates_records_reserves_stock_and_fixes_prices(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-006-001, AC-UC-006-002, AC-UC-006-005, AC-UC-006-006, AC-UC-008-006
    # 検証する受入条件・関連設計: AC-UC-008-015
    from cart.models import Cart
    from orders.models import Order, ShippingAddress

    api = api_for(buyer)
    first, second = _sku("O-A", 3000, 10), _sku("O-B", 1500, 5)
    _add(api, first, 2)
    _add(api, second, 1)
    make_coupon("TENOFF", discount_type="percent", value=10)
    api.post("/api/cart/coupon", {"coupon_code": "TENOFF"})
    data = dict(SHIPPING, recipient_name="  受取 花子  ", postal_code="123-4567", phone_number="090-1234-5678")
    status, order = api.post("/api/orders", data)
    assert status == 201
    assert re.fullmatch(r"PO-\d{8}", order["order_number"]) and order["status"] == "created"
    assert order["ordered_at"] == "2027-04-15T10:00:00+09:00"
    assert (order["paid_at"], order["shipped_at"], order["delivered_at"], order["cancelled_at"],
            order["tracking_number"]) == (None, None, None, None, None)
    assert [(i["sku"], i["unit_price"], i["quantity"], i["line_amount"]) for i in order["items"]] == [
        ("O-A", 3000, 2, 6000), ("O-B", 1500, 1, 1500)]
    assert order["coupon"] == {"coupon_code": "TENOFF", "discount_type": "percent", "discount_value": 10}
    assert order["amounts"] == {"subtotal": 7500, "discount_amount": 750, "discounted_subtotal": 6750,
                                "shipping_fee": 0, "tax_amount": 675, "total": 7425}
    assert order["shipping_address"] == {"recipient_name": "受取 花子", "postal_code": "1234567",
                                         "prefecture_code": "13", "prefecture_name": "東京都",
                                         "address1": "架空区架空町1-2-3", "address2": "架空ビル101",
                                         "phone_number": "09012345678"}
    assert order["status_history"] == [{"from_status": None, "to_status": "created",
                                        "changed_at": "2027-04-15T10:00:00+09:00", "actor_role": "buyer"}]
    assert (order["can_pay"], order["can_cancel"]) == (True, True)
    assert "payments" not in order and "buyer" not in order
    assert (stock_of(first), stock_of(second)) == (8, 4)
    assert Cart.objects.get(buyer=buyer, status="ordered") and not Cart.objects.filter(status="active").exists()
    first.__class__.objects.filter(pk=first.pk).update(price=9999)
    status, again = api.get(f"/api/orders/{order['order_id']}")
    assert status == 200 and again["items"][0]["unit_price"] == 3000 and again["amounts"]["total"] == 7425
    assert ShippingAddress.objects.get(order_id=order["order_id"]).postal_code == "1234567"
    assert Order.objects.get(pk=order["order_id"]).total == 7425


# trace: FR-030, IF-015, CMP-007
@pytest.mark.django_db
def test_order_shipping_boundary_and_maximum_address_values(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-006-003, AC-UC-006-004, AC-UC-006-007
    api = api_for(buyer)
    _add(api, _sku("S5999", 5999), 1)
    make_coupon("ONE000", value=1000)
    api.post("/api/cart/coupon", {"coupon_code": "ONE000"})
    status, order = api.post("/api/orders", SHIPPING)
    assert status == 201 and order["amounts"]["discounted_subtotal"] == 4999 and order["amounts"]["shipping_fee"] == 500
    _add(api, _sku("S5000", 5000), 1)
    data = {"recipient_name": "名" * 50, "postal_code": "1234567", "prefecture_code": "47",
            "address1": "住" * 100, "address2": "建" * 100, "phone_number": "09012345678"}
    status, order = api.post("/api/orders", data)
    assert status == 201 and order["amounts"]["shipping_fee"] == 0 and order["amounts"]["total"] == 5500
    assert order["shipping_address"]["prefecture_name"] == "沖縄県"


# trace: FR-030, IF-015
@pytest.mark.django_db
def test_order_shipping_validation_lists_all_fields_and_precedes_cart_empty(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-006-008, AC-UC-006-009, AC-UC-006-010, AC-UC-006-011, AC-UC-006-012
    # 検証する受入条件・関連設計: AC-UC-006-013
    from orders.models import Order

    api = api_for(buyer)
    status, body = api.post("/api/orders", dict(SHIPPING, postal_code="12345"))
    assert status == 400 and fields_of(body) == ["postal_code"]
    status, body = api.post("/api/orders", SHIPPING)
    assert status == 409 and error_of(body) == "CART_EMPTY"
    _add(api, _sku("V1", 1000), 1)
    for postal in ("123456", "12345678", "1234-567", "123 4567", "〒123-4567", "１２３４５６７"):
        assert fields_of(api.post("/api/orders", dict(SHIPPING, postal_code=postal))[1]) == ["postal_code"], postal
    for pref in ("00", "48", "1"):
        assert fields_of(api.post("/api/orders", dict(SHIPPING, prefecture_code=pref))[1]) == ["prefecture_code"]
    for phone in ("031234567", "031234567890", "03-1234-567a"):
        assert fields_of(api.post("/api/orders", dict(SHIPPING, phone_number=phone))[1]) == ["phone_number"], phone
    over = dict(SHIPPING, recipient_name="名" * 51, address1="住" * 101, address2="建" * 101)
    assert set(fields_of(api.post("/api/orders", over)[1])) == {"recipient_name", "address1", "address2"}
    status, body = api.post("/api/orders", {"recipient_name": " ", "postal_code": "", "prefecture_code": "",
                                            "address1": "", "phone_number": ""})
    assert status == 400 and set(fields_of(body)) == {"recipient_name", "postal_code", "prefecture_code", "address1",
                                                     "phone_number"}
    assert Order.objects.count() == 0


# trace: FR-030, IF-015, EC-017, CMP-008
@pytest.mark.django_db
def test_order_business_rules_order_and_no_partial_changes(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-006-014, AC-UC-006-015, AC-UC-006-016, AC-UC-006-017, AC-UC-006-018
    # 検証する受入条件・関連設計: AC-UC-006-031, AC-UC-006-032
    from orders.models import Order

    api = api_for(buyer)
    hidden_product = make_product("P-HID", "販売終了品")
    hidden = _sku("H1", 1000, 5, product=hidden_product)
    short_a, short_b, fine = _sku("SA", 2000, 3), _sku("SB", 2000, 2), _sku("OK", 2000, 9)
    _add(api, fine, 1)
    _add(api, short_a, 3)
    _add(api, short_b, 2)
    _add(api, hidden, 1)
    short_a.__class__.objects.filter(pk__in=[short_a.pk, short_b.pk]).update(stock_quantity=1)
    hidden_product.__class__.objects.filter(pk=hidden_product.pk).update(is_published=False)
    make_coupon("ENDS", valid_to=at(2027, 4, 15, 10, 0, 0), minimum=0)
    api.post("/api/cart/coupon", {"coupon_code": "ENDS"})
    clock.set(at(2027, 4, 15, 10, 0, 1))
    status, body = api.post("/api/orders", SHIPPING)
    assert status == 409 and error_of(body) == "PRODUCT_NOT_AVAILABLE"
    assert body["error"]["context"] == {"sku_ids": [hidden.id]}
    item = next(i for i in api.get("/api/cart")[1]["items"] if i["sku"] == "H1")
    api.delete(f"/api/cart/items/{item['cart_item_id']}")
    status, body = api.post("/api/orders", SHIPPING)
    assert status == 409 and error_of(body) == "COUPON_EXPIRED"
    clock.set(at(2027, 4, 15, 10, 0, 0, 900000))
    status, body = api.post("/api/orders", SHIPPING)
    assert status == 409 and error_of(body) == "OUT_OF_STOCK"
    assert body["error"]["context"] == {"items": [
        {"sku_id": short_a.id, "sku": "SA", "requested_quantity": 3, "stock_quantity": 1},
        {"sku_id": short_b.id, "sku": "SB", "requested_quantity": 2, "stock_quantity": 1}]}
    assert (stock_of(fine), stock_of(short_a), stock_of(short_b)) == (9, 1, 1) and Order.objects.count() == 0
    for row in api.get("/api/cart")[1]["items"]:
        if row["sku"] in ("SA", "SB"):
            api.delete(f"/api/cart/items/{row['cart_item_id']}")
    api.delete("/api/cart/coupon")
    make_coupon("MIN", minimum=2001)
    fine_item = api.get("/api/cart")[1]["items"][0]["cart_item_id"]
    api.patch(f"/api/cart/items/{fine_item}", {"quantity": 2})
    assert api.post("/api/cart/coupon", {"coupon_code": "MIN"})[0] == 200
    api.patch(f"/api/cart/items/{fine_item}", {"quantity": 1})
    status, body = api.post("/api/orders", SHIPPING)
    assert status == 409 and error_of(body) == "COUPON_MINIMUM_NOT_MET"
    assert body["error"]["context"] == {"minimum_amount": 2001, "subtotal": 2000}
    assert stock_of(fine) == 9 and Order.objects.count() == 0


# trace: FR-030, NFR-OM-06, IF-015, EC-018, CMP-013
@pytest.mark.django_db
def test_system_error_during_order_rolls_back_everything(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-006-022
    from core import testhooks
    from orders.models import Order

    api = api_for(buyer)
    sku = _sku("F1", 1000, 5)
    _add(api, sku, 2)
    testhooks.set_fail_point("order_place_after_stock")
    status, body = api.post("/api/orders", SHIPPING)
    assert status == 500 and error_of(body) == "INTERNAL_ERROR"
    assert "Traceback" not in str(body) and "InjectedFault" not in str(body)
    assert stock_of(sku) == 5 and Order.objects.count() == 0 and len(api.get("/api/cart")[1]["items"]) == 1
    testhooks.set_fail_point("order_place_after_stock", False)
    assert api.post("/api/orders", SHIPPING)[0] == 201


# trace: FR-030, NFR-SC-03, IF-015, CMP-004
@pytest.mark.django_db
def test_order_requires_buyer_login(clock, admin):
    # 検証する受入条件・関連設計: AC-UC-006-024, AC-UC-006-025
    status, body = anonymous_api().post("/api/orders", {"postal_code": "bad"})
    assert status == 401 and error_of(body) == "AUTHENTICATION_REQUIRED"
    status, body = api_for(admin).post("/api/orders", SHIPPING)
    assert status == 403 and error_of(body) == "PERMISSION_DENIED"


# trace: FR-030, NFR-PF-07, NFR-LG-06, IF-015, EC-001, CMP-008
@pytest.mark.django_db(transaction=True)
def test_parallel_orders_never_oversell_ten_trials(clock, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-006-019, AC-UC-006-020
    from orders.models import Order, OrderItem

    users = [make_user(f"par{n}@example.com") for n in range(10)]
    apis = [api_for(user) for user in users]
    sku = _sku("PAR", 100, stock=0)
    for trial in range(10):
        sku.__class__.objects.filter(pk=sku.pk).update(stock_quantity=5)
        for api in apis:
            _add(api, sku, 1)
        before = Order.objects.count()
        results = sdlc_test_support.parallel_start(
            [close_connections(lambda a=a: a.post("/api/orders", SHIPPING)) for a in apis])
        statuses = sorted(item["value"][0] for item in results)
        assert statuses == [201] * 5 + [409] * 5, (trial, statuses)
        assert all(error_of(item["value"][1]) == "OUT_OF_STOCK" for item in results if item["value"][0] == 409)
        assert stock_of(sku) == 0 and Order.objects.count() - before == 5
        from django.db.models import Sum

        assert OrderItem.objects.filter(sku=sku).aggregate(total=Sum("quantity"))["total"] == 5 * (trial + 1)
        for api in apis:
            for row in api.get("/api/cart")[1]["items"]:
                api.delete(f"/api/cart/items/{row['cart_item_id']}")
    two = [make_user("one.a@example.com"), make_user("one.b@example.com")]
    single = _sku("ONE", 100, stock=1)
    two_apis = [api_for(user) for user in two]
    for api in two_apis:
        _add(api, single, 1)
    results = sdlc_test_support.parallel_start(
        [close_connections(lambda a=a: a.post("/api/orders", SHIPPING)[0]) for a in two_apis])
    assert sorted(item["value"] for item in results) == [201, 409] and stock_of(single) == 0


# trace: FR-030, NFR-US-10, IF-015, EC-002
@pytest.mark.django_db(transaction=True)
def test_double_submission_of_same_cart_creates_single_order(clock, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-006-021
    from orders.models import Order

    user = make_user("double@example.com")
    api = api_for(user)
    sku = _sku("DBL", 100, stock=10)
    _add(api, sku, 2)
    results = sdlc_test_support.parallel_start(
        [close_connections(lambda: api.post("/api/orders", SHIPPING)) for _ in range(2)])
    statuses = sorted(item["value"][0] for item in results)
    assert statuses == [201, 409]
    assert [error_of(i["value"][1]) for i in results if i["value"][0] == 409] == ["CART_EMPTY"]
    assert Order.objects.filter(buyer=user).count() == 1 and stock_of(sku) == 8


# trace: FR-031, IFR-001, NFR-SC-24, IF-016, IF-026, CMP-009, CMP-010, SEQ-008, DF-008
@pytest.mark.django_db
def test_payment_approve_decline_and_request_contents(clock, buyer, monkeypatch):
    # 検証する受入条件・関連設計: AC-UC-007-001, AC-UC-007-003, AC-UC-007-004, AC-UC-007-006, AC-UC-007-016
    import socket

    from orders.models import OrderStatusHistory, PaymentRecord
    from payments.mock import MockPaymentGateway

    requests, connects = [], []
    original = MockPaymentGateway.charge
    monkeypatch.setattr(MockPaymentGateway, "charge", lambda self, req: requests.append(req) or original(self, req))
    real_connect = socket.socket.connect
    monkeypatch.setattr(socket.socket, "connect", lambda self, addr: connects.append(addr) or real_connect(self, addr))
    api = api_for(buyer)
    order = place_order(api, _sku("PAY", 2000), 1)
    oid = order["order_id"]
    status, body = api.post(f"/api/orders/{oid}/payment", {"mock_instruction": " decline "})
    assert status == 409 and error_of(body) == "PAYMENT_DECLINED" and body["error"]["context"] == {}
    assert api.get(f"/api/orders/{oid}")[1]["status"] == "created"
    assert list(PaymentRecord.objects.filter(order_id=oid).values_list("result", "transaction_ref")) == [
        ("declined", None)]
    clock.set(at(2027, 4, 15, 11))
    status, paid = api.post(f"/api/orders/{oid}/payment")
    assert status == 200 and paid["status"] == "paid" and paid["paid_at"] == "2027-04-15T11:00:00+09:00"
    assert (paid["can_pay"], paid["can_cancel"]) == (False, True) and "payments" not in paid
    approved = PaymentRecord.objects.get(order_id=oid, result="approved")
    assert re.fullmatch(r"MOCK-[A-Z0-9]{16}", approved.transaction_ref) and approved.amount == order["amounts"]["total"]
    assert OrderStatusHistory.objects.filter(order_id=oid, to_status="paid", from_status="created").count() == 1
    status, body = api.post(f"/api/orders/{oid}/payment", {"mock_instruction": "approve"})
    assert status == 409 and error_of(body) == "INVALID_ORDER_STATUS" and body["error"]["context"] == {
        "current_status": "paid"}
    assert PaymentRecord.objects.filter(order_id=oid).count() == 2
    assert [(r.order_number, r.amount, r.currency, r.mock_instruction) for r in requests] == [
        (order["order_number"], order["amounts"]["total"], "JPY", "decline"),
        (order["order_number"], order["amounts"]["total"], "JPY", "approve")]
    flat = " ".join(str(vars(r)) if hasattr(r, "__dict__") else str(r) for r in requests)
    for private in ("受取 花子", "buyer1@example.com", "0312345678", "架空区", "購入 一郎"):
        assert private not in flat
    assert [addr for addr in connects if not str(addr[0]).startswith(("127.", "::1", "localhost"))] == []


# trace: FR-031, NFR-SC-03, IF-016, EC-016, CMP-009
@pytest.mark.django_db
def test_payment_validation_ownership_status_and_roles(clock, buyer, other_buyer, admin):
    # 検証する受入条件・関連設計: AC-UC-007-007, AC-UC-007-008, AC-UC-007-009, AC-UC-007-010, AC-UC-007-011
    # 検証する受入条件・関連設計: AC-UC-007-012, AC-UC-007-018
    from orders.models import PaymentRecord

    api, other = api_for(buyer), api_for(other_buyer)
    sku = _sku("PV", 1000)
    orders = [place_order(api, sku, 1)["order_id"] for _ in range(4)]
    for oid, status_value in zip(orders[1:], ("shipped", "delivered", "cancelled"), strict=True):
        set_status(oid, status_value)
        status, body = api.post(f"/api/orders/{oid}/payment")
        assert status == 409 and body["error"]["context"] == {"current_status": status_value}
    status, body = api.post(f"/api/orders/{orders[0]}/payment", {"mock_instruction": "maybe"})
    assert status == 400 and fields_of(body) == ["mock_instruction"]
    status, body = other.post(f"/api/orders/{orders[1]}/payment", {"mock_instruction": "maybe"})
    assert status == 400 and fields_of(body) == ["mock_instruction"]
    for target in (orders[0], 999999, "abc"):
        status, body = other.post(f"/api/orders/{target}/payment")
        assert status == 404 and error_of(body) == "NOT_FOUND", target
    assert api_for(admin).post(f"/api/orders/{orders[0]}/payment")[0] == 403
    assert anonymous_api().post(f"/api/orders/{orders[0]}/payment", {"mock_instruction": "x"})[0] == 401
    assert PaymentRecord.objects.count() == 0
    assert api.post(f"/api/orders/{orders[0]}/payment")[0] == 200
    status, cancelled = api.post(f"/api/orders/{orders[0]}/cancel")
    assert status == 200 and cancelled["status"] == "cancelled"


# trace: FR-031, IFR-001, NFR-OM-06, IF-026, EC-005, EC-006, CMP-009, CMP-010
@pytest.mark.django_db
def test_payment_service_timeout_and_invalid_responses_are_integration_errors(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-007-014, AC-UC-007-015
    import time

    from core import testhooks
    from orders.models import PaymentRecord

    api = api_for(buyer)
    oid = place_order(api, _sku("PE", 1000), 1)["order_id"]
    modes = ["connection_error", "invalid_result", "missing_transaction_ref", "invalid_transaction_ref",
             "missing_processed_at"]
    for mode in modes:
        testhooks.set_payment_fault(mode)
        status, body = api.post(f"/api/orders/{oid}/payment")
        assert status == 502 and error_of(body) == "PAYMENT_SERVICE_ERROR", mode
    testhooks.set_payment_fault("missing_decline_reason")
    assert api.post(f"/api/orders/{oid}/payment", {"mock_instruction": "decline"})[0] == 502
    testhooks.set_payment_fault(None, delay_seconds=10.5)
    started = time.monotonic()
    status, body = api.post(f"/api/orders/{oid}/payment")
    elapsed = time.monotonic() - started
    assert status == 502 and 9.5 <= elapsed < 15
    time.sleep(1)
    assert api.get(f"/api/orders/{oid}")[1]["status"] == "created"
    assert list(PaymentRecord.objects.filter(order_id=oid).values_list("result", flat=True)) == ["error"] * 7
    testhooks.set_payment_fault(None)
    assert api.post(f"/api/orders/{oid}/payment")[1]["status"] == "paid"


# trace: FR-031, FR-034, FR-045, IF-016, IF-019, EC-003, EC-004
@pytest.mark.django_db(transaction=True)
def test_concurrent_payments_and_payment_vs_cancel_are_serialized(clock, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-007-013, AC-UC-007-019, AC-UC-012-011
    from orders.models import Order, PaymentRecord

    user = make_user("payrace@example.com")
    staff = make_user("payrace.admin@example.com", role="admin")
    api, admin_api = api_for(user), api_for(staff)
    sku = _sku("PR", 1000, stock=20)
    oid = place_order(api, sku, 1)["order_id"]
    results = sdlc_test_support.parallel_start(
        [close_connections(lambda: api.post(f"/api/orders/{oid}/payment")[0]) for _ in range(3)])
    assert sorted(item["value"] for item in results) == [200, 409, 409]
    assert PaymentRecord.objects.filter(order_id=oid, result="approved").count() == 1
    for canceller in (lambda o: api.post(f"/api/orders/{o}/cancel"),
                      lambda o: admin_api.post(f"/api/admin/orders/{o}/cancel")):
        target = place_order(api, sku, 1)["order_id"]
        results = sdlc_test_support.parallel_start([
            close_connections(lambda t=target: api.post(f"/api/orders/{t}/payment")[0]),
            close_connections(lambda t=target, c=canceller: c(t)[0])])
        pay_status, cancel_status = (item["value"] for item in results)
        order = Order.objects.get(pk=target)
        approved = PaymentRecord.objects.filter(order_id=target, result="approved").count()
        assert order.status == "cancelled" and cancel_status == 200
        assert (pay_status, approved) in ((200, 1), (409, 0))


# trace: FR-032, IF-017, CMP-008, SEQ-009, EC-014
@pytest.mark.django_db
def test_order_history_ordering_paging_and_validation(clock, buyer, other_buyer):
    # 検証する受入条件・関連設計: AC-UC-008-001, AC-UC-008-002, AC-UC-008-003, AC-UC-008-004, AC-UC-008-005
    api, other = api_for(buyer), api_for(other_buyer)
    assert api.get("/api/orders")[1] == {"results": [], "page": 1, "page_size": 20, "total_count": 0,
                                         "total_pages": 0}
    sku = _sku("HIS", 100, stock=100)
    place_order(other, sku, 1)
    numbers = []
    for index in range(22):
        clock.set(at(2027, 4, 15, 10, 0, 0) + timedelta(minutes=index // 2))
        numbers.append(place_order(api, sku, 1)["order_number"])
    status, page1 = api.get("/api/orders")
    assert status == 200 and (page1["total_count"], page1["total_pages"], len(page1["results"])) == (22, 2, 20)
    listed = [row["order_number"] for row in page1["results"]] + [
        row["order_number"] for row in api.get("/api/orders?page=2")[1]["results"]]
    assert listed == sorted(numbers, reverse=True)
    assert set(page1["results"][0]) == {"order_id", "order_number", "ordered_at", "status", "total", "total_quantity"}
    assert api.get("/api/orders?page=3")[1]["results"] == []
    for page in ("0", "-1", "x", "1.5"):
        status, body = api.get(f"/api/orders?page={page}")
        assert status == 400 and fields_of(body) == ["page"]


# trace: FR-033, NFR-SC-03, IF-018, EC-016
@pytest.mark.django_db
def test_order_detail_history_flags_and_access(clock, buyer, other_buyer, admin):
    # 検証する受入条件・関連設計: AC-UC-008-007, AC-UC-008-008, AC-UC-008-009, AC-UC-008-010, AC-UC-008-011
    # 検証する受入条件・関連設計: AC-UC-008-012
    api = api_for(buyer)
    oid = place_order(api, _sku("DET", 1000), 1, address2="")["order_id"]
    detail = api.get(f"/api/orders/{oid}")[1]
    assert detail["shipping_address"]["address2"] is None and detail["coupon"] is None
    clock.set(at(2027, 4, 15, 11))
    api.post(f"/api/orders/{oid}/payment")
    flags = api.get(f"/api/orders/{oid}")[1]
    assert (flags["can_pay"], flags["can_cancel"]) == (False, True)
    assert [h["to_status"] for h in flags["status_history"]] == ["created", "paid"]
    set_status(oid, "shipped")
    flags = api.get(f"/api/orders/{oid}")[1]
    assert (flags["can_pay"], flags["can_cancel"]) == (False, False)
    for target in (oid, 999999, "abc"):
        status, body = api_for(other_buyer).get(f"/api/orders/{target}")
        assert status == 404 and error_of(body) == "NOT_FOUND"
    assert api_for(admin).get("/api/orders")[0] == 403 and api_for(admin).get(f"/api/orders/{oid}")[0] == 403
    assert anonymous_api().get("/api/orders")[0] == 401 and anonymous_api().get(f"/api/orders/{oid}")[0] == 401


# trace: FR-034, IF-019, CMP-008, SEQ-010, DF-009
@pytest.mark.django_db
def test_buyer_cancel_restores_stock_once_and_respects_state(clock, buyer, other_buyer, admin):
    # 検証する受入条件・関連設計: AC-UC-009-001, AC-UC-009-002, AC-UC-009-005, AC-UC-009-006, AC-UC-009-008
    # 検証する受入条件・関連設計: AC-UC-009-009, AC-UC-009-010
    from orders.models import OrderStatusHistory, PaymentRecord

    api = api_for(buyer)
    a, b = _sku("CA", 1000, 10), _sku("CB", 1000, 10)
    _add(api, a, 2)
    _add(api, b, 3)
    oid = api.post("/api/orders", SHIPPING)[1]["order_id"]
    assert api_for(other_buyer).post(f"/api/orders/{oid}/cancel")[0] == 404
    assert api_for(admin).post(f"/api/orders/{oid}/cancel")[0] == 403
    assert anonymous_api().post(f"/api/orders/{oid}/cancel")[0] == 401
    clock.set(at(2027, 4, 15, 12))
    status, body = api.post(f"/api/orders/{oid}/cancel")
    assert status == 200 and body["status"] == "cancelled" and body["cancelled_at"] == "2027-04-15T12:00:00+09:00"
    assert (body["can_pay"], body["can_cancel"]) == (False, False) and (stock_of(a), stock_of(b)) == (10, 10)
    status, body = api.post(f"/api/orders/{oid}/cancel")
    assert status == 409 and body["error"]["context"] == {"current_status": "cancelled"}
    assert (stock_of(a), stock_of(b)) == (10, 10)
    paid = place_order(api, a, 1)["order_id"]
    api.post(f"/api/orders/{paid}/payment")
    before = list(PaymentRecord.objects.filter(order_id=paid).values())
    assert api.post(f"/api/orders/{paid}/cancel")[0] == 200 and stock_of(a) == 10
    assert list(PaymentRecord.objects.filter(order_id=paid).values()) == before
    for state in ("shipped", "delivered"):
        target = place_order(api, a, 1)["order_id"]
        set_status(target, state)
        status, body = api.post(f"/api/orders/{target}/cancel")
        assert status == 409 and body["error"]["context"] == {"current_status": state} and stock_of(a) == 9
        set_status(target, "cancelled")
        a.__class__.objects.filter(pk=a.pk).update(stock_quantity=10)
    history = OrderStatusHistory.objects.filter(order_id=oid).order_by("id")
    assert [(h.from_status, h.to_status, h.actor_role) for h in history] == [(None, "created", "buyer"),
                                                                             ("created", "cancelled", "buyer")]


# trace: FR-034, IF-019, EC-004
@pytest.mark.django_db(transaction=True)
def test_concurrent_cancel_restores_stock_once(clock, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-009-007
    user = make_user("cancelrace@example.com")
    api = api_for(user)
    sku = _sku("CR", 100, stock=5)
    oid = place_order(api, sku, 2)["order_id"]
    results = sdlc_test_support.parallel_start(
        [close_connections(lambda: api.post(f"/api/orders/{oid}/cancel")[0]) for _ in range(4)])
    assert sorted(item["value"] for item in results) == [200, 409, 409, 409] and stock_of(sku) == 5
