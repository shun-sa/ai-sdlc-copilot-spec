# trace: FR-011, FR-012, FR-032, FR-040, FR-041, FR-060, NFR-OM-01, NFR-OM-06, NFR-OM-17, NFR-OM-18, NFR-SC-06
# trace: NFR-EN-04, NFR-PF-16, CMP-013, DES-009, IF-001, IF-029, EC-014
"""CMP-013 横断基盤（ページング CMN-35、識別子の解釈 CMN-18、入力の正規化 CMN-15、要求ID、JSONログ、
環境変数の安全側既定値、検証用時計・試験フック、読取り専用スナップショット、--reset 削除対象レジストリ）の単体試験。"""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ImproperlyConfigured

from core import clock as app_clock
from core import logging as applog
from core import reset, testhooks
from core.envconfig import load
from core.pagination import PAGE_REASON, Page, bounds, parse_page, total_pages
from core.requestctx import accept_request_id, current_request_id, request_id_var, set_user_id, user_id_var
from core.text import MAX_DB_ID, norm_text, parse_identifier, strip

JST = ZoneInfo("Asia/Tokyo")
UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


# trace: FR-011, FR-032, FR-040, FR-041, IF-001, EC-014
@pytest.mark.parametrize(
    ("raw", "page", "reason"),
    [
        (None, 1, None),
        ("", 1, None),
        ("1", 1, None),
        ("2", 2, None),
        (3, 3, None),
        ("0", None, PAGE_REASON),
        (0, None, PAGE_REASON),
        ("-1", None, PAGE_REASON),
        ("1.5", None, PAGE_REASON),
        ("abc", None, PAGE_REASON),
        ("１", None, PAGE_REASON),
        (True, None, PAGE_REASON),
        (1.0, None, PAGE_REASON),
    ],
)
def test_page_number_must_be_integer_of_one_or_more(raw, page, reason):
    """CMN-35：ページ番号は1以上の整数、省略時は1。整数でない・1未満は入力エラー。"""

    assert parse_page(raw) == (page, reason)


# trace: FR-011, FR-032, FR-040, FR-041, IF-001, EC-014
def test_total_pages_and_slice_bounds():
    """CMN-35：総ページ数＝総件数÷件数の切上げ（0件は0）。総ページ数超過は0件（範囲外でもエラーにしない）。"""

    assert [total_pages(n, 20) for n in (0, 1, 20, 21, 40, 41)] == [0, 1, 1, 2, 2, 3]
    assert bounds(1, 20, 45) == (0, 20)
    assert bounds(3, 20, 45) == (40, 45)
    assert bounds(4, 20, 45) == (45, 45)
    assert bounds(10**30, 50, 7) == (7, 7)
    page = Page(["a", "b"], 2, 2, 4, 2)
    assert (page.start_index, page.end_index) == (3, 4)
    empty = Page([], 5, 20, 4, 1)
    assert (empty.start_index, empty.end_index) == (0, 0)


# trace: FR-012, CMP-013
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1", 1),
        (7, 7),
        (str(MAX_DB_ID), MAX_DB_ID),
        (str(MAX_DB_ID + 1), None),
        ("0", None),
        ("-3", None),
        ("abc", None),
        ("１２", None),
        ("1.0", None),
        ("", None),
        (None, None),
        (True, None),
        (0, None),
    ],
)
def test_identifier_interpretation(raw, expected):
    """CMN-18：識別子として解釈できない値は対象なし（None）として扱う。"""

    assert parse_identifier(raw) == expected


# trace: FR-012, CMP-013
def test_identifier_with_more_than_4300_digits_is_not_found_instead_of_error():
    """CMN-18：4301桁の数字列は該当データなし（対象なし）であり、例外で処理を中断しない。"""

    assert parse_identifier("9" * 4301) is None


# trace: FR-011, CMP-013
def test_text_normalization_strips_halfwidth_fullwidth_tab_newline():
    """CMN-15：前後の空白（半角・全角スペース・タブ・改行）を除去し、中間の空白は残す。"""

    assert strip(" \u3000\t\nキッチン 用品\r\n\u3000") == "キッチン 用品"
    assert norm_text(None) == ""
    assert norm_text(5) is None
    assert norm_text("  a  ") == "a"


