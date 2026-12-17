# trace: NFR-OM-06, NFR-US-06, DES-010
"""結合試験用の隔離ランタイム Adapter（共通試験基盤の prepare / preflight。integration role）。

prepare  : 結合試験専用の使い捨て試験用DB（test_<POSTGRES_DB>_integration）と、起動試験用の使い捨て compose
           プロジェクト（mc-it-om05）の残骸を破棄し、利用中DB・単体試験DBと分離する。
preflight: Python・依存の版、DBの接続・版・文字コード・隔離、試験用設定、Windows 11、Chrome/Edge の channel 起動、
           Docker の利用可否を実測して .test-private/preflight/integration.json へ記録する。

業務ケース・期待値は持たない。秘密値は出力しない。
"""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
APP = ROOT / "app"
PREFLIGHT = ROOT / ".test-private" / "preflight" / "integration.json"
SUFFIX = "integration"
OM05_PROJECT = "mc-it-om05"


# trace: DES-010
def _pins() -> dict[str, str]:
    pins: dict[str, str] = {}
    for name in ("requirements.txt", "requirements-test.txt"):
        for line in (APP / name).read_text(encoding="utf-8").splitlines():
            match = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?==([^\s#]+)", line.strip())
            if match:
                pins[match.group(1).lower()] = match.group(2)
    return pins


# trace: DES-010
def _db_params() -> dict:
    required = ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD", "DB_HOST", "DB_PORT")
    missing = [key for key in required if not (os.environ.get(key) or "").strip()]
    if missing:
        raise SystemExit("Missing isolated DB settings: " + ", ".join(missing))
    return {"dbname": "postgres", "user": os.environ["POSTGRES_USER"], "password": os.environ["POSTGRES_PASSWORD"],
            "host": os.environ["DB_HOST"], "port": int(os.environ["DB_PORT"]), "connect_timeout": 10}


# trace: DES-010
def _test_db_name() -> str:
    return f"test_{os.environ['POSTGRES_DB']}_{SUFFIX}"


# trace: DES-010
def prepare() -> None:
    import psycopg
    from psycopg import sql

    name = _test_db_name()
    if name == os.environ["POSTGRES_DB"]:
        raise SystemExit("Integration test database must differ from the application database")
    with psycopg.connect(**_db_params(), autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", [name]).fetchone()
        if exists:
            conn.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s "
                         "AND pid <> pg_backend_pid()", [name])
            conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
    subprocess.run(["docker", "compose", "-p", OM05_PROJECT, "-f", str(ROOT / "compose.yaml"), "down", "-v",
                    "--remove-orphans"], cwd=ROOT, capture_output=True, timeout=300)
    print("prepared: integration test database and disposable compose project are absent")


# trace: DES-010
def preflight() -> None:
    import psycopg

    checks: list[dict] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        if not condition:
            raise SystemExit(f"Preflight check failed: {name} {detail}")
        checks.append({"name": name, "result": "PASS"})

    run_id = os.environ.get("SDLC_RUN_ID", "")
    kind = os.environ.get("SDLC_TEST_KIND", "")
    check("run_identity", bool(run_id) and kind == "integration", f"run={run_id!r} kind={kind!r}")
    check("python_3_12", sys.version_info[:2] == (3, 12), sys.version)
    pins = _pins()
    observed = {}
    for package in ("django", "djangorestframework", "psycopg", "pytest", "pytest-django", "playwright", "tzdata"):
        version = importlib.metadata.version(package)
        observed[package] = version
        check(f"pinned_{package}", pins.get(package) == version, f"{version} != {pins.get(package)}")

    params = _db_params()
    test_db = _test_db_name()
    check("test_db_isolated", test_db != os.environ["POSTGRES_DB"] and test_db.endswith("_integration"))
    with psycopg.connect(**params, autocommit=True) as conn:
        version_num = int(conn.execute("SHOW server_version_num").fetchone()[0])
        encoding = conn.execute("SHOW server_encoding").fetchone()[0]
        can_create = conn.execute("SELECT rolcreatedb OR rolsuper FROM pg_roles WHERE rolname = current_user"
                                  ).fetchone()[0]
        leftover = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", [test_db]).fetchone()
    check("postgresql_16", 160000 <= version_num < 170000, str(version_num))
    check("db_encoding_utf8", encoding.upper() in ("UTF8", "UTF-8"), encoding)
    check("db_role_can_create_disposable_db", bool(can_create))
    check("disposable_db_absent_before_run", leftover is None)
    check("db_host_loopback", params["host"] in ("127.0.0.1", "localhost", "::1"), params["host"])

    sys.path.insert(0, str(APP))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings_test")
    check("settings_module_test", os.environ["DJANGO_SETTINGS_MODULE"] == "config.settings_test")
    settings_test = importlib.import_module("config.settings_test")
    check("settings_environment_test", settings_test.MC_ENVIRONMENT == "test")
    check("settings_test_hooks_enabled", settings_test.MC_TEST_HOOKS_ENABLED is True)
    check("settings_time_zone_jst", settings_test.TIME_ZONE == "Asia/Tokyo" and settings_test.USE_TZ is True)
    check("payment_gateway_is_mock", settings_test.PAYMENT_GATEWAY_CLASS == "payments.mock.MockPaymentGateway")
    check("async_unsafe_only_in_test_process", os.environ.get("DJANGO_ALLOW_ASYNC_UNSAFE") == "true")

    windows = sys.platform == "win32" and sys.getwindowsversion().build >= 22000
    check("windows_11_host", windows, platform.platform())
    browsers = {}
    from playwright.sync_api import sync_playwright

    with sync_playwright() as runtime:
        for channel in ("chrome", "msedge"):
            instance = runtime.chromium.launch(channel=channel, headless=True)
            try:
                page = instance.new_page(viewport={"width": 1280, "height": 720})
                page.set_content("<html lang='ja'><title>preflight</title></html>")
                check(f"browser_{channel}_renders", page.title() == "preflight")
                browsers[channel] = instance.version.split(".")[0]
            finally:
                instance.close()
    docker = subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"], capture_output=True, timeout=60)
    check("docker_engine_available", docker.returncode == 0 and bool(docker.stdout.strip()))
    compose = subprocess.run(["docker", "compose", "version", "--short"], capture_output=True, timeout=60)
    check("docker_compose_available", compose.returncode == 0)

    identity = {
        "python": platform.python_version(), "implementation": platform.python_implementation(),
        "packages": observed, "db_server_major": version_num // 10000, "db_encoding": encoding,
        "settings_module": "config.settings_test", "test_database": test_db,
        "os": "Windows 11" if windows else platform.platform(), "browser_major_versions": browsers,
        "docker_server": docker.stdout.decode("utf-8").strip().split(".")[0],
    }
    PREFLIGHT.parent.mkdir(parents=True, exist_ok=True)
    PREFLIGHT.write_text(json.dumps({"run_id": run_id, "kind": "integration", "status": "PASS", "checks": checks,
                                     "runtime_identity": identity}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"preflight: {len(checks)} checks PASS")


# trace: DES-010
def main() -> None:
    if len(sys.argv) != 3 or sys.argv[2] != "integration" or sys.argv[1] not in ("prepare", "preflight"):
        raise SystemExit("usage: integration_runtime.py prepare|preflight integration")
    if sys.argv[1] == "prepare":
        prepare()
    else:
        preflight()


if __name__ == "__main__":
    main()
