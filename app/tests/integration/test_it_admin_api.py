# trace: FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, NFR-SC-03, AC-UC-002-003, AC-UC-010-001
# trace: AC-UC-010-002, AC-UC-010-003, AC-UC-010-004, AC-UC-010-005, AC-UC-010-006, AC-UC-010-007, AC-UC-010-008
# trace: AC-UC-010-009, AC-UC-010-010, AC-UC-010-011, AC-UC-011-001, AC-UC-011-002, AC-UC-011-003, AC-UC-011-004
# trace: AC-UC-011-005, AC-UC-011-006, AC-UC-011-007, AC-UC-011-008, AC-UC-011-009, AC-UC-011-010, AC-UC-011-012
# trace: AC-UC-011-013, AC-UC-011-014, AC-UC-011-015, AC-UC-011-016, AC-UC-011-017, AC-UC-011-018, AC-UC-011-019
# trace: AC-UC-011-020, AC-UC-012-001, AC-UC-012-002, AC-UC-012-004, AC-UC-012-005, AC-UC-012-006, AC-UC-012-007
# trace: AC-UC-012-008, AC-UC-012-009, AC-UC-012-010, CMP-004, CMP-005, CMP-008, IF-020, IF-021, IF-022, IF-023
# trace: IF-024, IF-025, SEQ-010, SEQ-011, SEQ-012, DF-009, EC-004, EC-014, EC-021
"""管理者の在庫単位一覧・注文一覧/詳細・出荷登録・配達完了登録・キャンセルの Web API と DB の結合試験。"""

from __future__ import annotations

import pytest
from _helpers import (
    anonymous_api,
    api_for,
    at,
    error_of,
    fields_of,
    make_product,
    make_sku,
    make_supplier,
    make_user,
    place_order,
    set_status,
    stock_of,
)


