# trace: FR-001, FR-002, FR-011, FR-012, FR-020, FR-021, FR-024, FR-030, FR-031, FR-033, FR-034, FR-040, FR-041
# trace: FR-043, FR-044, FR-045, NFR-LG-07, NFR-LG-09, NFR-OM-01, NFR-OM-11, NFR-SC-03, NFR-SC-04, NFR-SC-05
# trace: NFR-SC-06, NFR-SC-10, NFR-SC-19, NFR-SC-21, NFR-SC-22, NFR-SC-23, NFR-SC-24, AC-UC-001-016, AC-UC-002-007
# trace: AC-UC-002-008, AC-UC-002-021, AC-UC-006-023, DES-010, CMP-001, CMP-004, CMP-012, CMP-013, CMP-014, IF-001
# trace: IF-028, SEQ-014, DF-003, DF-012, DF-013, DF-014, EC-016, EC-018
"""セキュリティ機能の結合試験：アクセス制御・インジェクション・XSS・ログ秘匿・内部情報の非露出・監査記録。"""

from __future__ import annotations

import pytest
from _helpers import (
    DEFAULT_PASSWORD,
    SHIPPING,
    anonymous_api,
    api_for,
    error_of,
    make_product,
    make_sku,
    make_user,
    new_client,
    place_order,
    screen_client_for,
    screen_post,
    text_of,
)

PUBLIC = {("POST", "/api/auth/register"), ("POST", "/api/auth/login"), ("GET", "/api/categories"),
          ("GET", "/api/products"), ("GET", "/api/products/{pid}")}
BUYER_ONLY = [("GET", "/api/cart"), ("POST", "/api/cart/items"), ("PATCH", "/api/cart/items/{cid}"),
              ("DELETE", "/api/cart/items/{cid}"), ("POST", "/api/cart/coupon"), ("DELETE", "/api/cart/coupon"),
              ("GET", "/api/orders"), ("POST", "/api/orders"), ("GET", "/api/orders/{oid}"),
              ("POST", "/api/orders/{oid}/payment"), ("POST", "/api/orders/{oid}/cancel")]
ADMIN_ONLY = [("GET", "/api/admin/skus"), ("GET", "/api/admin/orders"), ("GET", "/api/admin/orders/{oid}"),
              ("POST", "/api/admin/orders/{oid}/shipment"), ("POST", "/api/admin/orders/{oid}/delivery"),
              ("POST", "/api/admin/orders/{oid}/cancel")]
LOGIN_ANY = [("POST", "/api/auth/logout"), ("GET", "/api/auth/me")]
ATTACKS = ["' OR '1'='1", "1; DROP TABLE accounts_user;--", "\" OR 1=1 --", "$(cat /etc/passwd)", "`id`",
           "| ls -la", "& whoami", "1' UNION SELECT password FROM accounts_user--"]


# trace: NFR-SC-03, DES-010
def _snapshot():
    from accounts.models import AuditLog, User
    from cart.models import Cart, CartItem
    from catalog.models import Sku
    from orders.models import Order, OrderStatusHistory, PaymentRecord

    return (User.objects.count(), list(Sku.objects.order_by("id").values_list("stock_quantity", flat=True)),
            list(Order.objects.order_by("id").values_list("status", flat=True)), PaymentRecord.objects.count(),
            OrderStatusHistory.objects.count(), CartItem.objects.count(), Cart.objects.count(),
            AuditLog.objects.exclude(event_type__in=["login_success", "login_failure"]).count())