# trace: NFR-OM-18, CMP-013
def test_request_id_accepts_only_safe_values_otherwise_generates_uuid4():
    """要求の識別子：1〜128文字・英数字と . _ : - だけを引き継ぎ、それ以外は新しい識別子を採番する。"""

    assert accept_request_id("abc.DEF_1:2-3") == "abc.DEF_1:2-3"
    assert accept_request_id("a" * 128) == "a" * 128
    for bad in (None, "", "a" * 129, "bad id", "id<script>", "日本語"):
        assert UUID4.fullmatch(accept_request_id(bad))


# trace: NFR-OM-01, NFR-OM-18, NFR-SC-06, CMP-013
def test_access_log_is_json_with_required_fields_and_allowlist(caplog):
    """NFR-OM-01：日時（+09:00）・重要度・要求ID・要求の種類・要求先・応答結果・利用者・処理時間を JSON 1行で出力し、
    許可していない項目（メールアドレス・Cookie 等）は出力しない（NFR-SC-06）。"""

    rid = request_id_var.set("req-123")
    uid = user_id_var.set(None)
    try:
        set_user_id(42)
        with caplog.at_level(logging.INFO, logger="minicommerce"):
            applog.access("GET", "/orders/", 200, 15)
            applog._emit(logging.INFO, "access", {"method": "POST", "path": "/login/", "status": 302,
                                                   "duration_ms": 3, "email": "x@example.com", "cookie": "s"})
        formatter = applog.JsonLinesFormatter()
        first, second = (json.loads(formatter.format(record)) for record in caplog.records[-2:])
    finally:
        user_id_var.reset(uid)
        request_id_var.reset(rid)
    assert first["log_type"] == "access" and first["level"] == "INFO"
    assert first["request_id"] == "req-123" and first["user_id"] == 42
    assert (first["method"], first["path"], first["status"], first["duration_ms"]) == ("GET", "/orders/", 200, 15)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}\+09:00", first["timestamp"])
    assert "email" not in second and "cookie" not in second
    assert set(second) == {"timestamp", "level", "log_type", "request_id", "user_id", "method", "path", "status",
                           "duration_ms"}


# trace: NFR-OM-01, NFR-SC-06, CMP-013
def test_error_log_records_location_but_not_exception_message(caplog):
    """エラーログは例外の型・発生箇所だけを出力し、例外メッセージ（入力値を含み得る）を出力しない。"""

    try:
        raise ValueError("secret-value buyer@example.com")
    except ValueError as exc:
        with caplog.at_level(logging.INFO, logger="minicommerce"):
            applog.error("unit", "system_error", exc)
    line = applog.JsonLinesFormatter().format(caplog.records[-1])
    payload = json.loads(line)
    assert payload["log_type"] == "error" and payload["level"] == "ERROR"
    assert payload["exception_type"] == "ValueError" and payload["error_type"] == "system_error"
    assert payload["function"] == "test_error_log_records_location_but_not_exception_message"
    assert "secret-value" not in line and "buyer@example.com" not in line


# trace: NFR-OM-01, NFR-SC-06, CMP-013
def test_foreign_records_and_exc_info_are_reduced_to_allowlisted_fields():
    """アプリ外のロガーの記録は process（ロガー名）だけ、例外付き記録は型・発生箇所だけを出力する。"""

    formatter = applog.JsonLinesFormatter()
    plain = logging.LogRecord("django.request", logging.WARNING, __file__, 1, "Not Found: /x?email=a@b", None, None)
    payload = json.loads(formatter.format(plain))
    assert payload["log_type"] == "application" and payload["process"] == "django.request"
    assert "a@b" not in json.dumps(payload)
    try:
        raise KeyError("token-abc")
    except KeyError:
        exc_info = sys.exc_info()
    failed = logging.LogRecord("gunicorn.error", logging.ERROR, __file__, 1, "boom token-abc", None, exc_info)
    error_payload = json.loads(formatter.format(failed))
    assert error_payload["log_type"] == "error" and error_payload["exception_type"] == "KeyError"
    assert "token-abc" not in json.dumps(error_payload)


