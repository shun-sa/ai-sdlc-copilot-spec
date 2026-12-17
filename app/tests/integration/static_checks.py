# trace: NFR-AV-01, NFR-EN-01, NFR-EN-02, NFR-EN-03, NFR-EN-04, NFR-EN-05, NFR-EN-07, NFR-EN-08, NFR-EN-09, NFR-EN-11
# trace: NFR-EN-12, NFR-LG-01, NFR-LG-04, NFR-LG-05, NFR-MG-01, NFR-OM-06, NFR-OM-17, NFR-OM-19, NFR-PF-16, NFR-PF-17
# trace: NFR-SC-01, NFR-SC-06, NFR-SC-07, NFR-SC-08, NFR-SC-11, NFR-SC-15, NFR-SC-16, NFR-SC-23, NFR-SC-25, NFR-SC-26
# trace: DES-001, DES-002, DES-009, DES-010
"""結合試験の静的品質・静的セキュリティ検査（実施対象 STATIC_QUALITY／STATIC_SECURITY のケースの実検査コマンド）。

使い方: python tests/integration/static_checks.py <要件ID>（作業ディレクトリは app）。
要件の検証方法（構成・設定レビュー、静的解析・コードレビュー、依存ライブラリの脆弱性照合）を実ファイルに対して
機械的に判定し、違反があれば内容を出力して終了コード1を返す。秘密値は出力しない。
"""

from __future__ import annotations

import ast
import importlib.metadata
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
ROOT = APP.parent
PRODUCT_DIRS = ("accounts", "api", "cart", "catalog", "config", "core", "operations", "orders", "payments", "pricing",
                "web")


# trace: DES-010
def product_files(suffixes=(".py",)):
    for name in PRODUCT_DIRS:
        for path in sorted((APP / name).rglob("*")):
            if path.is_file() and path.suffix in suffixes and "__pycache__" not in path.parts:
                yield path


# trace: DES-010
def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# trace: DES-010
def requirement(condition: bool, message: str, problems: list[str]) -> None:
    if not condition:
        problems.append(message)


# trace: NFR-AV-01, DES-001
def check_nfr_av_01(problems):
    compose = text(ROOT / "compose.yaml")
    services = re.findall(r"^  ([a-z0-9_-]+):\s*$", re.split(r"^volumes:", compose, flags=re.M)[0], re.M)
    requirement(services == ["db", "app"], f"compose services must be db and app only: {services}", problems)
    for path in product_files((".py", ".yaml", ".yml", ".sh")):
        body = text(path)
        for marker in ("crontab", "schedule.every", "BackgroundScheduler", "celery", "maintenance_mode"):
            requirement(marker not in body, f"scheduled/stop-requiring job marker {marker} in {path.name}", problems)
    requirement("restart: unless-stopped" in compose, "services must restart without planned stop", problems)


# trace: NFR-EN-01, DES-002
def check_nfr_en_01(problems):
    requirement(re.search(r"^FROM python:3\.12-slim$", text(APP / "Dockerfile"), re.M) is not None,
                "app image must use Python 3.12", problems)
    requirement('requires-python = ">=3.12,<3.13"' in text(APP / "pyproject.toml"), "pyproject must pin 3.12",
                problems)


# trace: NFR-EN-02, DES-002
def check_nfr_en_02(problems):
    requirement(re.search(r"^\s+image: postgres:16\s*$", text(ROOT / "compose.yaml"), re.M) is not None,
                "db must be PostgreSQL 16", problems)
    requirement("django.db.backends.postgresql" in text(APP / "config" / "settings_base.py"),
                "Django must use the PostgreSQL backend", problems)


# trace: NFR-EN-03, DES-001
def check_nfr_en_03(problems):
    requirement((APP / "Dockerfile").is_file() and (ROOT / "compose.yaml").is_file(), "container definitions", problems)
    deps = (text(APP / "requirements.txt")).lower()
    for vendor in ("boto", "google-cloud", "azure", "aws"):
        requirement(vendor not in deps, f"provider-specific dependency {vendor}", problems)
    for path in product_files():
        body = text(path)
        requirement("boto3" not in body and "google.cloud" not in body, f"provider API in {path.name}", problems)