# trace: NFR-SC-03, NFR-SC-21, NFR-SC-24, FR-020, FR-030, FR-033, FR-040, FR-041, IF-001, CMP-004, EC-016
@pytest.mark.django_db
def test_api_authorization_matrix_rejects_and_changes_nothing(clock, buyer, other_buyer, admin, catalog_data):
    owner = api_for(buyer)
    order = place_order(owner, catalog_data["mug_blue"], 1)
    status, cart = owner.post("/api/cart/items", {"sku_id": catalog_data["note_grid"].id, "quantity": 1})
    ids = {"oid": order["order_id"], "cid": cart["items"][0]["cart_item_id"], "pid": catalog_data["mug"].id}
    body = {"quantity": 1, "sku_id": catalog_data["mug_blue"].id, "coupon_code": "X", **SHIPPING}
    before = _snapshot()
    anon, intruder, staff = anonymous_api(), api_for(other_buyer), api_for(admin)
    for method, template in BUYER_ONLY + ADMIN_ONLY + LOGIN_ANY:
        path = template.format(**ids)
        status, payload = anon.json(method, path, body if method in ("POST", "PATCH") else None)
        assert status == 401 and error_of(payload) == "AUTHENTICATION_REQUIRED", path
    for method, template in BUYER_ONLY:
        status, payload = staff.json(method, template.format(**ids), body if method in ("POST", "PATCH") else None)
        assert status == 403 and error_of(payload) == "PERMISSION_DENIED", template
    for method, template in ADMIN_ONLY:
        status, payload = intruder.json(method, template.format(**ids), body if method == "POST" else None)
        assert status == 403 and error_of(payload) == "PERMISSION_DENIED", template
    for method, template in [op for op in BUYER_ONLY if "{" in op[1]]:
        status, payload = intruder.json(method, template.format(**ids), {"quantity": 1} if method == "PATCH" else None)
        assert status == 404 and error_of(payload) == "NOT_FOUND", template
        assert "受取 花子" not in str(payload) and "buyer1@example.com" not in str(payload)
    for method, template in PUBLIC:
        if method == "GET":
            status, payload = anon.json(method, template.format(**ids))
            assert status == 200 and "buyer1@example.com" not in str(payload)
    assert _snapshot() == before


# trace: NFR-SC-03, NFR-SC-21, NFR-LG-07, FR-020, FR-030, FR-040, IF-028, CMP-004, SEQ-014
@pytest.mark.django_db
def test_screen_authorization_matrix_by_direct_requests(clock, buyer, other_buyer, admin, catalog_data):
    order = place_order(api_for(buyer), catalog_data["mug_blue"], 1)
    oid = order["order_id"]
    status, cart = api_for(buyer).post("/api/cart/items", {"sku_id": catalog_data["note_grid"].id, "quantity": 1})
    cid = cart["items"][0]["cart_item_id"]
    before = _snapshot()
    buyer_screens = ["/cart/", "/checkout/", "/orders/", f"/orders/{oid}/", f"/orders/{oid}/complete/",
                     f"/orders/{oid}/payment/"]
    admin_screens = ["/admin/skus/", "/admin/orders/", f"/admin/orders/{oid}/"]
    buyer_posts = [f"/cart/items/{cid}/quantity", f"/cart/items/{cid}/delete", "/cart/coupon", "/cart/coupon/delete",
                   "/checkout/", f"/orders/{oid}/payment/", f"/orders/{oid}/cancel"]
    admin_posts = [f"/admin/orders/{oid}/shipment", f"/admin/orders/{oid}/delivery", f"/admin/orders/{oid}/cancel"]
    anon = new_client(enforce_csrf=False)
    for path in buyer_screens + admin_screens:
        response = anon.get(path)
        assert response.status_code == 302 and response["Location"].startswith("/login/?next="), path
    for path in buyer_posts + admin_posts:
        response = anon.post(path, {"quantity": "1"})
        assert response.status_code in (302, 403), path
    staff = screen_client_for(admin)
    for path in buyer_screens:
        assert staff.get(path).status_code == 403, path
    for path in buyer_posts:
        assert screen_post(staff, "/admin/orders/", path, {"quantity": "1"}).status_code == 403, path
    intruder = screen_client_for(other_buyer)
    for path in admin_screens:
        assert intruder.get(path).status_code == 403, path
    for path in admin_posts:
        assert screen_post(intruder, "/cart/", path, {}).status_code == 403, path
    for path in buyer_screens[3:]:
        assert intruder.get(path).status_code == 404, path
    for path in (f"/cart/items/{cid}/quantity", f"/cart/items/{cid}/delete", f"/orders/{oid}/payment/",
                 f"/orders/{oid}/cancel"):
        assert screen_post(intruder, "/cart/", path, {"quantity": "1"}).status_code == 404, path
    after = _snapshot()
    assert after[:6] == before[:6]