# trace: NFR-OM-01, NFR-SC-06, CMP-013
def test_job_and_integration_logs_use_their_allowlists(caplog):
    with caplog.at_level(logging.INFO, logger="minicommerce"):
        applog.job("load_initial_data", "success", {"users": 2}, [], None)
        applog.integration("PO-00000001", 5500, "JPY", "approved", "MOCK-ABCDEFGHIJKLMNOP", 12)
        applog.application("login", "failure", "INVALID_CREDENTIALS")
    formatter = applog.JsonLinesFormatter()
    job, integration, application = (json.loads(formatter.format(r)) for r in caplog.records[-3:])
    assert job["user_id"] is None and job["counts"] == {"users": 2} and job["violations"] == []
    assert integration["order_number"] == "PO-00000001" and integration["amount"] == 5500
    assert integration["currency"] == "JPY" and integration["transaction_ref"] == "MOCK-ABCDEFGHIJKLMNOP"
    assert application["error_type"] == "INVALID_CREDENTIALS" and application["result"] == "failure"


# trace: NFR-OM-17, CMP-013
def test_environment_defaults_are_safe_when_unset():
    """NFR-OM-17：未設定は安全側（production 扱い・DEBUG 無効・試験フック無効・Secure Cookie 有効）。"""

    config = load({"DJANGO_SECRET_KEY": "k", "POSTGRES_PASSWORD": "p"})
    assert config.environment == "production" and config.is_production is True
    assert (config.debug, config.test_hooks_enabled, config.secure_cookies) == (False, False, True)
    assert config.allowed_hosts == []
    assert (config.db_name, config.db_user, config.db_host, config.db_port) == (
        "minicommerce", "minicommerce", "localhost", "5432")
    assert config.payment_gateway_class == "payments.mock.MockPaymentGateway"


# trace: NFR-OM-17, CMP-013
@pytest.mark.parametrize(
    "overrides",
    [
        {"DJANGO_DEBUG": "true"},
        {"MC_TEST_HOOKS_ENABLED": "true"},
        {"MC_SECURE_COOKIES": "false"},
        {"MC_ENVIRONMENT": "staging"},
        {"DJANGO_DEBUG": "maybe"},
        {"DJANGO_SECRET_KEY": " "},
        {"POSTGRES_PASSWORD": ""},
    ],
)
def test_forbidden_production_combinations_refuse_to_start(overrides):
    """production での DEBUG・試験フック・非Secure Cookie、未知の環境区分、必須の秘密値欠落は起動を拒否する。"""

    env = {"DJANGO_SECRET_KEY": "k", "POSTGRES_PASSWORD": "p", **overrides}
    with pytest.raises(ImproperlyConfigured):
        load(env)


# trace: NFR-OM-06, NFR-OM-17, CMP-013
def test_verification_and_test_environments_allow_hooks_but_settings_test_rejects_production():
    env = {"DJANGO_SECRET_KEY": "k", "POSTGRES_PASSWORD": "p", "MC_ENVIRONMENT": "verification",
           "MC_TEST_HOOKS_ENABLED": "yes", "MC_SECURE_COOKIES": "off", "DJANGO_ALLOWED_HOSTS": " a , ,b "}
    config = load(env)
    assert (config.environment, config.test_hooks_enabled, config.secure_cookies) == ("verification", True, False)
    assert config.allowed_hosts == ["a", "b"]
    forced = load({"DJANGO_SECRET_KEY": "k", "POSTGRES_PASSWORD": "p"}, force_test=True)
    assert (forced.environment, forced.test_hooks_enabled) == ("test", True)
    with pytest.raises(ImproperlyConfigured):
        load({"DJANGO_SECRET_KEY": "k", "POSTGRES_PASSWORD": "p", "MC_ENVIRONMENT": "production"}, force_test=True)