# trace: NFR-EN-04, DES-009
def check_nfr_en_04(problems):
    settings = text(APP / "config" / "settings_base.py")
    for setting in ('"TIME_ZONE": "Asia/Tokyo"', '"USE_TZ": True', '"client_encoding": "UTF8"',
                    '"LANGUAGE_CODE": "ja"'):
        requirement(setting in settings, f"setting missing: {setting}", problems)
    compose = text(ROOT / "compose.yaml")
    requirement("--encoding=UTF8" in compose and "TZ: Asia/Tokyo" in compose, "DB/app TZ and UTF8", problems)
    requirement("TZ=Asia/Tokyo" in text(APP / "Dockerfile") and "LANG=C.UTF-8" in text(APP / "Dockerfile"),
                "image TZ/LANG", problems)


# trace: NFR-EN-05, DES-001
def check_nfr_en_05(problems):
    pattern = re.compile(r"""(?:src|href|action|url\()\s*=?\s*["']?\s*(?:https?:)?//""", re.I)
    for path in product_files((".html", ".css", ".js")):
        for number, line in enumerate(text(path).splitlines(), 1):
            requirement(not pattern.search(line), f"external URL reference {path.name}:{number}", problems)
    for path in product_files((".py",)):
        body = text(path)
        for marker in ("urllib.request", "requests.", "http.client", "socket.create_connection"):
            requirement(marker not in body, f"network client {marker} in {path.name}", problems)


# trace: NFR-EN-07, DES-001
def check_nfr_en_07(problems):
    for path in product_files():
        body = text(path)
        for marker in ("os.system(", "subprocess.", "C:\\\\", "winreg", "/proc/", "fcntl", "msvcrt"):
            requirement(marker not in body, f"OS-specific code {marker!r} in {path.relative_to(APP)}", problems)


# trace: NFR-EN-08, DES-001
def check_nfr_en_08(problems):
    docker = text(APP / "Dockerfile")
    requirement("gunicorn config.wsgi:application" in docker and "runserver" not in docker,
                "gunicorn must serve production; runserver forbidden", problems)
    requirement(re.search(r"^gunicorn==", text(APP / "requirements.txt"), re.M) is not None, "gunicorn pinned",
                problems)
    requirement("runserver" not in text(ROOT / "compose.yaml"), "compose must not use runserver", problems)


# trace: NFR-EN-09, DES-002
def check_nfr_en_09(problems):
    requirement(re.search(r"^Django==5\.2\.\d+$", text(APP / "requirements.txt"), re.M) is not None,
                "Django 5.2 must be pinned", problems)
    for name in ("package.json", "webpack.config.js", "vite.config.js", "tsconfig.json"):
        requirement(not list(ROOT.glob(f"**/{name}")) or all(".venv" in str(p) for p in ROOT.glob(f"**/{name}")),
                    f"frontend build file {name}", problems)
    for path in product_files((".html", ".js")):
        body = text(path).lower()
        for marker in ("react", "vue", "angular", "svelte", "import "):
            requirement(marker not in body, f"SPA marker {marker} in {path.name}", problems)


