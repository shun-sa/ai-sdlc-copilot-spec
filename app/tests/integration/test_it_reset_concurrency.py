# trace: FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-030, FR-040, FR-043, FR-060
# trace: AC-UC-002-015, AC-UC-013-004, DES-010, CMP-001, CMP-003, CMP-005, CMP-011, IF-007, IF-027, IF-028, IF-029
# trace: SEQ-014, EC-024, EC-029, EC-030, EC-031
"""初期データ一括投入（--reset あり・なし）と並行する照会・更新・画面要求の結合試験。

FR-060 6.26.9、EC-024〜EC-031。
"""

from __future__ import annotations

import json
import threading
from io import StringIO
from pathlib import Path

import pytest
from _helpers import DEFAULT_PASSWORD, anonymous_api, api_for, make_user, screen_client_for

SEED = Path(__file__).resolve().parent / "fixtures" / "it_seed.json"


# trace: FR-060, DES-010
def _load_now(path=SEED, reset=True):
    """別スレッド（別のDB接続）で投入を実行し、確定まで待つ。"""

    from django.core.management import call_command
    from django.core.management.base import CommandError
    from django.db import connections

    result = {}

    def run():
        try:
            call_command("load_initial_data", str(path), reset=reset, stdout=StringIO())
            result["code"] = 0
        except CommandError as error:
            result["code"] = error.returncode
        finally:
            connections.close_all()

    worker = threading.Thread(target=run)
    worker.start()
    worker.join(120)
    return result.get("code")


# trace: FR-060, DES-010
def _variant(tmp_path):
    document = json.loads(SEED.read_text(encoding="utf-8"))
    document["products"].append({"code": "IT-P4", "name": "追加商品", "category_codes": ["it-root"],
                                 "registered_at": "2027-03-05T09:00:00+09:00"})
    document["skus"].append({"sku": "IT-SKU-4", "product_code": "IT-P4", "supplier_code": "SUP-IT1",
                             "spec_name": "標準", "price": 500, "stock_quantity": 9})
    document["users"].append({"email": "late.user@example.com", "password": "LateUser1Pass", "name": "後続 利用者",
                              "role": "buyer"})
    path = tmp_path / "variant.json"
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return path