# trace: NFR-SC-04, NFR-LG-09, NFR-SC-21, FR-001, FR-002, FR-011, FR-021, FR-024, FR-030, FR-031, IF-001, CMP-014
@pytest.mark.django_db
def test_injection_strings_in_every_api_input_are_rejected_or_harmless(clock, buyer, admin, catalog_data):
    # 関連要件: FR-040, FR-041, FR-043
    from django.db import connection

    owner, staff = api_for(buyer), api_for(admin)
    order = place_order(owner, catalog_data["mug_blue"], 1)
    owner.post(f"/api/orders/{order['order_id']}/payment")
    before = _snapshot()
    anon = anonymous_api()
    from urllib.parse import quote, urlencode

    for attack in ATTACKS:
        item = quote(attack, safe="")
        calls = [
            (anon, "POST", "/api/auth/register", {"email": attack, "password": attack, "password_confirmation": attack,
                                                   "name": attack}),
            (anon, "POST", "/api/auth/login", {"email": attack, "password": attack}),
            (anon, "GET", "/api/products?" + urlencode({"keyword": attack, "category_id": attack, "sort": attack}),
             None),
            (anon, "GET", "/api/products/" + item, None),
            (owner, "POST", "/api/cart/items", {"sku_id": attack, "quantity": attack}),
            (owner, "PATCH", "/api/cart/items/" + item, {"quantity": attack}),
            (owner, "POST", "/api/cart/coupon", {"coupon_code": attack}),
            (owner, "POST", "/api/orders", dict.fromkeys(SHIPPING, attack)),
            (owner, "POST", f"/api/orders/{order['order_id']}/payment", {"mock_instruction": attack}),
            (owner, "GET", "/api/orders?" + urlencode({"page": attack}), None),
            (owner, "GET", "/api/orders/" + item, None),
            (staff, "GET", "/api/admin/skus?" + urlencode({"sku": attack, "product_name": attack,
                                                           "supplier_id": attack}), None),
            (staff, "GET", "/api/admin/orders?" + urlencode({"order_number": attack, "buyer_email": attack,
                                                             "status": attack}), None),
            (staff, "POST", f"/api/admin/orders/{order['order_id']}/shipment", {"tracking_number": attack}),
        ]
        for api, method, path, data in calls:
            status, body = api.json(method, path, data)
            assert status in (200, 400, 401, 404), (attack, path, status, body)
            if status >= 400:
                assert "SQL" not in str(body) and "syntax" not in str(body).lower()
    assert _snapshot()[:6] == before[:6]
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM accounts_user")
        assert cursor.fetchone()[0] == before[0]


# trace: NFR-SC-05, NFR-SC-21, NFR-LG-07, FR-001, FR-030, FR-012, IF-028, CMP-001
@pytest.mark.django_db
def test_script_values_are_rendered_as_text_on_all_screens(clock, admin, catalog_data):
    payload = "<script>alert('xss')</script><img src=x onerror=alert(1)>"
    evil = make_user("evil@example.com", name=payload[:50])
    product = make_product("P-XSS", "<script>alert(1)</script>", description=payload)
    sku = make_sku(product, catalog_data["sup_a"], "XSS-1", spec="<b>x</b>")
    api = api_for(evil)
    order = place_order(api, sku, 1, recipient_name="<script>x</script>", address1=payload[:100],
                        address2="<svg onload=alert(1)>")
    api.post("/api/cart/items", {"sku_id": sku.id, "quantity": 1})
    client = screen_client_for(evil)
    staff = screen_client_for(admin)
    pages = [client.get("/"), client.get(f"/products/{product.id}/"), client.get("/cart/"), client.get("/checkout/"),
             client.get("/orders/"), client.get(f"/orders/{order['order_id']}/"),
             client.get(f"/orders/{order['order_id']}/complete/"), client.get(f"/orders/{order['order_id']}/payment/"),
             staff.get("/admin/skus/"), staff.get("/admin/orders/"), staff.get(f"/admin/orders/{order['order_id']}/")]
    for response in pages:
        html = text_of(response)
        assert response.status_code == 200
        assert "<script>alert" not in html and "<img src=x" not in html and "<svg onload" not in html
        assert "onerror=alert(1)>" not in html.replace("&gt;", "")
        assert "&lt;script&gt;" in html or "&lt;b&gt;" in html or "&lt;svg" in html
        assert response["Content-Security-Policy"].startswith("default-src 'self'")