# trace: NFR-OM-17, CMP-013
def test_production_settings_enable_transport_security():
    from config.settings_base import build

    production = build(load({"DJANGO_SECRET_KEY": "k", "POSTGRES_PASSWORD": "p"}))
    verification = build(load({"DJANGO_SECRET_KEY": "k", "POSTGRES_PASSWORD": "p", "MC_ENVIRONMENT": "verification"}))
    assert production["DEBUG"] is False and production["MC_TEST_HOOKS_ENABLED"] is False
    assert production["SESSION_COOKIE_SECURE"] is True and production["CSRF_COOKIE_SECURE"] is True
    assert production["SECURE_SSL_REDIRECT"] is True and production["SECURE_HSTS_SECONDS"] == 31536000
    assert "SECURE_SSL_REDIRECT" not in verification
    assert production["TIME_ZONE"] == "Asia/Tokyo" and production["USE_TZ"] is True


# trace: NFR-OM-17, NFR-PF-16, CMP-013, DES-009, IF-001
def test_gunicorn_worker_counts_come_from_environment(monkeypatch):
    """DES-009 Scalability・NFR-PF-16：gunicorn のワーカー数・スレッド数は環境変数 GUNICORN_WORKERS・GUNICORN_THREADS の
    値で変更できる（プログラム変更不要）。解釈できない値・0以下は採用せず未設定時と同じ値で起動する（未設定時の値そのものは
    設計に記載がないため期待値にしない）。要求処理時間の上限（worker timeout）は IF-001 の30秒。"""

    import importlib

    import config.gunicorn as gunicorn_config

    monkeypatch.delenv("GUNICORN_WORKERS", raising=False)
    monkeypatch.delenv("GUNICORN_THREADS", raising=False)
    unset = importlib.reload(gunicorn_config)
    baseline = (unset.workers, unset.threads)
    assert all(isinstance(value, int) and value >= 1 for value in baseline)
    assert unset.timeout == 30
    monkeypatch.setenv("GUNICORN_WORKERS", "5")
    monkeypatch.setenv("GUNICORN_THREADS", "7")
    reloaded = importlib.reload(gunicorn_config)
    assert (reloaded.workers, reloaded.threads) == (5, 7)
    for workers, threads in (("x", "0"), ("0", "-3"), (" ", "1.5")):
        monkeypatch.setenv("GUNICORN_WORKERS", workers)
        monkeypatch.setenv("GUNICORN_THREADS", threads)
        reloaded = importlib.reload(gunicorn_config)
        assert (reloaded.workers, reloaded.threads) == baseline