# trace: FR-060, FR-011, FR-010, FR-012, IF-007, IF-027, IF-029, EC-024, CMP-011, CMP-005
@pytest.mark.django_db(transaction=True)
def test_queries_during_load_see_either_before_or_after_state(clock, tmp_path, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-013-004
    variant = _variant(tmp_path)
    api = anonymous_api()
    states = {}
    for name, path in (("seed", SEED), ("variant", variant), ("seed", SEED)):
        assert _load_now(path) == 0
        snapshot = (api.get("/api/products")[1], api.get("/api/categories")[1])
        states.setdefault(json.dumps(_shape(snapshot), ensure_ascii=False), name)
    assert sorted(states.values()) == ["seed", "variant"]
    for trial, path in enumerate((variant, SEED, variant)):
        readers = [close_connections(lambda: [_shape((anonymous_api().get("/api/products")[1],
                                                      anonymous_api().get("/api/categories")[1]))
                                              for _ in range(3)]) for _ in range(4)]
        loader = close_connections(lambda p=path: _load_now(p))
        results = sdlc_test_support.parallel_start([loader, *readers])
        assert results[0]["value"] == 0, trial
        for item in results[1:]:
            for shape in item["value"]:
                assert json.dumps(shape, ensure_ascii=False) in states, (trial, shape)


# trace: FR-060, DES-010
def _shape(snapshot):
    products, categories = snapshot
    return {"total": products["total_count"],
            "products": [(r["product_code"], r["min_price"], r["in_stock"],
                          [c["category_name"] for c in r["categories"]]) for r in products["results"]],
            "categories": [(c["category_code"], c["parent_category_id"] is None) for c in categories]}


# trace: FR-060, FR-004, FR-021, FR-043, IF-027, IF-029, EC-030, EC-031, CMP-003
@pytest.mark.django_db(transaction=True)
def test_requests_of_deleted_requesters_are_authentication_errors(clock, tmp_path, monkeypatch):
    # 検証する受入条件・関連設計: AC-UC-013-004
    from api.authentication import BearerTokenAuthentication

    buyer = make_user("will.vanish@example.com")
    staff = make_user("will.vanish.admin@example.com", role="admin")
    buyer_api, admin_api = api_for(buyer), api_for(staff)
    assert _load_now(SEED, reset=True) == 0
    status, body = buyer_api.post("/api/cart/items", {"sku_id": 987654321, "quantity": 1})
    assert status == 401 and body["error"]["code"] == "AUTHENTICATION_REQUIRED"
    status, body = admin_api.post("/api/admin/orders/987654321/shipment")
    assert status == 401 and body["error"]["code"] == "AUTHENTICATION_REQUIRED"
    assert anonymous_api().post("/api/auth/login", {"email": "will.vanish@example.com",
                                                     "password": DEFAULT_PASSWORD})[0] == 401
    original = BearerTokenAuthentication.authenticate
    state = {"armed": False}

    def authenticate_then_reset(self, request):
        result = original(self, request)
        if state["armed"] and result is not None:
            state["armed"] = False
            assert _load_now(_variant(tmp_path), reset=True) == 0
        return result

    monkeypatch.setattr(BearerTokenAuthentication, "authenticate", authenticate_then_reset)
    cases = (("buyer", "/api/auth/me"), ("buyer", "/api/orders"), ("admin", "/api/admin/orders"),
             ("admin", "/api/admin/skus"), ("admin", "/api/auth/me"))
    for index, (role, path) in enumerate(cases):
        api = api_for(make_user(f"snap{index}.{role}@example.com", role=role))
        state["armed"] = True
        status, body = api.get(path)
        assert status == 401 and body["error"]["code"] == "AUTHENTICATION_REQUIRED", path
        assert "late.user@example.com" not in json.dumps(body) and "IT-SKU-4" not in json.dumps(body)


# trace: FR-060, FR-020, FR-022, FR-040, IF-028, EC-029, CMP-001, SEQ-014
@pytest.mark.django_db(transaction=True)
def test_screen_session_lost_by_reset_leads_to_login_not_bad_request(clock, monkeypatch):
    # 検証する受入条件・関連設計: AC-UC-002-015
    from django.contrib.sessions.backends.db import SessionStore

    from cart.models import CartItem

    original = SessionStore.save
    state = {"armed": False}

    def save_after_reset(self, must_create=False):
        if state["armed"] and not must_create:
            state["armed"] = False
            assert _load_now(SEED, reset=True) == 0
        return original(self, must_create)

    monkeypatch.setattr(SessionStore, "save", save_after_reset)
    for path in ("/cart/", "/orders/"):
        user = make_user(f"screen.{path.strip('/')}@example.com")
        client = screen_client_for(user)
        old_key = client.cookies["sessionid"].value
        state["armed"] = True
        response = client.get(path)
        assert response.status_code == 302 and response["Location"] == "/login/?next=" + path.replace("/", "%2F")
        assert response.cookies["sessionid"].value != old_key
        assert client.get(path).status_code == 302
    staff = make_user("screen.admin@example.com", role="admin")
    client = screen_client_for(staff)
    state["armed"] = True
    response = client.get("/admin/orders/")
    assert response.status_code == 302 and response["Location"].startswith("/login/?next=")
    from catalog.models import Sku

    sku = Sku.objects.filter(stock_quantity__gt=1, product__is_published=True).first()
    user = make_user("screen.post@example.com")
    api_for(user).post("/api/cart/items", {"sku_id": sku.id, "quantity": 1})
    client = screen_client_for(user)
    item = CartItem.objects.get(cart__buyer=user)
    from _helpers import csrf_of

    csrf, token = csrf_of(client, "/cart/")
    state["armed"] = True
    response = client.post(f"/cart/items/{item.id}/quantity", {"quantity": "2", "csrfmiddlewaretoken": csrf,
                                                               "submission_token": token})
    assert response.status_code == 302 and response["Location"] == "/login/?next=%2Fcart%2F"
    assert not CartItem.objects.filter(pk=item.id).exists()
    visitor = screen_client_for(make_user("screen.top@example.com"))
    state["armed"] = True
    top = visitor.get("/")
    assert top.status_code == 200 and "sessionid" in top.cookies
    assert state["armed"] is False
    assert visitor.get("/cart/").status_code == 302 and visitor.get("/").status_code == 200


# trace: FR-060, FR-002, FR-003, FR-021, FR-030, IF-027, IF-029, EC-024, EC-031, CMP-011
@pytest.mark.django_db(transaction=True)
def test_parallel_reset_with_logged_in_requests_has_no_bad_request_or_server_error(clock, sdlc_test_support,
                                                                                   close_connections):
    # 検証する受入条件・関連設計: AC-UC-013-004
    from django.db import connection

    assert _load_now(SEED) == 0
    from catalog.models import Sku

    for trial in range(3):
        sku = Sku.objects.get(sku="IT-SKU-1")
        buyer = make_user(f"par.buyer{trial}@example.com")
        staff = make_user(f"par.admin{trial}@example.com", role="admin")
        buyer_api, admin_api = api_for(buyer), api_for(staff)
        buyer_api.post("/api/cart/items", {"sku_id": sku.id, "quantity": 1})
        screen = screen_client_for(buyer)
        operations = _operations(buyer_api, admin_api, screen, sku.id)
        results = sdlc_test_support.parallel_start([close_connections(lambda: _load_now(SEED, reset=True))] +
                                                   [close_connections(op) for op in operations])
        assert results[0]["value"] == 0
        statuses = [item["value"] for item in results[1:]]
        assert all(status in (200, 201, 204, 302, 401, 404, 409) for status in statuses), (trial, statuses)
        assert 400 not in statuses and 500 not in statuses
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM orders_order")
        assert cursor.fetchone()[0] == 0


# trace: FR-060, DES-010
def _operations(buyer_api, admin_api, screen, sku_id):
    shipping = {"recipient_name": "並行", "postal_code": "1234567", "prefecture_code": "13", "address1": "架空1",
                "phone_number": "0312345678"}
    return [
        lambda: buyer_api.get("/api/cart")[0],
        lambda: buyer_api.post("/api/cart/items", {"sku_id": sku_id, "quantity": 1})[0],
        lambda: buyer_api.post("/api/orders", shipping)[0],
        lambda: admin_api.get("/api/admin/orders")[0],
        lambda: admin_api.get("/api/admin/skus")[0],
        lambda: anonymous_api().post("/api/auth/login", {"email": "seed.buyer@example.com",
                                                         "password": "SeedBuy3rPass"})[0],
        lambda: buyer_api.post("/api/auth/logout")[0],
        lambda: screen.get("/cart/").status_code,
        lambda: screen.get("/orders/").status_code,
        lambda: anonymous_api().get("/api/products")[0],
    ]