# trace: NFR-SC-06, NFR-OM-01, NFR-OM-11, NFR-SC-21, FR-001, FR-002, FR-030, FR-031, FR-011, CMP-013, DF-012, DF-013
@pytest.mark.django_db
def test_logs_contain_required_items_but_no_personal_or_secret_values(clock, catalog_data, app_logs):
    # 検証する受入条件・関連設計: AC-UC-001-016, AC-UC-002-008, AC-UC-006-023, DF-014
    anon = anonymous_api()
    secret = "Secr3tPassword"
    anon.post("/api/auth/register", {"email": "logcheck@example.com", "password": secret,
                                     "password_confirmation": secret, "name": "記録 秘匿子"})
    anon.post("/api/auth/login", {"email": "logcheck@example.com", "password": "Wrong1Password"})
    body = anon.login("logcheck@example.com", secret)
    token = body["token"]
    anon.get("/api/products?keyword=秘密の検索語&sort=name")
    order = place_order(anon, catalog_data["mug_blue"], 1, recipient_name="配送 受取人", address1="秘匿市秘匿町9-9",
                        phone_number="09099998888")
    anon.post(f"/api/orders/{order['order_id']}/payment")
    client = new_client(enforce_csrf=False)
    client.get("/?keyword=画面検索語")
    anon.post("/api/auth/logout")
    text = app_logs.text()
    for value in (secret, "Wrong1Password", token, "logcheck@example.com", "記録 秘匿子", "配送 受取人", "秘匿市",
                  "09099998888", "090-9999-8888", "秘密の検索語", "画面検索語", "keyword=", "sessionid"):
        assert value not in text, value
    records = app_logs.records()
    assert records and all({"timestamp", "level", "log_type", "request_id", "user_id"} <= set(r) for r in records)
    assert all(r["timestamp"].endswith("+09:00") for r in records)
    access = [r for r in records if r["log_type"] == "access"]
    assert access and all({"method", "path", "status", "duration_ms"} <= set(r) for r in access)
    assert any(r["path"] == "/api/products" for r in access) and all("?" not in r["path"] for r in access)
    integration = [r for r in records if r["log_type"] == "integration"]
    assert {r["result"] for r in integration} >= {"requested", "approved"}
    assert all(r["order_number"] == order["order_number"] and r["currency"] == "JPY" for r in integration)


# trace: NFR-SC-10, NFR-SC-21, NFR-LG-07, FR-030, IF-001, IF-028, EC-018, CMP-013
@pytest.mark.django_db
def test_error_responses_expose_no_internal_information(clock, buyer, catalog_data):
    from core import testhooks

    api = api_for(buyer)
    api.post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 1})
    testhooks.set_fail_point("order_place_after_stock")
    responses = [api.call("POST", "/api/orders", SHIPPING), api.call("GET", "/api/undefined/path"),
                 api.call("PUT", "/api/cart"), api.call("POST", "/api/cart/items", raw="{broken"),
                 api.call("GET", "/api/products?page=0"), api.call("GET", "/api/orders/abc")]
    expected = [(500, "INTERNAL_ERROR"), (404, "NOT_FOUND"), (405, "METHOD_NOT_ALLOWED"), (400, "VALIDATION_ERROR"),
                (400, "VALIDATION_ERROR"), (404, "NOT_FOUND")]
    import json

    for response, (status, code) in zip(responses, expected, strict=True):
        payload = json.loads(response.content.decode("utf-8"))
        assert response.status_code == status and payload["error"]["code"] == code
        assert set(payload["error"]) == {"code", "message", "details", "context"}
        assert response["Content-Type"].startswith("application/json")
        assert response["Cache-Control"] == "no-store" and response["X-Content-Type-Options"] == "nosniff"
        assert len(response["X-Request-ID"]) == 36
        text = response.content.decode("utf-8")
        for leak in ("Traceback", "File \"", ".py", "django", "psycopg", "SELECT", "InjectedFault", "Python/"):
            assert leak not in text, (status, leak)
    client = screen_client_for(buyer)
    screen = client.post("/checkout/", {})
    for response in (client.get("/orders/999999/"), client.get("/nonexistent-page/"), screen):
        html = text_of(response)
        assert response.status_code in (403, 404, 500)
        for leak in ("Traceback", "File \"", "psycopg", "SELECT ", "InjectedFault"):
            assert leak not in html


