# trace: FR-011, FR-030, FR-031, FR-033, FR-041, FR-042, FR-060, NFR-EN-03, NFR-EN-04, NFR-EN-08, NFR-LG-01, NFR-OM-01
# trace: NFR-OM-04, NFR-OM-05, NFR-OM-06, NFR-OM-11, NFR-OM-13, NFR-OM-17, NFR-OM-18, NFR-SC-15, NFR-SC-22, NFR-SC-24
# trace: AC-UC-007-014, AC-UC-007-016, AC-UC-011-004, AC-UC-013-001, AC-UC-013-002, AC-UC-013-003, AC-UC-013-004
# trace: AC-UC-013-005, AC-UC-013-006, AC-UC-013-007, AC-UC-013-008, AC-UC-013-009, AC-UC-013-010, AC-UC-013-011
# trace: DES-001, DES-009, DES-010, CMP-004, CMP-011, CMP-012, CMP-013, IF-001, IF-018, IF-022, IF-026, IF-027
# trace: SEQ-013, DF-012, DF-013, DF-014, EC-005, EC-018, EC-022, EC-023, EC-026
"""初期データ一括投入（CLI と DB）・ログ・設定・運用機能の結合試験。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from io import StringIO
from pathlib import Path

import pytest
from _helpers import SHIPPING, anonymous_api, api_for, make_user, place_order

APP_DIR = Path(__file__).resolve().parents[2]
SEED = Path(__file__).resolve().parent / "fixtures" / "it_seed.json"


# trace: FR-060, DES-010
def _load(path, reset=False):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    out = StringIO()
    try:
        call_command("load_initial_data", str(path), reset=reset, stdout=out)
        return 0, out.getvalue()
    except CommandError as error:
        return error.returncode, str(error)


# trace: FR-060, DES-010
def _counts():
    from accounts.models import User
    from catalog.models import Category, Coupon, Product, ProductCategory, Sku, Supplier

    return {"users": User.objects.count(), "suppliers": Supplier.objects.count(),
            "categories": Category.objects.count(), "products": Product.objects.count(),
            "product_categories": ProductCategory.objects.count(), "skus": Sku.objects.count(),
            "coupons": Coupon.objects.count()}


# trace: FR-060, DES-010
def _seed_variant(tmp_path, mutate):
    document = json.loads(SEED.read_text(encoding="utf-8"))
    mutate(document)
    path = tmp_path / "variant.json"
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return path


# trace: FR-060, NFR-EN-04, IF-027, CMP-011, SEQ-013
@pytest.mark.django_db
def test_initial_data_load_counts_defaults_login_and_visibility(clock):
    # 検証する受入条件・関連設計: AC-UC-013-001, AC-UC-013-002, AC-UC-013-003, AC-UC-013-010
    from catalog.models import Category, Product

    code, output = _load(SEED)
    assert code == 0 and "初期データ一括投入に成功しました" in output
    assert _counts() == {"users": 2, "suppliers": 1, "categories": 2, "products": 3, "product_categories": 2,
                         "skus": 3, "coupons": 1}
    for label, count in (("利用者", 2), ("仕入先", 1), ("商品分類", 2), ("商品", 3), ("在庫単位", 3), ("クーポン", 1)):
        assert f"{label}: {count}件" in output
    assert "seed.admin@example.com" not in output and "SeedAdm1nPass" not in output and "投入 管理者" not in output
    assert anonymous_api().post("/api/auth/login", {"email": "seed.admin@example.com",
                                                     "password": "SeedAdm1nPass"})[1]["user"]["role"] == "admin"
    buyer = anonymous_api().post("/api/auth/login", {"email": "seed.buyer@example.com", "password": "SeedBuy3rPass"})
    assert buyer[0] == 200 and buyer[1]["user"]["name"] == "髙橋 𠮷子"
    child = Category.objects.get(code="it-child")
    assert child.parent.code == "it-root" and child.depth == 2 and child.display_order == 5
    assert Category.objects.get(code="it-root").display_order == 0
    default = Product.objects.get(code="IT-P3")
    assert default.is_published is True and default.description == "" and default.registered_at == clock.now()
    assert Product.objects.get(code="IT-P1").description == "改行\nあり"
    listing = anonymous_api().get("/api/products")[1]
    assert [r["product_code"] for r in listing["results"]] == ["IT-P3", "IT-P1"]
    assert listing["results"][1]["product_name"] == "投入商品①（架空）"
    admin = api_for(make_user("ops.admin@example.com", role="admin"))
    skus = {r["sku"]: r["is_published"] for r in admin.get("/api/admin/skus")[1]["results"]}
    assert skus == {"IT-SKU-1": True, "IT-SKU-2": False, "IT-SKU-3": True}


# trace: FR-060, NFR-OM-04, NFR-SC-22, IF-027, CMP-011, CMP-012
@pytest.mark.django_db
def test_reset_load_removes_orders_and_carts_but_keeps_audit_logs(clock, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-013-004, AC-UC-013-008
    from django.contrib.sessions.models import Session

    from accounts.models import ApiToken, AuditLog
    from cart.models import Cart
    from orders.models import Order, OrderStatusHistory, PaymentRecord

    user = make_user("before.reset@example.com")
    api = api_for(user)
    order = place_order(api, catalog_data["mug_blue"], 1)
    api.post(f"/api/orders/{order['order_id']}/payment")
    api.post("/api/cart/items", {"sku_id": catalog_data["note_grid"].id, "quantity": 1})
    audits_before = list(AuditLog.objects.order_by("id").values_list("id", "event_type"))
    code, output = _load(SEED, reset=True)
    assert code == 0
    assert (Order.objects.count(), Cart.objects.count(), PaymentRecord.objects.count(),
            OrderStatusHistory.objects.count(), ApiToken.objects.count(), Session.objects.count()) == (0,) * 6
    assert _counts() == {"users": 2, "suppliers": 1, "categories": 2, "products": 3, "product_categories": 2,
                         "skus": 3, "coupons": 1}
    audits = list(AuditLog.objects.order_by("id").values_list("id", "event_type"))
    assert audits[:-1] == audits_before and audits[-1][1] == "initial_data_load"
    latest = AuditLog.objects.order_by("id").last()
    assert latest.result == "success" and latest.user_id is None
    detail = json.loads(latest.detail)
    assert detail["users"] == 2 and detail["skus"] == 3 and "seed.buyer@example.com" not in latest.detail
    status, body = api.get("/api/auth/me")
    assert status == 401 and body["error"]["code"] == "AUTHENTICATION_REQUIRED"
    assert _load(SEED, reset=True)[0] == 0 and _counts()["users"] == 2
    assert AuditLog.objects.filter(event_type="initial_data_load").count() == 2


# trace: FR-060, NFR-OM-13, IF-027, EC-022, EC-023
@pytest.mark.django_db
def test_invalid_definitions_load_nothing_and_report_every_violation(clock, catalog_data, tmp_path):
    # 検証する受入条件・関連設計: AC-UC-013-005, AC-UC-013-006, AC-UC-013-007, AC-UC-013-009
    from accounts.models import AuditLog

    assert _load(SEED)[0] == 0
    before = _counts()
    code, message = _load(SEED)
    assert code == 1 and "何も投入しませんでした" in message and _counts() == before

    def broken(document):
        document["users"][0]["password"] = "short"
        document["skus"][0]["supplier_code"] = "NO-SUCH"
        document["skus"][1]["price"] = -1
        document["products"].append(dict(document["products"][0]))

    path = _seed_variant(tmp_path, broken)
    code, message = _load(path, reset=True)
    lines = message.splitlines()
    assert code == 1 and lines[-1] == "何も投入しませんでした。"
    assert any(line.startswith("利用者 1 password ") for line in lines)
    assert any(line.startswith("在庫単位 1 supplier_code ") for line in lines)
    assert any(line.startswith("在庫単位 2 price ") for line in lines)
    assert any(line.startswith("商品 4 code ") for line in lines)
    assert "short" not in message and "NO-SUCH" not in message
    assert _counts() == before and catalog_data["mug"].__class__.objects.filter(code="P-1").exists()
    for content in (b"{not json", b"\xff\xfe\x00broken", json.dumps({"unknown": []}).encode()):
        bad = tmp_path / "bad.json"
        bad.write_bytes(content)
        assert _load(bad, reset=True)[0] == 1 and _counts() == before
    assert _load(tmp_path / "missing.json", reset=True)[0] == 1 and _counts() == before
    failures = AuditLog.objects.filter(event_type="initial_data_load", result="failure")
    assert failures.count() == 6 and all(json.loads(row.detail)["users"] == 0 for row in failures)

    def renamed(document):
        for row in document["users"]:
            row["email"] = "x." + row["email"]
        for row in document["suppliers"] + document["products"] + document["coupons"]:
            row["code"] = row["code"] + "X"
        for row in document["categories"]:
            row["code"] += "x"
            row["name"] += "X"
            if "parent_code" in row:
                row["parent_code"] += "x"
        for row in document["products"]:
            if "category_codes" in row:
                row["category_codes"] = [code + "x" for code in row["category_codes"]]
        for row in document["skus"]:
            row.update(sku=row["sku"] + "X", product_code=row["product_code"] + "X",
                       supplier_code=row["supplier_code"] + "X")

    code, message = _load(_seed_variant(tmp_path, renamed))
    assert code == 0, message
    assert _counts()["skus"] == before["skus"] + 3


# trace: FR-060, NFR-SC-15, IF-027, CMP-011
@pytest.mark.django_db(transaction=True)
def test_cli_exit_codes_messages_and_no_web_entry_point(clock):
    # 検証する受入条件・関連設計: AC-UC-013-009, AC-UC-013-011
    from django.db import connection

    env = dict(os.environ, DJANGO_SETTINGS_MODULE="config.settings_test", POSTGRES_DB=connection.settings_dict["NAME"])
    env.pop("DJANGO_ALLOW_ASYNC_UNSAFE", None)

    def run(*args):
        result = subprocess.run([sys.executable, "manage.py", "load_initial_data", *args], cwd=APP_DIR, env=env,
                                capture_output=True, timeout=120)
        return result.returncode, result.stdout.decode("utf-8"), result.stderr.decode("utf-8")

    code, out, err = run()
    assert code == 2 and "何も投入しませんでした" in err
    code, out, err = run(str(SEED), "--force")
    assert code == 2 and "何も投入しませんでした" in err
    code, out, err = run(str(SEED))
    assert code == 0 and "初期データ一括投入に成功しました" in out and "SeedBuy3rPass" not in out + err
    code, out, err = run(str(SEED))
    assert code == 1 and "何も投入しませんでした" in err and "seed.buyer@example.com" not in out + err
    client = anonymous_api()
    for path in ("/api/admin/load-initial-data", "/api/initial-data", "/api/admin/initial_data"):
        for method in ("GET", "POST"):
            assert client.json(method, path, {})[0] == 404
    from config.urls import urlpatterns

    assert "load" not in str(urlpatterns).lower() and "initial" not in str(urlpatterns).lower()


# trace: NFR-EN-04, FR-030, FR-041, IF-001, CMP-013
@pytest.mark.django_db
def test_dates_are_japan_time_and_japanese_values_round_trip(clock, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-011-004
    from _helpers import at

    clock.set(at(2027, 4, 15, 23, 30, 0))
    user = make_user("tz@example.com", name="𠮷野 髙子")
    api = api_for(user)
    order = place_order(api, catalog_data["mug_blue"], 1, recipient_name="𠮷野 髙子", address1="神奈川県𩸽町")
    assert order["ordered_at"] == "2027-04-15T23:30:00+09:00"
    assert order["shipping_address"]["recipient_name"] == "𠮷野 髙子"
    assert api.get("/api/auth/me")[1]["name"] == "𠮷野 髙子"
    staff = api_for(make_user("tz.admin@example.com", role="admin"))
    found = staff.get("/api/admin/orders?ordered_from=2027-04-15&ordered_to=2027-04-15")[1]
    assert [r["order_number"] for r in found["results"]] == [order["order_number"]]
    assert staff.get("/api/admin/orders?ordered_from=2027-04-16")[1]["total_count"] == 0
    from django.conf import settings

    assert settings.TIME_ZONE == "Asia/Tokyo" and settings.USE_TZ is True


# trace: NFR-OM-01, NFR-OM-11, NFR-OM-18, IF-001, EC-026, CMP-013, DF-012, DF-013, DF-014
@pytest.mark.django_db
def test_request_id_traces_payment_logs_and_invalid_ids_are_replaced(clock, buyer, catalog_data, app_logs):
    # 検証する受入条件・関連設計: AC-UC-007-016
    from core import testhooks

    api = api_for(buyer)
    order = place_order(api, catalog_data["mug_blue"], 1)
    testhooks.set_payment_fault("connection_error")
    response = api.call("POST", f"/api/orders/{order['order_id']}/payment", headers={"X-Request-ID": "pay-trace.01:x"})
    assert response.status_code == 502 and response["X-Request-ID"] == "pay-trace.01:x"
    testhooks.set_payment_fault(None)
    ok = api.call("POST", f"/api/orders/{order['order_id']}/payment", headers={"X-Request-ID": "pay-trace-02"})
    assert ok.status_code == 200
    records = app_logs.records()
    first = [r for r in records if r["request_id"] == "pay-trace.01:x"]
    assert {r["log_type"] for r in first} >= {"access", "application", "error", "integration"}
    assert {r["result"] for r in first if r["log_type"] == "integration"} == {"requested", "error"}
    assert all(r["user_id"] == buyer.id for r in first if r["log_type"] in ("access", "application"))
    error = next(r for r in first if r["log_type"] == "error")
    assert error["error_type"] == "payment_service_error" and error["exception_type"] == "ConnectionError"
    second = [r for r in records if r["request_id"] == "pay-trace-02"]
    approved = next(r for r in second if r["log_type"] == "integration" and r["result"] == "approved")
    assert approved["transaction_ref"].startswith("MOCK-") and approved["amount"] == order["amounts"]["total"]
    for bad in ("x" * 129, "bad id", "line\nbreak", "日本語"):
        response = api.call("GET", "/api/auth/me", headers={"X-Request-ID": bad})
        assert len(response["X-Request-ID"]) == 36 and response["X-Request-ID"] != bad
    assert api.call("GET", "/api/auth/me", headers={"X-Request-ID": "a" * 128})["X-Request-ID"] == "a" * 128


# trace: NFR-OM-06, NFR-OM-17, FR-031, IF-026, CMP-013
def test_test_states_reproduce_only_outside_production_and_settings_follow_environment(tmp_path):
    script = ("import json,django;django.setup();from django.conf import settings as s;"
              "from core import testhooks,clock;"
              "print(json.dumps({'debug':s.DEBUG,'hosts':s.ALLOWED_HOSTS,'secure':s.SESSION_COOKIE_SECURE,"
              "'hooks':testhooks.enabled(),'env':s.MC_ENVIRONMENT,'gateway':s.PAYMENT_GATEWAY_CLASS}))")
    base = {key: value for key, value in os.environ.items() if not key.startswith(("MC_", "DJANGO_"))}
    base.update({"DJANGO_SETTINGS_MODULE": "config.settings", "DJANGO_SECRET_KEY": "it-secret-for-settings-check",
                 "POSTGRES_PASSWORD": "unused-in-settings-check"})

    def settings_with(**env):
        result = subprocess.run([sys.executable, "-c", script], cwd=APP_DIR, env=dict(base, **env),
                                capture_output=True, timeout=60)
        return result.returncode, result.stdout.decode("utf-8"), result.stderr.decode("utf-8")

    code, out, _ = settings_with()
    assert code == 0
    values = json.loads(out)
    assert values == {"debug": False, "hosts": [], "secure": True, "hooks": False, "env": "production",
                      "gateway": "payments.mock.MockPaymentGateway"}
    code, out, _ = settings_with(MC_ENVIRONMENT="verification", MC_TEST_HOOKS_ENABLED="true",
                                 MC_SECURE_COOKIES="false", DJANGO_ALLOWED_HOSTS="a.example, b.example")
    values = json.loads(out)
    assert code == 0 and values["hooks"] is True and values["secure"] is False
    assert values["hosts"] == ["a.example", "b.example"] and values["env"] == "verification"
    for forbidden in ({"DJANGO_DEBUG": "true"}, {"MC_TEST_HOOKS_ENABLED": "true"}, {"MC_SECURE_COOKIES": "false"}):
        code, out, err = settings_with(MC_ENVIRONMENT="production", **forbidden)
        assert code != 0 and "ImproperlyConfigured" in err, forbidden
    code, _, err = settings_with(DJANGO_SECRET_KEY="")
    assert code != 0 and "DJANGO_SECRET_KEY" in err
    hooks = ("from core import testhooks,clock;import datetime as d;"
             "clock.set_now(d.datetime(2027,1,1,tzinfo=d.timezone.utc))")
    result = subprocess.run([sys.executable, "-c", "import django;django.setup();" + hooks], cwd=APP_DIR,
                            env=dict(base, MC_ENVIRONMENT="production"), capture_output=True, timeout=60)
    assert result.returncode != 0 and b"disabled" in result.stderr


# trace: NFR-OM-06, FR-031, FR-030, IF-026, EC-005, EC-018, CMP-013
@pytest.mark.django_db
def test_verification_states_clock_delay_and_fault_are_reproducible(clock, buyer, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-007-014
    from _helpers import at

    from core import testhooks

    clock.set(at(2030, 1, 2, 3, 4, 5))
    api = api_for(buyer)
    order = place_order(api, catalog_data["mug_blue"], 1)
    assert order["ordered_at"] == "2030-01-02T03:04:05+09:00"
    testhooks.set_payment_fault("invalid_transaction_ref")
    assert api.post(f"/api/orders/{order['order_id']}/payment")[0] == 502
    testhooks.set_payment_fault(None, delay_seconds=0.5)
    assert api.post(f"/api/orders/{order['order_id']}/payment")[0] == 200
    api.post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 1})
    testhooks.set_fail_point("order_place_after_stock")
    assert api.post("/api/orders", SHIPPING)[0] == 500
    testhooks.reset()
    assert api.post("/api/orders", SHIPPING)[0] == 201


# trace: NFR-OM-05, NFR-EN-03, NFR-EN-08, DES-001, DES-009
def test_all_components_start_from_stopped_and_product_list_is_served(tmp_path):
    import time
    import urllib.request

    root = APP_DIR.parent
    project = "mc-it-om05"
    override = tmp_path / "om05.override.yaml"
    override.write_text("services:\n  app:\n    ports: !override\n      - \"127.0.0.1:18085:8000\"\n"
                        "  db:\n    ports: !reset []\n", encoding="utf-8")
    compose = ["docker", "compose", "-p", project, "-f", str(root / "compose.yaml"), "-f", str(override)]
    subprocess.run([*compose, "down", "-v", "--remove-orphans"], cwd=root, capture_output=True, timeout=300)
    try:
        ps = subprocess.run([*compose, "ps", "-q"], cwd=root, capture_output=True, timeout=60)
        assert ps.stdout.strip() == b""
        up = subprocess.run([*compose, "up", "-d", "--build", "--wait"], cwd=root, capture_output=True, timeout=900)
        assert up.returncode == 0, up.stderr.decode("utf-8", "replace")[-2000:]
        deadline, html, status = time.monotonic() + 180, "", None
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen("http://127.0.0.1:18085/", timeout=10) as response:
                    status, html = response.status, response.read().decode("utf-8")
                    break
            except OSError:
                time.sleep(2)
        assert status == 200 and "商品一覧｜MiniCommerce" in html
        services = subprocess.run([*compose, "ps", "--format", "json"], cwd=root, capture_output=True, timeout=60)
        raw = services.stdout.decode("utf-8").strip()
        rows = json.loads(raw) if raw.startswith("[") else [json.loads(line) for line in raw.splitlines() if line]
        assert {row["Service"] for row in rows} == {"app", "db"} and all(row["State"] == "running" for row in rows)
        command = subprocess.run(["docker", "inspect", "-f", "{{json .Config.Cmd}}", f"{project}-app-1"],
                                 capture_output=True, timeout=60)
        assert b"gunicorn" in command.stdout and b"runserver" not in command.stdout
    finally:
        subprocess.run([*compose, "down", "-v", "--remove-orphans"], cwd=root, capture_output=True, timeout=300)


# trace: NFR-LG-01, NFR-SC-24, FR-033, FR-042, FR-011, IF-018, IF-022, CMP-004
@pytest.mark.django_db
def test_personal_information_is_disclosed_only_to_owner_and_admin(clock, buyer, other_buyer, admin, catalog_data):
    owner = api_for(buyer)
    order = place_order(owner, catalog_data["mug_blue"], 1)
    personal = ("受取 花子", "0312345678", "架空区架空町1-2-3", "buyer1@example.com", "購入 一郎")
    for api, path in ((anonymous_api(), "/api/products"), (anonymous_api(), f"/api/products/{catalog_data['mug'].id}"),
                      (api_for(other_buyer), f"/api/orders/{order['order_id']}"), (api_for(other_buyer), "/api/orders"),
                      (anonymous_api(), "/api/categories")):
        status, body = api.get(path)
        assert all(value not in json.dumps(body, ensure_ascii=False) for value in personal), path
    own = json.dumps(owner.get(f"/api/orders/{order['order_id']}")[1], ensure_ascii=False)
    assert "受取 花子" in own and "buyer1@example.com" not in own
    staff = json.dumps(api_for(admin).get(f"/api/admin/orders/{order['order_id']}")[1], ensure_ascii=False)
    assert "buyer1@example.com" in staff and "受取 花子" in staff
    from accounts.models import User

    assert "Passw0rdTest" not in User.objects.get(pk=buyer.pk).password