# trace: FR-040, IF-020, CMP-005, SEQ-011
@pytest.mark.django_db
def test_admin_sku_list_filters_and_order(clock, admin, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-010-001, AC-UC-010-002, AC-UC-010-003, AC-UC-010-004, AC-UC-010-005
    # 検証する受入条件・関連設計: AC-UC-010-006
    api = api_for(admin)
    status, body = api.get("/api/admin/skus")
    assert status == 200 and body["page_size"] == 50 and body["total_count"] == 7
    assert [row["sku"] for row in body["results"]] == sorted(row["sku"] for row in body["results"])
    pot = next(row for row in body["results"] if row["sku"] == "POT-WH")
    assert pot["is_published"] is False and pot["supplier_name"] == "仕入エー" and pot["is_low_stock"] is True
    assert set(pot) == {"sku_id", "sku", "product_id", "product_code", "product_name", "spec_name", "is_published",
                        "supplier_name", "price", "stock_quantity", "is_low_stock"}
    def codes(query):
        return [row["sku"] for row in api.get("/api/admin/skus" + query)[1]["results"]]
    assert codes("?sku=mug") == ["MUG-BL", "MUG-WH"] and codes("?sku=BL") == []
    assert codes("?product_name=NOTE%20a") == ["NOTE-DT", "NOTE-GR"]
    assert codes(f"?supplier_id={catalog_data['sup_b'].id}") == ["BRD-L", "JAR-500", "NOTE-DT", "NOTE-GR"]
    catalog_data["mug_blue"].__class__.objects.filter(pk=catalog_data["mug_blue"].pk).update(stock_quantity=6)
    catalog_data["board_l"].__class__.objects.filter(pk=catalog_data["board_l"].pk).update(stock_quantity=5)
    assert codes("?low_stock_only=true") == ["BRD-L", "JAR-500", "MUG-WH", "NOTE-DT", "POT-WH"]
    assert len(codes("?low_stock_only=false")) == 7 and len(codes("?low_stock_only=")) == 7
    assert codes(f"?low_stock_only=true&supplier_id={catalog_data['sup_a'].id}&sku=m") == ["MUG-WH"]


# trace: FR-040, NFR-SC-03, IF-020, EC-014
@pytest.mark.django_db
def test_admin_sku_list_paging_validation_access_and_stock_reflection(clock, admin, buyer):
    # 検証する受入条件・関連設計: AC-UC-010-007, AC-UC-010-008, AC-UC-010-009, AC-UC-010-010, AC-UC-010-011
    supplier = make_supplier("SP")
    product = make_product("P-MANY", "多数")
    skus = [make_sku(product, supplier, f"K-{n:03d}", stock=10) for n in range(55)]
    api = api_for(admin)
    page1 = api.get("/api/admin/skus")[1]
    assert (page1["total_count"], page1["total_pages"], len(page1["results"])) == (55, 2, 50)
    assert len(api.get("/api/admin/skus?page=2")[1]["results"]) == 5
    assert api.get("/api/admin/skus?page=3")[1]["results"] == []
    for query, fields in (("?sku=" + "s" * 33, {"sku"}), ("?product_name=" + "p" * 101, {"product_name"}),
                          ("?supplier_id=999999", {"supplier_id"}), ("?supplier_id=x", {"supplier_id"}),
                          ("?low_stock_only=yes", {"low_stock_only"}), ("?page=0", {"page"}),
                          ("?sku=" + "s" * 33 + "&low_stock_only=1&page=x", {"sku", "low_stock_only", "page"})):
        status, body = api.get("/api/admin/skus" + query)
        assert status == 400 and set(fields_of(body)) == fields, query
    assert api.get("/api/admin/skus?sku=" + "s" * 32)[0] == 200
    assert api_for(buyer).get("/api/admin/skus")[0] == 403 and anonymous_api().get("/api/admin/skus")[0] == 401
    buyer_api = api_for(buyer)
    order = place_order(buyer_api, skus[0], 4)
    def row():
        return next(r for r in api.get("/api/admin/skus?sku=K-000")[1]["results"])
    assert row()["stock_quantity"] == 6
    buyer_api.post(f"/api/orders/{order['order_id']}/cancel")
    assert row()["stock_quantity"] == 10


# trace: FR-041, IF-021, CMP-008, SEQ-012, EC-014
@pytest.mark.django_db
def test_admin_order_search_conditions_paging_and_validation(clock, admin, buyer):
    # 検証する受入条件・関連設計: AC-UC-011-001, AC-UC-011-002, AC-UC-011-003, AC-UC-011-004, AC-UC-011-005
    # 検証する受入条件・関連設計: AC-UC-011-006, AC-UC-011-007, AC-UC-011-008
    other = make_user("other.person@example.com", name="他 購入者")
    supplier = make_supplier("SO")
    sku = make_sku(make_product("P-SO", "検索用"), supplier, "SO-1", stock=500)
    buyer_api, other_api = api_for(buyer), api_for(other)
    created = []
    for index in range(21):
        clock.set(at(2027, 4, 1 + index % 3, 23, 59, 59) if index % 2 else at(2027, 4, 1 + index % 3, 0, 0, 0))
        created.append(place_order(buyer_api if index % 4 else other_api, sku, 1))
    api = api_for(admin)
    page1 = api.get("/api/admin/orders")[1]
    assert (page1["total_count"], page1["total_pages"], len(page1["results"])) == (21, 2, 20)
    keys = [(r["ordered_at"], r["order_number"]) for r in page1["results"]]
    assert keys == sorted(keys, reverse=True)
    assert set(page1["results"][0]) == {"order_id", "order_number", "ordered_at", "buyer_email", "buyer_name",
                                        "status", "total", "total_quantity"}
    assert api.get("/api/admin/orders?page=3")[1]["results"] == []
    target = created[5]["order_number"]
    assert [r["order_number"] for r in api.get(f"/api/admin/orders?order_number=%20{target}%20")[1]["results"]] == [
        target]
    set_status(created[0]["order_id"], "paid")
    set_status(created[1]["order_id"], "shipped")
    statuses = {r["status"] for r in api.get("/api/admin/orders?status=paid&status=shipped&status=paid&status=")
                [1]["results"]}
    assert statuses == {"paid", "shipped"}
    day2 = api.get("/api/admin/orders?ordered_from=2027-04-02&ordered_to=2027-04-02")[1]
    assert day2["total_count"] == 7 and all(r["ordered_at"].startswith("2027-04-02") for r in day2["results"])
    emails = {r["buyer_email"] for r in api.get("/api/admin/orders?buyer_email=PERSON@EXAMPLE")[1]["results"]}
    assert emails == {"other.person@example.com"}
    both = api.get("/api/admin/orders?buyer_email=person&ordered_from=2027-04-01&ordered_to=2027-04-01")[1]
    assert all(r["buyer_email"] == "other.person@example.com" and r["ordered_at"].startswith("2027-04-01")
               for r in both["results"]) and both["total_count"] >= 1
    for query, fields in (("?order_number=PO-123", {"order_number"}), ("?status=lost", {"status"}),
                          ("?ordered_from=2027-02-30", {"ordered_from"}), ("?ordered_to=2027/04/01", {"ordered_to"}),
                          ("?ordered_from=2027-04-03&ordered_to=2027-04-02", {"ordered_from"}),
                          ("?buyer_email=" + "e" * 255, {"buyer_email"}), ("?page=-1", {"page"})):
        status, body = api.get("/api/admin/orders" + query)
        assert status == 400 and set(fields_of(body)) == fields, query


# trace: FR-042, IF-022, CMP-008
@pytest.mark.django_db
def test_admin_order_detail_includes_buyer_payments_and_actor(clock, admin, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-011-009, AC-UC-011-017, AC-UC-002-003
    buyer_api = api_for(buyer)
    oid = place_order(buyer_api, catalog_data["mug_blue"], 1)["order_id"]
    buyer_api.post(f"/api/orders/{oid}/payment", {"mock_instruction": "decline"})
    buyer_api.post(f"/api/orders/{oid}/payment")
    api = api_for(admin)
    status, detail = api.get(f"/api/admin/orders/{oid}")
    assert status == 200 and detail["buyer"] == {"user_id": buyer.id, "email": "buyer1@example.com",
                                                 "name": "購入 一郎"}
    assert [p["result"] for p in detail["payments"]] == ["declined", "approved"]
    assert set(detail["payments"][0]) == {"result", "amount", "transaction_ref", "processed_at"}
    assert all(h["actor_user_id"] == buyer.id for h in detail["status_history"])
    assert (detail["can_ship"], detail["can_deliver"], detail["can_pay"], detail["can_cancel"]) == (True, False, False,
                                                                                                   True)
    for target in (999999, "abc"):
        assert api.get(f"/api/admin/orders/{target}")[0] == 404


# trace: FR-043, FR-044, IF-023, IF-024, CMP-008, SEQ-012
@pytest.mark.django_db
def test_shipment_and_delivery_state_rules(clock, admin, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-011-010, AC-UC-011-012, AC-UC-011-013, AC-UC-011-014, AC-UC-011-015
    # 検証する受入条件・関連設計: AC-UC-011-016, AC-UC-011-017
    from orders.models import OrderStatusHistory

    buyer_api, api = api_for(buyer), api_for(admin)
    oid = place_order(buyer_api, catalog_data["note_grid"], 1)["order_id"]
    status, body = api.post(f"/api/admin/orders/{oid}/shipment", {"tracking_number": "ABC"})
    assert status == 409 and body["error"]["context"] == {"current_status": "created"}
    status, body = api.post(f"/api/admin/orders/{oid}/delivery")
    assert status == 409 and body["error"]["context"] == {"current_status": "created"}
    buyer_api.post(f"/api/orders/{oid}/payment")
    for value in ("A" * 31, "AB_12", "伝票1"):
        status, body = api.post(f"/api/admin/orders/{oid}/shipment", {"tracking_number": value})
        assert status == 400 and fields_of(body) == ["tracking_number"], value
    clock.set(at(2027, 4, 16, 9))
    status, body = api.post(f"/api/admin/orders/{oid}/shipment", {"tracking_number": " aB-" + "9" * 26 + " "})
    assert status == 200 and body["status"] == "shipped" and body["tracking_number"] == "aB-" + "9" * 26
    assert body["shipped_at"] == "2027-04-16T09:00:00+09:00" and (body["can_ship"], body["can_deliver"]) == (False,
                                                                                                            True)
    status, body = api.post(f"/api/admin/orders/{oid}/shipment", {"tracking_number": "OTHER"})
    assert status == 409 and body["error"]["context"] == {"current_status": "shipped"}
    assert api.get(f"/api/admin/orders/{oid}")[1]["tracking_number"] == "aB-" + "9" * 26
    status, body = api.post(f"/api/admin/orders/{oid}/delivery")
    assert status == 200 and body["status"] == "delivered" and body["delivered_at"] == "2027-04-16T09:00:00+09:00"
    assert api.post(f"/api/admin/orders/{oid}/delivery")[1]["error"]["context"] == {"current_status": "delivered"}
    second = place_order(buyer_api, catalog_data["note_grid"], 1)["order_id"]
    buyer_api.post(f"/api/orders/{second}/payment")
    status, body = api.post(f"/api/admin/orders/{second}/shipment")
    assert status == 200 and body["tracking_number"] is None
    history = OrderStatusHistory.objects.filter(order_id=oid).order_by("id")
    assert [(h.to_status, h.actor_role, h.actor_id) for h in history][2:] == [("shipped", "admin", admin.id),
                                                                             ("delivered", "admin", admin.id)]
    for path in ("shipment", "delivery", "cancel"):
        assert api.post(f"/api/admin/orders/999999/{path}")[0] == 404


# trace: FR-045, IF-025, CMP-008, SEQ-010, DF-009
@pytest.mark.django_db
def test_admin_cancel_restores_stock_and_buyer_sees_result(clock, admin, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-012-001, AC-UC-012-002, AC-UC-012-004, AC-UC-012-005, AC-UC-012-006
    from orders.models import PaymentRecord

    buyer_api, api = api_for(buyer), api_for(admin)
    blue, hidden = catalog_data["mug_blue"], catalog_data["pot"]
    oid = place_order(buyer_api, blue, 3)["order_id"]
    assert stock_of(blue) == 17
    status, body = api.post(f"/api/admin/orders/{oid}/cancel")
    assert status == 200 and body["status"] == "cancelled" and stock_of(blue) == 20
    seen = buyer_api.get(f"/api/orders/{oid}")[1]
    assert seen["status"] == "cancelled" and seen["status_history"][-1]["actor_role"] == "admin"
    paid = place_order(buyer_api, blue, 1)["order_id"]
    buyer_api.post(f"/api/orders/{paid}/payment")
    before = list(PaymentRecord.objects.filter(order_id=paid).values())
    assert api.post(f"/api/admin/orders/{paid}/cancel")[0] == 200
    assert list(PaymentRecord.objects.filter(order_id=paid).values()) == before and stock_of(blue) == 20
    hidden.product.__class__.objects.filter(pk=hidden.product_id).update(is_published=True)
    hid_order = place_order(buyer_api, hidden, 2)["order_id"]
    hidden.product.__class__.objects.filter(pk=hidden.product_id).update(is_published=False)
    assert api.post(f"/api/admin/orders/{hid_order}/cancel")[0] == 200 and stock_of(hidden) == 5
    for state in ("shipped", "delivered", "cancelled"):
        target = place_order(buyer_api, blue, 1)["order_id"]
        set_status(target, state)
        status, body = api.post(f"/api/admin/orders/{target}/cancel")
        assert status == 409 and body["error"]["context"] == {"current_status": state}


# trace: FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, NFR-SC-03, IF-020, IF-021, IF-022, IF-023, IF-024, IF-025
@pytest.mark.django_db
def test_admin_apis_reject_buyers_and_anonymous_without_changes(clock, admin, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-011-018, AC-UC-011-019, AC-UC-012-007, AC-UC-012-008, CMP-004
    from orders.models import Order

    buyer_api = api_for(buyer)
    oid = place_order(buyer_api, catalog_data["mug_blue"], 1)["order_id"]
    buyer_api.post(f"/api/orders/{oid}/payment")
    calls = [("GET", "/api/admin/skus"), ("GET", "/api/admin/orders"), ("GET", f"/api/admin/orders/{oid}"),
             ("POST", f"/api/admin/orders/{oid}/shipment"), ("POST", f"/api/admin/orders/{oid}/delivery"),
             ("POST", f"/api/admin/orders/{oid}/cancel")]
    for method, path in calls:
        status, body = buyer_api.json(method, path)
        assert status == 403 and error_of(body) == "PERMISSION_DENIED", path
        status, body = anonymous_api().json(method, path)
        assert status == 401 and error_of(body) == "AUTHENTICATION_REQUIRED", path
    assert Order.objects.get(pk=oid).status == "paid" and stock_of(catalog_data["mug_blue"]) == 19


# trace: FR-043, FR-045, FR-034, IF-023, IF-025, EC-021, EC-004
@pytest.mark.django_db(transaction=True)
def test_concurrent_admin_operations_are_serialized(clock, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-011-020, AC-UC-012-009, AC-UC-012-010
    from orders.models import Order

    staff = make_user("race.admin@example.com", role="admin")
    user = make_user("race.buyer@example.com")
    sku = make_sku(make_product("P-RC", "競合"), make_supplier("RC"), "RC-1", stock=30)
    api, buyer_api = api_for(staff), api_for(user)

    def paid_order():
        oid = place_order(buyer_api, sku, 1)["order_id"]
        buyer_api.post(f"/api/orders/{oid}/payment")
        return oid

    oid = paid_order()
    results = sdlc_test_support.parallel_start(
        [close_connections(lambda: api.post(f"/api/admin/orders/{oid}/shipment")[0]) for _ in range(3)])
    assert sorted(r["value"] for r in results) == [200, 409, 409]
    oid = place_order(buyer_api, sku, 2)["order_id"]
    before = stock_of(sku)
    results = sdlc_test_support.parallel_start([
        close_connections(lambda: api.post(f"/api/admin/orders/{oid}/cancel")[0]),
        close_connections(lambda: buyer_api.post(f"/api/orders/{oid}/cancel")[0])])
    assert sorted(r["value"] for r in results) == [200, 409] and stock_of(sku) == before + 2
    oid = paid_order()
    results = sdlc_test_support.parallel_start([
        close_connections(lambda: api.post(f"/api/admin/orders/{oid}/cancel")[0]),
        close_connections(lambda: api.post(f"/api/admin/orders/{oid}/shipment")[0])])
    assert sorted(r["value"] for r in results) == [200, 409]
    assert Order.objects.get(pk=oid).status in ("cancelled", "shipped")