# trace: NFR-SC-22, NFR-SC-23, NFR-OM-11, FR-030, FR-031, FR-034, FR-043, FR-044, FR-045, CMP-012, CMP-014, DF-003
@pytest.mark.django_db
def test_audit_log_and_status_history_records_are_append_only(clock, buyer, admin, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-002-007
    from django.db import DatabaseError, transaction

    from accounts.models import AuditLog
    from orders.models import OrderStatusHistory

    owner, staff = api_for(buyer), api_for(admin)
    first = place_order(owner, catalog_data["mug_blue"], 1)["order_id"]
    owner.post(f"/api/orders/{first}/payment")
    staff.post(f"/api/admin/orders/{first}/shipment")
    staff.post(f"/api/admin/orders/{first}/delivery")
    second = place_order(owner, catalog_data["mug_blue"], 1)["order_id"]
    staff.post(f"/api/admin/orders/{second}/cancel")
    rows = list(OrderStatusHistory.objects.filter(order_id=first).order_by("id").values_list(
        "from_status", "to_status", "actor_role", "actor_id"))
    assert rows == [(None, "created", "buyer", buyer.id), ("created", "paid", "buyer", buyer.id),
                    ("paid", "shipped", "admin", admin.id), ("shipped", "delivered", "admin", admin.id)]
    assert OrderStatusHistory.objects.filter(order_id=second).count() == 2
    assert all(row.changed_at is not None for row in OrderStatusHistory.objects.all())
    audits = list(AuditLog.objects.order_by("id").values_list("event_type", "result", "user_id"))
    assert audits == [("login_success", "success", buyer.id), ("login_success", "success", admin.id)]
    for statement in ("UPDATE accounts_auditlog SET result = 'failure'",
                      "UPDATE orders_orderstatushistory SET to_status = 'paid'"):
        with pytest.raises(DatabaseError), transaction.atomic():
            from django.db import connection

            with connection.cursor() as cursor:
                cursor.execute(statement)
    assert AuditLog.objects.filter(result="failure").count() == 0


# trace: NFR-SC-19, NFR-SC-21, IF-028, CMP-001
@pytest.mark.django_db
def test_pre_login_session_value_is_not_authenticated_after_login(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-002-021
    from django.contrib.sessions.models import Session

    attacker_fixed = new_client()
    attacker_fixed.get("/login/")
    fixed = attacker_fixed.cookies["sessionid"].value
    victim = new_client()
    victim.cookies["sessionid"] = fixed
    response = screen_post(victim, "/login/", "/login/", {"email": "buyer1@example.com", "password": DEFAULT_PASSWORD})
    issued = response.cookies["sessionid"]
    assert response.status_code == 302 and issued.value != fixed and issued["httponly"] is True
    assert not Session.objects.filter(session_key=fixed).exists() or \
        "_auth_user_id" not in Session.objects.get(session_key=fixed).get_decoded()
    replay = new_client()
    replay.cookies["sessionid"] = fixed
    assert replay.get("/cart/").status_code == 302
    assert victim.get("/cart/").status_code == 200
    csrf = response.cookies.get("csrftoken")
    assert csrf is None or csrf["httponly"] is True