# trace: NFR-OM-17, CMP-013
def test_product_settings_module_is_safe_by_default(monkeypatch):
    """DES-010・NFR-OM-17：環境変数を未設定にして config.settings を読むと production 扱い・DEBUG 無効・
    試験フック無効・Secure Cookie 有効。秘密値の欠落は起動拒否。"""

    import importlib

    for key in ("MC_ENVIRONMENT", "DJANGO_DEBUG", "MC_TEST_HOOKS_ENABLED", "MC_SECURE_COOKIES"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DJANGO_SECRET_KEY", "unit-only-secret")
    monkeypatch.setenv("POSTGRES_PASSWORD", "unit-only-password")
    sys.modules.pop("config.settings", None)
    try:
        module = importlib.import_module("config.settings")
        assert (module.MC_ENVIRONMENT, module.DEBUG, module.MC_TEST_HOOKS_ENABLED) == ("production", False, False)
        assert module.SESSION_COOKIE_SECURE is True and module.SECURE_SSL_REDIRECT is True
        monkeypatch.delenv("DJANGO_SECRET_KEY")
        sys.modules.pop("config.settings", None)
        with pytest.raises(ImproperlyConfigured):
            importlib.import_module("config.settings")
    finally:
        sys.modules.pop("config.settings", None)


# trace: NFR-OM-06, NFR-EN-04, CMP-013
def test_clock_override_is_jst_and_truncated_to_seconds():
    """NFR-OM-06(1)：判定用の現在日時を秒未満を含めて設定でき、業務時刻は JST・秒未満切捨て。"""

    app_clock.set_now(datetime(2027, 4, 30, 14, 59, 59, 900000, tzinfo=ZoneInfo("UTC")))
    value = app_clock.now()
    assert value == datetime(2027, 4, 30, 23, 59, 59, tzinfo=JST)
    assert value.utcoffset().total_seconds() == 9 * 3600 and value.microsecond == 0
    assert app_clock.get_now() == value
    with pytest.raises(ValueError):
        app_clock.set_now(datetime(2027, 1, 1))
    app_clock.set_now(None)
    assert app_clock.now().tzinfo is not None


# trace: NFR-OM-06, CMP-013
def test_test_states_cannot_be_set_in_production(settings):
    """NFR-OM-06：(1)時計 (2)決済模擬の障害 (3)注文確定途中の障害は、本番環境では設定できない。"""

    settings.MC_ENVIRONMENT = "production"
    settings.MC_TEST_HOOKS_ENABLED = True
    assert testhooks.enabled() is False
    with pytest.raises(RuntimeError):
        app_clock.set_now(datetime(2027, 1, 1, tzinfo=JST))
    with pytest.raises(RuntimeError):
        testhooks.set_payment_fault("connection_error")
    with pytest.raises(RuntimeError):
        testhooks.set_fail_point("order_place_after_stock")
    assert testhooks.get_payment_fault().mode is None
    testhooks.fail_point("order_place_after_stock")  # 無効環境では何もしない


# trace: NFR-OM-06, CMP-013
def test_test_hooks_validate_modes_and_fail_points():
    with pytest.raises(ValueError):
        testhooks.set_payment_fault("unknown")
    with pytest.raises(ValueError):
        testhooks.set_payment_fault("delay", -1)
    with pytest.raises(ValueError):
        testhooks.set_fail_point("no_such_point")
    testhooks.set_payment_fault("delay", 0.5)
    assert testhooks.get_payment_fault() == testhooks.PaymentFault("delay", 0.5)
    testhooks.set_fail_point("order_place_after_stock")
    with pytest.raises(testhooks.InjectedFault):
        testhooks.fail_point("order_place_after_stock")
    testhooks.set_fail_point("order_place_after_stock", active=False)
    testhooks.fail_point("order_place_after_stock")
    testhooks.reset()
    assert testhooks.get_payment_fault() == testhooks.PaymentFault()


# trace: FR-060, CMP-013
def test_reset_registry_matches_all_business_tables_and_fixed_order():
    """FR-060 手順9：監査ログ以外の全データ＋画面セッションを、a
    ccounts_user を先頭にロックし子→親の固定順で削除する。"""

    from operations.seed_loader import expected_reset_labels

    assert reset.registered_labels() == expected_reset_labels()
    assert "accounts.auditlog" not in reset.registered_labels()
    assert [model._meta.db_table for model in reset.deletion_order()] == [
        "web_formsubmission", "django_session", "accounts_apitoken", "orders_orderstatushistory",
        "orders_paymentrecord", "orders_shippingaddress", "orders_orderitem", "orders_order", "cart_cartitem",
        "cart_cart", "catalog_productcategory", "catalog_sku", "catalog_coupon", "catalog_product",
        "catalog_category", "catalog_supplier", "accounts_user",
    ]
    lock = [model._meta.db_table for model in reset.lock_order()]
    assert lock[0] == "accounts_user" and sorted(lock) == sorted(m._meta.db_table for m in reset.deletion_order())


# trace: FR-060, CMP-013
def test_reset_registry_rejects_duplicate_order():
    from accounts.models import AuditLog

    with pytest.raises(ValueError):
        reset.register(10, AuditLog)
    assert "accounts.auditlog" not in reset.registered_labels()


# trace: FR-060, FR-011, CMP-013, IF-029
@pytest.mark.django_db(transaction=True)
def test_read_snapshot_is_repeatable_read_and_read_only():
    """FR-060 6.26.9：照会は1つのスナップショット（REPEATABLE READ・READ ONLY）で行い、途中の状態を返さない。"""

    from django.db import DatabaseError, connection

    from catalog.models import Supplier
    from core.db import read_snapshot

    with read_snapshot():
        with connection.cursor() as cursor:
            cursor.execute("SHOW transaction_isolation")
            isolation = cursor.fetchone()[0]
            cursor.execute("SHOW transaction_read_only")
            read_only = cursor.fetchone()[0]
        assert (isolation, read_only) == ("repeatable read", "on")
        with pytest.raises(DatabaseError):
            Supplier.objects.create(code="SUP-X", name="x")
    assert current_request_id() is None