# trace: NFR-EN-12, DES-002
def check_nfr_en_12(problems):
    for name in ("requirements.txt", "requirements-test.txt"):
        for line in text(APP / name).splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]+\])?==([^\s#]+)$", line)
            requirement(match is not None, f"unpinned dependency {line}", problems)
            if match:
                metadata = importlib.metadata.metadata(match.group(1))
                licence = metadata.get("License-Expression") or metadata.get("License") or " ".join(
                    value for value in metadata.get_all("Classifier") or [] if value.startswith("License"))
                requirement(bool(licence and licence.strip()), f"license unknown for {match.group(1)}", problems)
                requirement(importlib.metadata.version(match.group(1)) == match.group(2),
                            f"installed version differs for {match.group(1)}", problems)


# trace: NFR-LG-01, DES-009
def check_nfr_lg_01(problems):
    settings = text(APP / "config" / "settings_base.py")
    for setting in ('"SESSION_COOKIE_HTTPONLY": True', '"CSRF_COOKIE_HTTPONLY": True',
                    '"PASSWORD_HASHERS": ["django.contrib.auth.hashers.PBKDF2PasswordHasher"]'):
        requirement(setting in settings, f"personal-data protection setting missing: {setting}", problems)
    allowed = text(APP / "core" / "logging.py").split("ALLOWED_FIELDS", 1)[1].split("}", 1)[0]
    for field in ("email", "name", "address", "phone", "password", "token"):
        requirement(f'"{field}' not in allowed, f"log allowlist exposes {field}", problems)


# trace: NFR-LG-04, DES-009
def check_nfr_lg_04(problems):
    urls = text(APP / "web" / "urls.py") + text(APP / "api" / "urls.py") + text(APP / "config" / "urls.py")
    for marker in ("tokusho", "legal", "law", "privacy", "terms", "特定商取引"):
        requirement(marker not in urls.lower(), f"legal notice page implemented: {marker}", problems)
    scope = text(ROOT / "docs" / "requirements" / "non_functional_requirements.md")
    requirement("NFR-LG-04" in scope and "本システムの対象外" in scope, "scope statement missing", problems)


# trace: NFR-LG-05, DES-009
def check_nfr_lg_05(problems):
    for path in product_files((".py", ".html")):
        body = text(path).lower()
        for marker in ("card_number", "cardnumber", "card_no", "cvv", "cvc", "credit_card", "creditcard",
                       "security_code", "card_expiry", "card_holder"):
            requirement(marker not in body, f"card information field {marker} in {path.relative_to(APP)}", problems)


# trace: NFR-MG-01, DES-009
def check_nfr_mg_01(problems):
    document = json.loads(text(APP / "seed" / "initial_data.json"))
    requirement(set(document) <= {"users", "suppliers", "categories", "products", "skus", "coupons"},
                f"initial data contains transactional keys: {sorted(document)}", problems)
    loader = text(APP / "operations" / "seed_loader.py")
    for model in ("Order.objects.create", "Cart.objects.create", "PaymentRecord.objects.create",
                  "OrderStatusHistory.objects.create"):
        requirement(model not in loader, f"loader creates {model}", problems)


# trace: NFR-OM-06, DES-009
def check_nfr_om_06(problems):
    env = text(APP / "core" / "envconfig.py")
    requirement("MC_TEST_HOOKS_ENABLED=true is not allowed in production" in env, "hooks forbidden in prod", problems)
    for name in ("clock.py", "testhooks.py"):
        body = text(APP / "core" / name)
        requirement('"production"' in body and "MC_TEST_HOOKS_ENABLED" in body, f"{name} must guard production",
                    problems)
    requirement("set_now" in text(APP / "core" / "clock.py") and "_hooks_enabled()" in text(APP / "core" / "clock.py"),
                "clock override must be guarded", problems)


# trace: NFR-OM-17, DES-009
def check_nfr_om_17(problems):
    example = text(ROOT / ".env.example")
    used = set(re.findall(r'_(?:text|flag|required)\(environ, "([A-Z_]+)"', text(APP / "core" / "envconfig.py")))
    declared = dict(re.findall(r"^([A-Z_]+)=(.*)$", example, re.M))
    requirement(used <= set(declared), f"env vars missing from .env.example: {sorted(used - set(declared))}",
                problems)
    for key in ("DJANGO_SECRET_KEY", "POSTGRES_PASSWORD"):
        requirement(declared.get(key, "x") == "", f"{key} example must be empty (no secret value)", problems)
    requirement(".env" in text(ROOT / ".gitignore").split(), ".env must be git-ignored", problems)


# trace: NFR-OM-19, DES-009
def check_nfr_om_19(problems):
    readme = text(ROOT / "README.md")
    for step in ("copy .env.example .env", "docker compose build", "docker compose up -d",
                 "python manage.py load_initial_data seed/initial_data.json", "docker compose down"):
        requirement(step in readme, f"setup step missing in README: {step}", problems)


# trace: NFR-PF-16, DES-009
def check_nfr_pf_16(problems):
    settings = text(APP / "config" / "settings_base.py")
    requirement('"SESSION_ENGINE": "django.contrib.sessions.backends.db"' in settings, "sessions must be in DB",
                problems)
    requirement("locmem" not in settings.lower() and "filebased" not in settings.lower(), "no local state", problems)
    gunicorn = text(APP / "config" / "gunicorn.py")
    requirement("GUNICORN_WORKERS" in gunicorn and "GUNICORN_THREADS" in gunicorn, "workers via env", problems)


# trace: NFR-PF-17, DES-009
def check_nfr_pf_17(problems):
    requirement("PAYMENT_GATEWAY_CLASS" in text(APP / "payments" / "gateway.py"), "gateway resolved by setting",
                problems)
    for name in ("orders", "cart", "pricing", "catalog"):
        for path in (APP / name).rglob("*.py"):
            body = text(path)
            requirement("payments.mock" not in body and "MockPaymentGateway" not in body,
                        f"{path.relative_to(APP)} depends on the mock gateway", problems)


# trace: NFR-SC-01, DES-009
def check_nfr_sc_01(problems):
    for path in product_files():
        tree = ast.parse(text(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "password":
                source = ast.unparse(node.value)
                requirement(any(word in source for word in ("make_password", "hash", "password_hash", "encoded")),
                            f"password stored without hashing in {path.relative_to(APP)}: {source}", problems)
    requirement("make_password" in text(APP / "operations" / "seed_loader.py"), "seed passwords must be hashed",
                problems)


# trace: NFR-SC-06, DES-009
def check_nfr_sc_06(problems):
    allowed = text(APP / "core" / "logging.py").split("ALLOWED_FIELDS", 1)[1].split("}", 1)[0]
    for field in ("email", "name", "address", "phone", "password", "token", "query", "cookie", "body"):
        requirement(f'"{field}' not in allowed, f"log allowlist includes {field}", problems)
    for path in product_files():
        requirement("print(" not in text(path), f"print() bypasses the log allowlist in {path.name}", problems)


# trace: NFR-SC-07, DES-009
def check_nfr_sc_07(problems):
    env = ROOT / ".env"
    secrets = []
    if env.is_file():
        for key, value in re.findall(r"^([A-Z_]+)=(.*)$", text(env), re.M):
            if any(word in key for word in ("SECRET", "PASSWORD", "KEY")) and len(value.strip()) >= 8:
                secrets.append(value.strip())
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True,
                           check=True).stdout.decode("utf-8").splitlines()
    for name in files:
        path = ROOT / name
        if not path.is_file() or path.stat().st_size > 5_000_000:
            continue
        data = path.read_bytes()
        for value in secrets:
            requirement(value.encode("utf-8") not in data, f"secret value committed in {name}", problems)
    requirement(".env" in text(ROOT / ".gitignore").split(), ".env must be ignored", problems)


# trace: NFR-SC-08, DES-009
def check_nfr_sc_08(problems):
    tokens = text(APP / "accounts" / "tokens.py")
    requirement("secrets.token_urlsafe(32)" in tokens, "API token must have 256-bit randomness", problems)
    requirement("SESSION_ENGINE" in text(APP / "config" / "settings_base.py"), "Django session keys", problems)
    for path in product_files():
        requirement("import random" not in text(path) and "random.random" not in text(path),
                    f"non-cryptographic RNG in {path.name}", problems)


# trace: NFR-SC-11, DES-002
def check_nfr_sc_11(problems):
    queries, names = [], []
    for name in ("requirements.txt",):
        for line in text(APP / name).splitlines():
            match = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]+\])?==([^\s#]+)$", line.strip())
            if match:
                names.append(f"{match.group(1)}=={match.group(2)}")
                queries.append({"package": {"name": match.group(1), "ecosystem": "PyPI"}, "version": match.group(2)})
    body = json.dumps({"queries": queries}).encode()
    request = urllib.request.Request("https://api.osv.dev/v1/querybatch", data=body,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        results = json.loads(response.read())["results"]
    for name, result in zip(names, results, strict=True):
        for vuln in result.get("vulns", []):
            with urllib.request.urlopen(f"https://api.osv.dev/v1/vulns/{vuln['id']}", timeout=60) as response:
                detail = json.loads(response.read())
            severity = str((detail.get("database_specific") or {}).get("severity", "")).upper()
            requirement(severity not in ("HIGH", "CRITICAL"), f"{name}: {vuln['id']} severity {severity}", problems)
    print(f"checked {len(names)} pinned product dependencies against OSV")


# trace: NFR-SC-15, DES-009
def check_nfr_sc_15(problems):
    urls = text(APP / "web" / "urls.py") + text(APP / "api" / "urls.py") + text(APP / "config" / "urls.py")
    requirement("load_initial_data" not in urls and "seed" not in urls.lower(), "initial data load exposed", problems)
    for path in product_files():
        if path.parts[-3:-1] == ("management", "commands") or path.name == "seed_loader.py":
            continue
        body = text(path)
        requirement("seed_loader" not in body and "call_command" not in body,
                    f"initial data load reachable from {path.relative_to(APP)}", problems)
    register = text(APP / "accounts" / "services.py")
    requirement('data.get("role")' not in register and "data['role']" not in register,
                "registration must not read a role field", problems)


# trace: NFR-SC-23, DES-009
def check_nfr_sc_23(problems):
    for path in product_files():
        body = text(path)
        for model in ("AuditLog", "OrderStatusHistory"):
            for verb in (".update(", ".delete(", ".save("):
                pattern = re.compile(model + r"\.objects[^\n]*" + re.escape(verb))
                if pattern.search(body):
                    allowed = path.name in ("seed_loader.py", "reset.py") and model == "OrderStatusHistory"
                    requirement(allowed, f"{model}{verb} in {path.relative_to(APP)}", problems)
    for migration, table in (("accounts/migrations/0002_auditlog_no_update.py", "accounts_auditlog"),
                             ("orders/migrations/0002_order_number_seq_history_no_update.py",
                              "orders_orderstatushistory")):
        requirement(f"BEFORE UPDATE ON {table}" in text(APP / migration), f"update trigger for {table}", problems)


# trace: NFR-SC-25, NFR-SC-16, DES-009
def check_nfr_sc_25(problems):
    document = json.loads(text(APP / "seed" / "initial_data.json"))
    admins = [user for user in document["users"] if user["role"] == "admin"]
    passwords = [user["password"] for user in admins]
    requirement(len(set(passwords)) == len(passwords) and len(admins) >= 2, "admin passwords must differ", problems)
    for user in document["users"]:
        password = user["password"]
        requirement(8 <= len(password) <= 64 and re.search(r"[A-Za-z]", password) and re.search(r"\d", password)
                    and password.lower() != user["email"].lower(), f"weak seed password for row {user['role']}",
                    problems)
        requirement(user["email"].endswith(("@example.com", "@example.jp")), "seed e-mail must be fictitious",
                    problems)
    readme = text(ROOT / "README.md")
    requirement("本番" in readme and "流用" in readme, "README must forbid reuse of bundled seed in production",
                problems)


# trace: NFR-SC-26, DES-001
def check_nfr_sc_26(problems):
    compose = text(ROOT / "compose.yaml")
    db = compose.split("  app:", 1)[0]
    requirement('"127.0.0.1:5432:5432"' in db, "db port must bind to loopback only", problems)
    requirement(compose.count("ports:") == 2, "only app and db publish ports", problems)
    requirement("DJANGO_ALLOW_ASYNC_UNSAFE" not in compose + text(APP / "Dockerfile") + text(ROOT / ".env.example")
                + text(APP / "config" / "settings.py"), "test-only async flag in product configuration", problems)


CHECKS = {name.replace("check_", "").upper().replace("_", "-"): function
          for name, function in dict(globals()).items() if name.startswith("check_nfr_")}


# trace: DES-010
def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        print("usage: static_checks.py " + "|".join(sorted(CHECKS)))
        return 2
    problems: list[str] = []
    CHECKS[sys.argv[1]](problems)
    for problem in problems:
        print("VIOLATION: " + problem)
    print(f"{sys.argv[1]}: {'FAIL' if problems else 'PASS'} ({len(problems)} violations)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
