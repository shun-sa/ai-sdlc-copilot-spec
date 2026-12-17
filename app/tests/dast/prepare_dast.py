# trace: DES-010
"""動的診断（DAST）の実行環境を自動準備する Adapter（DES-010「テスト設計方針」の動的診断の実施方式）。

共通 Runner（.github/dynamic_security.py）が prepare_command として各検証の直前に実行する。次を行う。

1. 製品イメージ・製品 compose を変更せず、app ディレクトリから試験コード（tests 等）を除いた構築用の写しで
   診断用 app イメージを作る（試験側の中継・Adapter を製品イメージへ入れない。SR-ARC-DAST-001）。
2. 専用の --internal ネットワーク上に使い捨ての db・app（DEBUG=False、試験フック無効）とトークン中継
   （token_relay.py を読み取り専用でマウント）を起動する。各コンテナのマウントは0〜1個とし（復元サービスは
   .dast-private/state の1つ）、docker inspect の Mounts の並び順による配置の指紋の揺れを生じさせない。
3. 診断専用DBを定義（dast_fixture.json）の状態へ戻し、runtime・ZAP native 認証 context を .dast-private へ生成する。
4. 共通 worker と同じ順序で全 job の auth_probe・対象・seed を中継経由で事前確認し、PRG の遷移先と
   更新結果（DB の状態）を確認したうえで、診断データを定義の状態へ戻す。

安全条件：本番（MC_ENVIRONMENT=production）の環境変数では動かない。名前・ラベルで識別した診断専用の
Docker オブジェクトだけを操作し、ラベルのない同名オブジェクトがあれば拒否する。DB の初期化は app コンテナ内で
診断専用DB（mc_dast、host=db、MC_DAST_ISOLATED=1、verification、DEBUG・試験フック無効）であることを
確認できた場合だけ行う。秘密値・資格情報・context・生の要求は .dast-private（Git 管理外）にだけ置く。
準備・確認の失敗は TEST_ERROR または ENVIRONMENT_ERROR として終了コード 1 を返す（PASS にしない）。
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from fnmatch import fnmatch
from pathlib import Path
from urllib.parse import urlencode
from xml.sax.saxutils import escape

DAST_DIR = Path(__file__).resolve().parent
APP_DIR = DAST_DIR.parents[1]
ROOT = APP_DIR.parent
PRIVATE = ROOT / ".dast-private"
EVIDENCE = PRIVATE / "evidence"
STATE_DIR = PRIVATE / "state"
BASELINE = STATE_DIR / "baseline.json"
# 診断状態復元サービスの読取り専用マウントは .dast-private/state の1つだけにする（docker inspect の Mounts の並び順は
# 複数マウントで非決定的になり、共通Runnerの配置の指紋（inspect_deployment）が配置不変でも変わるため。ENV-IT-R14-01）。
# 復元サービスのソースと定義ファイルは、元のファイルと同じ内容の写しを state/restorer/ へ置いて同じマウントで渡す。
RESTORER_BUNDLE = STATE_DIR / "restorer"
STATE_MOUNT = "/state"
RESTORER_SCRIPT_IN_CONTAINER = f"{STATE_MOUNT}/restorer/state_restorer.py"
RESTORER_FIXTURE_IN_CONTAINER = f"{STATE_MOUNT}/restorer/dast_fixture.json"
BASELINE_IN_CONTAINER = f"{STATE_MOUNT}/baseline.json"
CATALOG = ROOT / "reports" / "requirements" / "dynamic-security-targets.json"
VERIFICATION = ROOT / "reports" / "integration-test" / "dynamic-security" / "verification.json"
FIXTURE = DAST_DIR / "dast_fixture.json"
NETWORK = "mc-dast-net"
STATE_NETWORK = "mc-dast-state-net"
DB_CONTAINER = "mc-dast-db"
APP_CONTAINER = "mc-dast-app"
RELAY_CONTAINER = "mc-dast-relay"
RESTORER_CONTAINER = "mc-dast-restorer"
CONTAINERS = [APP_CONTAINER, DB_CONTAINER, RELAY_CONTAINER, RESTORER_CONTAINER]
IMAGE_REPOSITORY = "mc-dast-app"
DB_IMAGE = "postgres:16"
LABEL_KEY = "mc.dast.diagnostic"
SPEC_LABEL = "mc.dast.spec"
APP_ORIGIN = "app:8000"
RELAY_ORIGIN = "relay:8080"
# 受付（待受けポート）と job の対応は固定する（DES-010 規則①。8081・8082 は状態の固定 S①〜S⑧を適用する）
JOB_ORIGINS = {
    "ANONYMOUS-SCREEN": RELAY_ORIGIN,
    "ADMIN-SCREEN": RELAY_ORIGIN,
    "BUYER-SCREEN": "relay:8081",
    "BUYER-API": "relay:8082",
    "ANONYMOUS-API": APP_ORIGIN,
    "ADMIN-API": APP_ORIGIN,
}
RELAY_COUNTS_FILE = "/tmp/dast-relay-counts.json"
CSRF_PLACEHOLDER = "DastCsrfPlaceholder" + "0" * 45
SUBMISSION_PLACEHOLDER = "0" * 32
EMPTY_BODY = r"\A\Z"
SITE = "｜MiniCommerce</title>"
ADAPTER_SOURCES = [
    "app/tests/dast/prepare_dast.py",
    "app/tests/dast/token_relay.py",
    "app/tests/dast/state_restorer.py",
    "app/tests/dast/dast_loader.py",
    "app/tests/dast/seed_verifier.py",
]
FIXTURE_SOURCES = ["app/tests/dast/dast_fixture.json"]
STAGE_EXCLUDED_DIRS = {"tests", "__pycache__", ".ruff_cache", ".pytest_cache", "staticfiles", "node_modules", ".venv"}
STAGE_EXCLUDED_FILES = ["*.pyc", ".coverage*", "coverage.json", "coverage.xml", "junit.xml"]
SEARCH_FROM = "2026-01-01"
SEARCH_TO = "2030-12-31"
# 共通 worker は1つの ZAP で job を順に実行し、ZAP は新しいセッションでも同じ context ID の利用者一覧を引き継ぐため、
# job ごとに異なる利用者IDを与えて本人の利用者を選ばせる（同じIDだと先の job の認証状態の利用者が選ばれる）。
CONTEXT_USER_IDS = {"BUYER-SCREEN": 11, "BUYER-API": 12, "ADMIN-SCREEN": 13, "ADMIN-API": 14}


# trace: DES-010
class PrepareError(Exception):
    """準備・事前確認の失敗（category は TEST_ERROR または ENVIRONMENT_ERROR）。"""

    # trace: DES-010
    def __init__(self, category: str, message: str):
        super().__init__(message)
        self.category = category


# ---------------------------------------------------------------- 安全条件・秘密値


# trace: DES-010
def guard_host() -> None:
    if os.environ.get("MC_ENVIRONMENT", "").strip().lower() == "production":
        raise PrepareError("ENVIRONMENT_ERROR", "Refused: production environment variables are set")
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8") if (ROOT / ".gitignore").is_file() else ""
    if ".dast-private/" not in gitignore.split():
        raise PrepareError("TEST_ERROR", "Refused: .dast-private/ must be excluded from Git")


# trace: DES-010
def load_secrets(fixture: dict) -> dict:
    """秘密値は初回だけ乱数で作り、以後は同じ値を使う（runtime・context を毎回同じ内容にする）。"""

    path = PRIVATE / "secrets.json"
    if path.is_file():
        value = json.loads(path.read_text(encoding="utf-8"))
    else:
        value = {
            "django_secret_key": secrets.token_urlsafe(50),
            "db_password": secrets.token_urlsafe(24),
            "passwords": {row["key"]: "Dast" + secrets.token_hex(8) + "a1" for row in fixture["users"]},
            "registration_password": "Reg" + secrets.token_hex(8) + "x9",
        }
        PRIVATE.mkdir(exist_ok=True)
        path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if set(value["passwords"]) != {row["key"] for row in fixture["users"]}:
        raise PrepareError("TEST_ERROR", "Private credentials do not match the fixture users")
    return value


# trace: DES-010
def write_private(name: str, text: str) -> None:
    """内容が変わった場合だけ書く（同じ定義から同じ内容を再現する）。"""

    path = PRIVATE / name
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


# trace: DES-010
def save_evidence(prefix: str, value: dict) -> str:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE / f"{prefix}-{time.strftime('%Y%m%dT%H%M%S')}-{uuid.uuid4().hex[:8]}.json"
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path.relative_to(ROOT).as_posix()


# ---------------------------------------------------------------- Docker


# trace: DES-010
def docker(*args: str, stdin: bytes | None = None, timeout: int = 300, check: bool = True):
    try:
        result = subprocess.run(["docker", *args], input=stdin, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise PrepareError("ENVIRONMENT_ERROR", f"docker {args[0]} could not run: {type(error).__name__}") from None
    if check and result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or [""]
        raise PrepareError("ENVIRONMENT_ERROR", f"docker {args[0]} failed: {detail[0][:300]}")
    return result


# trace: DES-010
def inspect(kind: str, name: str) -> dict | None:
    result = docker(kind, "inspect", name, check=False, timeout=60)
    if result.returncode:
        return None
    return json.loads(result.stdout)[0]


# trace: DES-010
def staged_files() -> list[Path]:
    files = []
    for path in sorted(APP_DIR.rglob("*")):
        relative = path.relative_to(APP_DIR)
        if not path.is_file() or any(part in STAGE_EXCLUDED_DIRS for part in relative.parts):
            continue
        if any(fnmatch(path.name, pattern) for pattern in STAGE_EXCLUDED_FILES):
            continue
        files.append(path)
    return files


# trace: DES-010
def build_image() -> tuple[str, str]:
    """試験コードを含めない構築用の写しから、製品の Dockerfile のまま診断用 app イメージを作る。"""

    files = staged_files()
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(APP_DIR).as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode("ascii") + b"\n")
    tag = f"{IMAGE_REPOSITORY}:{digest.hexdigest()[:16]}"
    if inspect("image", tag) is None:
        stage = Path(tempfile.mkdtemp(prefix="mc-dast-build-"))
        try:
            for path in files:
                target = stage / path.relative_to(APP_DIR)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
            docker("build", "--label", f"{LABEL_KEY}=1", "-t", tag, str(stage), timeout=1800)
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    image = inspect("image", tag)
    if image is None:
        raise PrepareError("ENVIRONMENT_ERROR", "Diagnostic app image was not built")
    return tag, image["Id"]


# trace: DES-010
def ensure_network(name: str = NETWORK) -> None:
    network = inspect("network", name)
    if network is not None:
        if network.get("Labels", {}).get(LABEL_KEY) != "1" or not network.get("Internal"):
            raise PrepareError("ENVIRONMENT_ERROR", "Refused: a non-diagnostic or external network uses the name")
        return
    docker("network", "create", "--internal", "--label", f"{LABEL_KEY}=1", name, timeout=60)


# trace: DES-010
def container_specs(app_image: str, db_image: str, secret: dict, fixture: dict) -> list[dict]:
    database = fixture["database"]
    db = {
        "name": DB_CONTAINER,
        "alias": "db",
        "image": db_image,
        "env": {
            "POSTGRES_DB": database["name"],
            "POSTGRES_USER": database["user"],
            "POSTGRES_PASSWORD": secret["db_password"],
            "POSTGRES_INITDB_ARGS": "--encoding=UTF8 --locale=C.UTF-8",
            "TZ": "Asia/Tokyo",
            "PGTZ": "Asia/Tokyo",
        },
        "mounts": ["type=tmpfs,destination=/var/lib/postgresql/data"],
        "entrypoint": None,
        "command": [],
        "network": NETWORK,
        "extra_networks": [STATE_NETWORK],
    }
    app = {
        "name": APP_CONTAINER,
        "alias": "app",
        "image": app_image,
        "env": app_environment(secret, fixture),
        "mounts": [],
        "entrypoint": None,
        "command": [],
        "network": NETWORK,
        "extra_networks": [],
    }
    state = fixture["state_fixation"]
    listeners = []
    for row in state["listeners"]:
        listeners += ["--listener", f"{row['port']}:{row['job']}:{row['mode']}"]
    relay = {
        "name": RELAY_CONTAINER,
        "alias": "relay",
        "image": app_image,
        "env": {},
        "mounts": [f"type=bind,source={DAST_DIR / 'token_relay.py'},target=/relay/token_relay.py,readonly"],
        "entrypoint": "python",
        "command": ["/relay/token_relay.py", "--listen", "0.0.0.0", *listeners, "--upstream", APP_ORIGIN,
                    "--restorer", f"restorer:{state['restorer_port']}",
                    "--lock-timeout-seconds", str(state["lock_timeout_seconds"]),
                    "--report-seconds", str(state["relay_report_seconds"]), "--counts-file", RELAY_COUNTS_FILE],
        "network": NETWORK,
        "extra_networks": [STATE_NETWORK],
    }
    return [db, app, relay]


# trace: DES-010
def app_environment(secret: dict, fixture: dict) -> dict:
    database = fixture["database"]
    return {
        "DJANGO_SECRET_KEY": secret["django_secret_key"],
        "DJANGO_ALLOWED_HOSTS": "app,relay",
        "DJANGO_DEBUG": "false",
        "POSTGRES_DB": database["name"],
        "POSTGRES_USER": database["user"],
        "POSTGRES_PASSWORD": secret["db_password"],
        "DB_HOST": database["host"],
        "DB_PORT": "5432",
        "MC_ENVIRONMENT": "verification",
        "MC_TEST_HOOKS_ENABLED": "false",
        "MC_SECURE_COOKIES": "false",
        "GUNICORN_WORKERS": "4",
        "GUNICORN_THREADS": "8",
        "PAYMENT_GATEWAY_CLASS": "payments.mock.MockPaymentGateway",
        "TZ": "Asia/Tokyo",
        "MC_DAST_ISOLATED": "1",
    }


# trace: DES-010
def restorer_spec(app_image: str, secret: dict, fixture: dict) -> dict:
    """診断状態復元サービス（S⑥）：状態ネットワークだけに参加し、基準スナップショットを読取り専用でマウントする。

    マウントは .dast-private/state（基準スナップショットと、復元サービスのソース・定義ファイルの同一内容の写し）の
    1つだけとする（docker inspect の Mounts の並び順を決定的にし、配置の指紋を配置不変で一定にする）。"""

    port = fixture["state_fixation"]["restorer_port"]
    return {
        "name": RESTORER_CONTAINER,
        "alias": "restorer",
        "image": app_image,
        "env": app_environment(secret, fixture),
        "mounts": [f"type=bind,source={STATE_DIR},target={STATE_MOUNT},readonly"],
        "entrypoint": "python",
        "command": [RESTORER_SCRIPT_IN_CONTAINER, "serve", "--listen", "0.0.0.0", "--port", str(port),
                    "--baseline", BASELINE_IN_CONTAINER, "--fixture", RESTORER_FIXTURE_IN_CONTAINER],
        "network": STATE_NETWORK,
        "extra_networks": [],
    }


# trace: DES-010
def stage_restorer_bundle() -> dict:
    """復元サービスのソースと定義ファイルを、元と同じバイト列の写しとして .dast-private/state/restorer/ へ置く。

    内容が同じなら書き換えない（共通Runnerの入力 hash を安定させる）。
    写しの sha256 が元と一致しない場合は起動しない。"""

    RESTORER_BUNDLE.mkdir(parents=True, exist_ok=True)
    staged = {}
    for source in (DAST_DIR / "state_restorer.py", FIXTURE):
        target = RESTORER_BUNDLE / source.name
        data = source.read_bytes()
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
        if file_sha256(target) != hashlib.sha256(data).hexdigest():
            raise PrepareError("TEST_ERROR", f"Restorer bundle copy differs from source: {source.name}")
        staged[source.name] = file_sha256(target)
    unexpected = sorted(p.name for p in RESTORER_BUNDLE.iterdir() if p.name not in staged)
    if unexpected:
        raise PrepareError("TEST_ERROR", "Unexpected files in the restorer bundle: " + ", ".join(unexpected))
    return staged


# trace: DES-010
def spec_hash(spec: dict) -> str:
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode("utf-8")).hexdigest()[:32]


# trace: DES-010
def run_container(spec: dict) -> None:
    existing = inspect("container", spec["name"])
    if existing is not None:
        if existing["Config"].get("Labels", {}).get(LABEL_KEY) != "1":
            raise PrepareError("ENVIRONMENT_ERROR", f"Refused: non-diagnostic container named {spec['name']}")
        docker("rm", "-f", spec["name"], timeout=120)
    env_dir = Path(tempfile.mkdtemp(prefix="mc-dast-env-"))
    try:
        env_file = env_dir / "env"
        env_file.write_text("".join(f"{key}={value}\n" for key, value in spec["env"].items()), encoding="utf-8")
        args = ["run", "-d", "--name", spec["name"], "--network", spec["network"], "--network-alias", spec["alias"],
                "--label", f"{LABEL_KEY}=1", "--label", f"{SPEC_LABEL}={spec_hash(spec)}",
                "--env-file", str(env_file)]
        for mount in spec["mounts"]:
            args += ["--mount", mount]
        if spec["entrypoint"]:
            args += ["--entrypoint", spec["entrypoint"]]
        docker(*args, spec["image"], *spec["command"], timeout=300)
        for network in spec["extra_networks"]:
            docker("network", "connect", "--alias", spec["alias"], network, spec["name"], timeout=60)
    finally:
        shutil.rmtree(env_dir, ignore_errors=True)


# trace: DES-010
def wait_until(description: str, probe, seconds: int) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if probe():
            return
        time.sleep(2)
    raise PrepareError("ENVIRONMENT_ERROR", f"{description} did not become ready")


# trace: DES-010
def http_ready(container: str, port: int, host: str) -> bool:
    code = (
        "import sys,urllib.request\n"
        f"r=urllib.request.Request('http://127.0.0.1:{port}/',headers={{'Host':'{host}'}})\n"
        "sys.exit(0 if urllib.request.urlopen(r,timeout=10).status==200 else 1)\n"
    )
    return docker("exec", container, "python", "-c", code, check=False, timeout=60).returncode == 0


# trace: DES-010
def ensure_containers(app_image: str, secret: dict, fixture: dict) -> None:
    db_image = inspect("image", DB_IMAGE)
    if db_image is None:
        raise PrepareError("ENVIRONMENT_ERROR", "Local postgres:16 image is required (offline environment)")
    specs = container_specs(app_image, db_image["Id"], secret, fixture)
    current = {}
    for spec in specs:
        existing = inspect("container", spec["name"])
        current[spec["name"]] = (
            existing is not None
            and existing["Config"].get("Labels", {}).get(SPEC_LABEL) == spec_hash(spec)
            and existing["State"].get("Running")
        )
    recreate_all = not current[DB_CONTAINER] or not current[APP_CONTAINER]
    database = fixture["database"]

    # trace: DES-010
    def db_ready() -> bool:
        return docker("exec", DB_CONTAINER, "pg_isready", "-U", database["user"], "-d", database["name"],
                      check=False, timeout=30).returncode == 0

    for spec in specs:
        if recreate_all or not current[spec["name"]]:
            run_container(spec)
            if spec["name"] == DB_CONTAINER:
                wait_until("diagnostic db", db_ready, 120)
        elif spec["name"] == RELAY_CONTAINER:
            # 前回の診断で設定された失敗ラッチ・件数は中継の再起動でだけ初期化する（S⑦。再起動は準備だけが行う）
            docker("restart", RELAY_CONTAINER, timeout=120)
    wait_until("diagnostic app", lambda: http_ready(APP_CONTAINER, 8000, APP_ORIGIN), 240)
    wait_until("token relay", relay_ready, 120)


# trace: DES-010
def log_lines(container: str, marker: str) -> list[dict]:
    """コンテナの標準出力から指定の印の行（JSON）だけを取り出す（非公開のコンテナログ）。"""

    result = docker("logs", container, check=False, timeout=120)
    prefix = marker + " "
    rows = []
    for line in result.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith(prefix):
            try:
                rows.append(json.loads(line[len(prefix):]))
            except ValueError:
                continue
    return rows


# trace: DES-010
def relay_ready() -> bool:
    """待受けの開始（全受付の READY 行）と、受付 8080 の転送を確認する（8081・8082 へは要求を送らない。S⑤(4)）。"""

    return bool(log_lines(RELAY_CONTAINER, "DAST_RELAY_READY")) and http_ready(RELAY_CONTAINER, 8080, RELAY_ORIGIN)


# trace: DES-010
def start_restorer(app_image: str, secret: dict, fixture: dict, restart: bool) -> dict:
    """診断状態復元サービスを起動（または再起動）し、起動時の安全確認・基準化・再読込照合の完了を待つ（S⑤(3)・(5)）。"""

    spec = restorer_spec(app_image, secret, fixture)
    existing = inspect("container", RESTORER_CONTAINER)
    ready_before = len(log_lines(RESTORER_CONTAINER, "DAST_RESTORER_READY")) if existing is not None else 0
    reusable = (existing is not None and existing["Config"].get("Labels", {}).get(SPEC_LABEL) == spec_hash(spec))
    if restart and reusable:
        docker("restart", RESTORER_CONTAINER, timeout=120)
    else:
        run_container(spec)
        ready_before = 0
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        ready = log_lines(RESTORER_CONTAINER, "DAST_RESTORER_READY")
        if len(ready) > ready_before:
            return ready[-1]
        refused = log_lines(RESTORER_CONTAINER, "DAST_RESTORER_REFUSED")
        state = inspect("container", RESTORER_CONTAINER)
        if refused and (state is None or not state["State"].get("Running")):
            raise PrepareError("TEST_ERROR", "State restorer refused to start: " + json.dumps(refused[-1]))
        time.sleep(1)
    raise PrepareError("ENVIRONMENT_ERROR", "State restorer did not become ready")


# trace: DES-010
def restorer_verify() -> dict:
    """読取り専用の照合（S⑧。DB を変更しない。コンテナ内のコマンドとしてだけ実行できる）。"""

    result = docker("exec", RESTORER_CONTAINER, "python", RESTORER_SCRIPT_IN_CONTAINER, "verify",
                    "--baseline", BASELINE_IN_CONTAINER, "--fixture", RESTORER_FIXTURE_IN_CONTAINER,
                    check=False, timeout=180)
    for line in result.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith("DAST_RESTORER_VERIFY "):
            return json.loads(line[len("DAST_RESTORER_VERIFY "):])
    return {"match": False, "differences": {"verify": ["verification command failed"]}}


# trace: DES-010
def current_relay_counts() -> dict | None:
    result = docker("exec", RELAY_CONTAINER, "cat", RELAY_COUNTS_FILE, check=False, timeout=60)
    if result.returncode:
        return None
    try:
        return json.loads(result.stdout.decode("utf-8"))
    except ValueError:
        return None


# trace: DES-010
def relay_failures(counts: dict | None) -> list[str]:
    """S⑤(6)・S⑧の完了基準：復元の失敗・前処理の差分・待ち時間超過が0件で、失敗ラッチなし。"""

    if counts is None:
        return ["relay counts unavailable"]
    problems = []
    if counts.get("latched"):
        problems.append("failure latch is set")
    for listener, row in counts.get("listeners", {}).items():
        for name in ("restore_failures", "pre_diffs", "lock_timeouts", "latched_rejections"):
            if row.get(name):
                problems.append(f"listener {listener}: {name}={row[name]}")
    return problems


# trace: DES-010
def restart_relay() -> str:
    """トークン中継を再起動して件数と失敗ラッチを初期化し、再起動後の中継の識別子を返す（S⑤(6)）。"""

    before = len(log_lines(RELAY_CONTAINER, "DAST_RELAY_READY"))
    docker("restart", RELAY_CONTAINER, timeout=120)
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        ready = log_lines(RELAY_CONTAINER, "DAST_RELAY_READY")
        if len(ready) > before and http_ready(RELAY_CONTAINER, 8080, RELAY_ORIGIN):
            return ready[-1]["relay_id"]
        time.sleep(1)
    raise PrepareError("ENVIRONMENT_ERROR", "Token relay did not restart")


# trace: DES-010
def run_script(source: Path, payload: dict, *, in_app: bool, image: str) -> dict:
    """試験側スクリプトを標準入力で渡して実行する（コンテナへマウントしない）。"""

    script = source.read_text(encoding="utf-8") + "\n\nmain(json.loads(" + repr(json.dumps(payload)) + "))\n"
    if in_app:
        result = docker("exec", "-i", "-w", "/app", APP_CONTAINER, "python", "-", stdin=script.encode("utf-8"),
                        timeout=900, check=False)
    else:
        result = docker("run", "--rm", "-i", "--network", NETWORK, "--label", f"{LABEL_KEY}=1",
                        "--entrypoint", "python", image, "-", stdin=script.encode("utf-8"), timeout=900, check=False)
    lines = [line for line in result.stdout.decode("utf-8", "replace").splitlines() if line.startswith("DAST_RESULT ")]
    if result.returncode or not lines:
        tail = result.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise PrepareError("TEST_ERROR", f"{source.name} failed: {' | '.join(tail)[:500]}")
    return json.loads(lines[-1][len("DAST_RESULT "):])


# ---------------------------------------------------------------- runtime（要求定義）


# trace: DES-010
def get(origin: str, path: str) -> dict:
    return {"method": "GET", "path": path, "request": f"GET {path} HTTP/1.1\r\nHost: {origin}\r\n\r\n"}


# trace: DES-010
def form_post(origin: str, path: str, fields: list[tuple[str, str]]) -> dict:
    body = urlencode([("csrfmiddlewaretoken", CSRF_PLACEHOLDER), ("submission_token", SUBMISSION_PLACEHOLDER)]
                     + fields)
    request = (f"POST {path} HTTP/1.1\r\nHost: {origin}\r\nContent-Type: application/x-www-form-urlencoded\r\n"
               f"Content-Length: {len(body.encode('utf-8'))}\r\n\r\n{body}")
    return {"method": "POST", "path": path, "request": request}


# trace: DES-010
def api_call(origin: str, method: str, path: str, data: dict | None = None) -> dict:
    if method == "GET":
        return get(origin, path)
    body = "" if data is None else json.dumps(data, separators=(",", ":"))
    request = (f"{method} {path} HTTP/1.1\r\nHost: {origin}\r\nContent-Type: application/json\r\n"
               f"Content-Length: {len(body.encode('utf-8'))}\r\n\r\n{body}")
    return {"method": method, "path": path, "request": request}


# trace: DES-010
def expect(request: dict, statuses: list[int], regex: str, **extra) -> dict:
    return dict(request, expected_status=statuses, response_regex=regex, **extra)


# trace: DES-010
class JobBuilder:
    """1 job 分の対象・seed・PRG の遷移先（Adapter が確認する）を組み立てる。"""

    # trace: DES-010
    def __init__(self, name: str, role: str, user_name: str | None):
        self.name = name
        self.role = role
        self.user_name = user_name
        self.origin = JOB_ORIGINS[name]
        self.targets: list[dict] = []
        self.locations: dict[str, str] = {}

    # trace: DES-010
    def screen(self, title: str, extra: str = "", absent: str | None = None) -> str:
        """画面名（ページタイトル）と、ログイン済みは本人の氏名、来訪者はログインへのリンクを確認する。"""

        marker = f"(?s)<title>{re.escape(title)}{re.escape(SITE)}"
        if absent:
            marker += f"(?!.*{re.escape(absent)})"
        if self.user_name:
            marker += f'.*<span class="user-name">{re.escape(self.user_name)}さん</span>'
        else:
            marker += '.*<a href="/login/">ログイン</a>'
        return marker + extra

    # trace: DES-010
    def api(self, method: str, path: str, data: dict | None = None) -> dict:
        return api_call(self.origin, method, path, data)

    # trace: DES-010
    def page(self, path: str, title: str) -> dict:
        return expect(get(self.origin, path), [200], self.screen(title))

    # trace: DES-010
    def prg(self, path: str, fields: list[tuple[str, str]], location: str, surface_id: str) -> dict:
        self.locations[f"{self.name}|{surface_id}"] = location
        return expect(form_post(self.origin, path, fields), [302], EMPTY_BODY, surface_id=surface_id)

    # trace: DES-010
    def target(self, target_id: str, request: dict, seeds: list[dict] | None = None) -> None:
        self.targets.append(dict(request, target_id=target_id, seeds=seeds or []))


# trace: DES-010
def seed(surface_id: str, request: dict) -> dict:
    return dict(request, surface_id=surface_id)


# trace: DES-010
def common_screen_targets(job: JobBuilder, ids: dict, fixture: dict, secret: dict) -> dict:
    """SCR-001・SCR-002・SCR-003・SCR-901（来訪者・購入者・管理者に共通の画面）を組み立てる。"""

    product = ids["purpose_products"]["screen_add"]
    category = ids["categories"]["child"]
    top = "/admin/orders/" if job.role == "ADMIN" else "/"
    top_title = "注文一覧（管理）" if job.role == "ADMIN" else "商品一覧"
    built = {}
    built["SCR-001"] = (
        job.page("/", "商品一覧"),
        [
            seed("SCR-001-OP01", job.page("/?keyword=DAST", "商品一覧")),
            seed("SCR-001-OP02", job.page(f"/?category_id={category}&sort=newest", "商品一覧")),
            seed("SCR-001-OP03", job.page("/?sort=newest", "商品一覧")),
            seed("SCR-001-OP04", job.page("/?sort=price_asc", "商品一覧")),
            seed("SCR-001-OP05", job.page("/?sort=newest&page=2", "商品一覧")),
            seed("SCR-001-OP06", job.page(f"/products/{product}/", "商品詳細")),
        ],
    )
    if job.role == "ANONYMOUS":
        add = job.prg(f"/products/{product}/cart-items", [("sku_id", str(ids["purpose_skus"]["screen_add"])),
                      ("quantity", "1")], rf"/login/\?next=%2Fproducts%2F{product}%2F", "SCR-002-OP01")
    elif job.role == "BUYER":
        add = job.prg(f"/products/{product}/cart-items", [("sku_id", str(ids["purpose_skus"]["screen_add"])),
                      ("quantity", "1")], rf"/products/{product}/", "SCR-002-OP01")
    else:
        # 要件（SCR-002-OP01）：管理者ログイン中は「カートに入れる」を表示しない → 操作のフォームが無いことを確認する
        add = seed("SCR-002-OP01", expect(get(job.origin, f"/products/{product}/"), [200],
                                          job.screen("商品詳細", absent="/cart-items")))
    built["SCR-002"] = (
        job.page(f"/products/{product}/", "商品詳細"),
        [
            add,
            seed("SCR-002-OP02", job.page(f"/?category_id={category}", "商品一覧")),
            seed("SCR-002-OP03", job.page("/", "商品一覧")),
        ],
    )
    registration = fixture["registration"][job.name]
    built["SCR-003"] = (
        job.page("/register/", "会員登録"),
        [
            job.prg("/register/", [("email", registration["email"]),
                                   ("password", secret["registration_password"]),
                                   ("password_confirmation", secret["registration_password"]),
                                   ("name", registration["name"])], "/login/", "SCR-003-OP01"),
            seed("SCR-003-OP02", job.page("/login/", "ログイン")),
        ],
    )
    error_marker = job.screen("エラー", ".*お探しのページ・データが見つかりません")
    built["SCR-901"] = (
        expect(get(job.origin, "/products/999999/"), [404], error_marker),
        [seed("SCR-901-OP01", job.page(top, top_title))],
    )
    return built


# trace: DES-010
def anonymous_screen(ids: dict, fixture: dict, secret: dict) -> JobBuilder:
    job = JobBuilder("ANONYMOUS-SCREEN", "ANONYMOUS", None)
    built = common_screen_targets(job, ids, fixture, secret)
    login_user = next(row for row in fixture["users"] if row["key"] == fixture["anonymous_login_user"])
    built["SCR-004"] = (
        job.page("/login/", "ログイン"),
        [
            job.prg("/login/", [("next", ""), ("email", login_user["email"]),
                                ("password", secret["passwords"][login_user["key"]])], "/", "SCR-004-OP01"),
            seed("SCR-004-OP02", job.page("/register/", "会員登録")),
        ],
    )
    for screen in ("SCR-001", "SCR-002", "SCR-901", "SCR-003", "SCR-004"):
        job.target("SCREEN-" + screen, *built[screen])
    return job


# trace: DES-010
def buyer_screen(ids: dict, fixture: dict, secret: dict) -> JobBuilder:
    user = next(row for row in fixture["users"] if row["key"] == "buyer_screen")
    job = JobBuilder("BUYER-SCREEN", "BUYER", user["name"])
    built = common_screen_targets(job, ids, fixture, secret)
    orders = ids["orders"]
    view, pay, cancel = orders["S-view"]["id"], orders["S-pay"]["id"], orders["S-cancel"]["id"]
    items = ids["cart_items"]
    built["SCR-009"] = (job.page("/orders/", "注文履歴"), [
        seed("SCR-009-OP01", job.page(f"/orders/{view}/", "注文詳細")),
        seed("SCR-009-OP02", job.page("/orders/?page=2", "注文履歴")),
    ])
    built["SCR-007"] = (job.page(f"/orders/{view}/complete/", "注文完了"), [
        seed("SCR-007-OP01", job.page(f"/orders/{view}/payment/", "支払（模擬決済）")),
        seed("SCR-007-OP02", job.page(f"/orders/{view}/", "注文詳細")),
    ])
    built["SCR-010"] = (job.page(f"/orders/{view}/", "注文詳細"), [
        seed("SCR-010-OP01", job.page(f"/orders/{view}/payment/", "支払（模擬決済）")),
        job.prg(f"/orders/{cancel}/cancel", [], f"/orders/{cancel}/", "SCR-010-OP02"),
        seed("SCR-010-OP03", job.page("/orders/", "注文履歴")),
    ])
    built["SCR-008"] = (job.page(f"/orders/{pay}/payment/", "支払（模擬決済）"), [
        job.prg(f"/orders/{pay}/payment/", [("mock_instruction", "approve")], f"/orders/{pay}/", "SCR-008-OP01"),
        seed("SCR-008-OP02", job.page(f"/orders/{pay}/", "注文詳細")),
    ])
    built["SCR-005"] = (job.page("/cart/", "カート"), [
        job.prg(f"/cart/items/{items['screen_quantity']}/quantity", [("quantity", "2")], "/cart/", "SCR-005-OP01"),
        job.prg(f"/cart/items/{items['screen_delete']}/delete", [], "/cart/", "SCR-005-OP02"),
        job.prg("/cart/coupon", [("coupon_code", fixture["coupon"]["code"])], "/cart/", "SCR-005-OP03"),
        job.prg("/cart/coupon/delete", [], "/cart/", "SCR-005-OP04"),
        seed("SCR-005-OP05", job.page("/checkout/", "注文手続き（配送先入力・確認）")),
        seed("SCR-005-OP06", job.page("/", "商品一覧")),
        seed("SCR-005-OP07", job.page(f"/products/{ids['purpose_products']['screen_quantity']}/", "商品詳細")),
    ])
    shipping = [(name, fixture["shipping"][name]) for name in
                ("recipient_name", "postal_code", "prefecture_code", "address1", "address2", "phone_number")]
    built["SCR-006"] = (job.page("/checkout/", "注文手続き（配送先入力・確認）"), [
        job.prg("/checkout/", shipping, r"/orders/\d+/complete/", "SCR-006-OP01"),
        seed("SCR-006-OP02", job.page("/cart/", "カート")),
    ])
    for screen in ("SCR-001", "SCR-009", "SCR-007", "SCR-010", "SCR-008", "SCR-901", "SCR-003", "SCR-002",
                   "SCR-005", "SCR-006"):
        job.target("SCREEN-" + screen, *built[screen])
    return job


# trace: DES-010
def admin_screen(ids: dict, fixture: dict, secret: dict) -> JobBuilder:
    user = next(row for row in fixture["users"] if row["key"] == "admin_screen")
    job = JobBuilder("ADMIN-SCREEN", "ADMIN", user["name"])
    built = common_screen_targets(job, ids, fixture, secret)
    orders = ids["orders"]
    owner = next(row for row in fixture["users"] if row["key"] == "order_owner")
    supplier = ids["suppliers"][fixture["suppliers"][0]["code"]]
    view = orders["O-view-screen"]
    built["SCR-101"] = (job.page("/admin/skus/", "在庫単位一覧（管理）"), [
        seed("SCR-101-OP01", job.page(
            f"/admin/skus/?sku=DAST&product_name=DAST&supplier_id={supplier}&low_stock_only=false",
            "在庫単位一覧（管理）")),
        seed("SCR-101-OP02", job.page("/admin/skus/", "在庫単位一覧（管理）")),
        seed("SCR-101-OP03", job.page("/admin/skus/?page=2", "在庫単位一覧（管理）")),
    ])
    query = urlencode([("order_number", view["number"]), ("status", "paid"), ("ordered_from", SEARCH_FROM),
                       ("ordered_to", SEARCH_TO), ("buyer_email", owner["email"])])
    built["SCR-102"] = (job.page("/admin/orders/", "注文一覧（管理）"), [
        seed("SCR-102-OP01", job.page(f"/admin/orders/?{query}", "注文一覧（管理）")),
        seed("SCR-102-OP02", job.page("/admin/orders/", "注文一覧（管理）")),
        seed("SCR-102-OP03", job.page(f"/admin/orders/{view['id']}/", "注文詳細（管理）")),
        seed("SCR-102-OP04", job.page("/admin/orders/?page=2", "注文一覧（管理）")),
    ])
    ship, deliver, cancel = (orders[key]["id"] for key in ("O-ship-screen", "O-deliver-screen", "O-cancel-screen"))
    built["SCR-103"] = (job.page(f"/admin/orders/{view['id']}/", "注文詳細（管理）"), [
        job.prg(f"/admin/orders/{ship}/shipment", [("tracking_number", "DAST-TRK-1001")], f"/admin/orders/{ship}/",
                "SCR-103-OP01"),
        job.prg(f"/admin/orders/{deliver}/delivery", [], f"/admin/orders/{deliver}/", "SCR-103-OP02"),
        job.prg(f"/admin/orders/{cancel}/cancel", [], f"/admin/orders/{cancel}/", "SCR-103-OP03"),
        seed("SCR-103-OP04", job.page("/admin/orders/", "注文一覧（管理）")),
    ])
    for screen in ("SCR-001", "SCR-002", "SCR-101", "SCR-102", "SCR-901", "SCR-003", "SCR-103"):
        job.target("SCREEN-" + screen, *built[screen])
    return job


# trace: DES-010
def public_api_targets(job: JobBuilder, ids: dict) -> None:
    category = ids["categories"]["child"]
    product = ids["purpose_products"]["screen_add"]
    job.target("API-FR-010", expect(job.api("GET", "/api/categories"), [200], r'"category_name":"DastCategory"'))
    job.target("API-FR-011", expect(job.api("GET", f"/api/products?category_id={category}&keyword=DAST&sort=newest"
                                                     "&page=1"), [200], r'"product_name":"DAST Product \d{2}"'))
    job.target("API-FR-012", expect(job.api("GET", f"/api/products/{product}"), [200],
                                    r'"product_code":"DAST-P01"'))


# trace: DES-010
def identity(email: str, role: str) -> str:
    return f'(?s)(?=.*"email":"{re.escape(email)}")(?=.*"role":"{role}")'


# trace: DES-010
def anonymous_api(ids: dict, fixture: dict, secret: dict) -> JobBuilder:
    job = JobBuilder("ANONYMOUS-API", "ANONYMOUS", None)
    public_api_targets(job, ids)
    registration = fixture["registration"][job.name]
    login_user = next(row for row in fixture["users"] if row["key"] == fixture["anonymous_login_user"])
    job.target("API-FR-001", expect(job.api("POST", "/api/auth/register", {
        "email": registration["email"], "password": secret["registration_password"],
        "password_confirmation": secret["registration_password"], "name": registration["name"]}), [201],
        f'"email":"{re.escape(registration["email"])}"'))
    job.target("API-FR-002", expect(job.api("POST", "/api/auth/login", {
        "email": login_user["email"], "password": secret["passwords"][login_user["key"]]}), [200],
        r'(?s)"token":"[^"]+".*"role":"buyer"'))
    return job


# trace: DES-010
def buyer_api(ids: dict, fixture: dict) -> JobBuilder:
    user = next(row for row in fixture["users"] if row["key"] == "buyer_api")
    job = JobBuilder("BUYER-API", "BUYER", None)
    orders = ids["orders"]
    items = ids["cart_items"]
    job.target("API-FR-004", expect(job.api("GET", "/api/auth/me"), [200], identity(user["email"], "buyer")))
    public_api_targets(job, ids)
    job.target("API-FR-020", expect(job.api("GET", "/api/cart"), [200], r'"total_quantity":\d+'))
    job.target("API-FR-032", expect(job.api("GET", "/api/orders?page=1"), [200], r'"total_count":\d+'))
    job.target("API-FR-033", expect(job.api("GET", f"/api/orders/{orders['A-view']['id']}"), [200],
                                    f'"order_number":"{orders["A-view"]["number"]}"'))
    job.target("API-FR-021", expect(job.api("POST", "/api/cart/items", {
        "sku_id": ids["purpose_skus"]["api_add"], "quantity": 1}), [200], r'"sku":"DAST-P05-S"'))
    job.target("API-FR-022", expect(job.api("PATCH", f"/api/cart/items/{items['api_quantity']}", {"quantity": 2}),
                                    [200], r'"quantity":2'))
    job.target("API-FR-023", expect(job.api("DELETE", f"/api/cart/items/{items['api_delete']}"), [200],
                                    r'"total_quantity":\d+'))
    job.target("API-FR-024", expect(job.api("POST", "/api/cart/coupon", {"coupon_code": fixture["coupon"]["code"]}),
                                    [200], f'"coupon_code":"{re.escape(fixture["coupon"]["code"])}"'))
    job.target("API-FR-025", expect(job.api("DELETE", "/api/cart/coupon"), [200], r'"coupon":null'))
    job.target("API-FR-031", expect(job.api("POST", f"/api/orders/{orders['A-pay']['id']}/payment",
                                             {"mock_instruction": "approve"}), [200], r'"status":"paid"'))
    job.target("API-FR-034", expect(job.api("POST", f"/api/orders/{orders['A-cancel']['id']}/cancel"), [200],
                                    r'"status":"cancelled"'))
    job.target("API-FR-030", expect(job.api("POST", "/api/orders", dict(fixture["shipping"])), [201],
                                    r'"order_number":"PO-\d{8}"'))
    job.target("API-FR-003", expect(job.api("POST", "/api/auth/logout"), [204], EMPTY_BODY))
    return job


# trace: DES-010
def admin_api(ids: dict, fixture: dict) -> JobBuilder:
    user = next(row for row in fixture["users"] if row["key"] == "admin_api")
    owner = next(row for row in fixture["users"] if row["key"] == "order_owner")
    job = JobBuilder("ADMIN-API", "ADMIN", None)
    orders = ids["orders"]
    supplier = ids["suppliers"][fixture["suppliers"][0]["code"]]
    view = orders["O-view-api"]
    job.target("API-FR-004", expect(job.api("GET", "/api/auth/me"), [200], identity(user["email"], "admin")))
    public_api_targets(job, ids)
    job.target("API-FR-040", expect(job.api("GET", f"/api/admin/skus?sku=DAST&product_name=DAST&supplier_id={supplier}"
                                                    "&low_stock_only=false&page=1"), [200],
                                    r'"sku":"DAST-P\d{2}-[SML]"'))
    query = urlencode([("order_number", view["number"]), ("status", "paid"), ("ordered_from", SEARCH_FROM),
                       ("ordered_to", SEARCH_TO), ("buyer_email", owner["email"]), ("page", "1")])
    job.target("API-FR-041", expect(job.api("GET", f"/api/admin/orders?{query}"), [200],
                                    f'"order_number":"{view["number"]}"'))
    job.target("API-FR-042", expect(job.api("GET", f"/api/admin/orders/{view['id']}"), [200],
                                    f'"order_number":"{view["number"]}"'))
    job.target("API-FR-043", expect(job.api("POST", f"/api/admin/orders/{orders['O-ship-api']['id']}/shipment",
                                             {"tracking_number": "DAST-TRK-2001"}), [200], r'"status":"shipped"'))
    job.target("API-FR-044", expect(job.api("POST", f"/api/admin/orders/{orders['O-deliver-api']['id']}/delivery"),
                                    [200], r'"status":"delivered"'))
    job.target("API-FR-045", expect(job.api("POST", f"/api/admin/orders/{orders['O-cancel-api']['id']}/cancel"),
                                    [200], r'"status":"cancelled"'))
    job.target("API-FR-003", expect(job.api("POST", "/api/auth/logout"), [204], EMPTY_BODY))
    return job


# trace: DES-010
def auth_probes(fixture: dict) -> dict:
    users = {row["key"]: row for row in fixture["users"]}
    name = {key: re.escape(row["name"]) for key, row in users.items()}
    return {
        "ANONYMOUS-SCREEN": expect(get(RELAY_ORIGIN, "/"), [200],
                                   f'(?s)<title>商品一覧{re.escape(SITE)}.*<a href="/login/">ログイン</a>'),
        "ANONYMOUS-API": expect(get(APP_ORIGIN, "/api/categories"), [200], r'"category_name":"DastCategory"'),
        "BUYER-SCREEN": expect(get(JOB_ORIGINS["BUYER-SCREEN"], "/orders/"), [200],
                               f'(?s)<title>注文履歴{re.escape(SITE)}.*カート（\\d+点）'
                               f'.*<span class="user-name">{name["buyer_screen"]}さん</span>'),
        "BUYER-API": expect(get(JOB_ORIGINS["BUYER-API"], "/api/auth/me"), [200],
                            identity(users["buyer_api"]["email"], "buyer")),
        "ADMIN-SCREEN": expect(get(RELAY_ORIGIN, "/admin/orders/"), [200],
                               f'(?s)<title>注文一覧（管理）{re.escape(SITE)}.*在庫単位一覧</a>'
                               f'.*<span class="user-name">{name["admin_screen"]}さん</span>'),
        "ADMIN-API": expect(get(APP_ORIGIN, "/api/auth/me"), [200], identity(users["admin_api"]["email"], "admin")),
    }


# trace: DES-010
def context_name(job_name: str) -> str:
    return job_name.lower()


# trace: DES-010
def build_runtime(ids: dict, fixture: dict, secret: dict) -> tuple[dict, dict]:
    builders = [
        anonymous_screen(ids, fixture, secret),
        anonymous_api(ids, fixture, secret),
        buyer_screen(ids, fixture, secret),
        buyer_api(ids, fixture),
        admin_screen(ids, fixture, secret),
        admin_api(ids, fixture),
    ]
    probes = auth_probes(fixture)
    jobs, locations = [], {}
    for builder in builders:
        job = {"name": builder.name, "role": builder.role, "base_url": "http://" + builder.origin,
               "auth_probe": {key: value for key, value in probes[builder.name].items()
                              if key in ("request", "expected_status", "response_regex")},
               "targets": builder.targets}
        if builder.role != "ANONYMOUS":
            job.update(context_file=context_name(builder.name) + ".context", context_name=context_name(builder.name),
                       user="diagnostic-" + context_name(builder.name))
        jobs.append(job)
        locations.update(builder.locations)
    runtime = {
        "schema_version": 1,
        "catalog_sha256": hashlib.sha256(CATALOG.read_bytes()).hexdigest(),
        "private_directory": ".dast-private",
        "docker_network": NETWORK,
        "containers": CONTAINERS,
        "adapter_sources": ADAPTER_SOURCES,
        "fixture_sources": FIXTURE_SOURCES,
        "jobs": jobs,
        "prepare_command": [str(Path(sys.executable).resolve()), "app/tests/dast/prepare_dast.py"],
    }
    credentials = {}
    for row in fixture["users"]:
        if row["job"]:
            credentials[row["job"]] = {"email": row["email"], "password": secret["passwords"][row["key"]]}
    verifier = {"jobs": jobs, "locations": locations, "credentials": credentials,
                "placeholders": {"csrf": CSRF_PLACEHOLDER, "submission": SUBMISSION_PLACEHOLDER},
                "repeat": {name: spec["repeat_surfaces"] for name, spec in fixture["state_fixation"]["jobs"].items()},
                "limits": ids["limits"],
                "defined_order_numbers": sorted(row["number"] for row in ids["orders"].values())}
    return runtime, verifier


# ---------------------------------------------------------------- 状態の固定（基準スナップショット・後処理の記録）


# trace: DES-010
def build_baseline(fixture: dict, ids: dict) -> dict:
    """定義ファイルと投入直後の固定 ID だけから基準スナップショットを作る（S⑤(2)）。

    投入・生成の時刻、乱数、DB から読み取った実行ごとに変わる値は書かない
    （時刻列は fixed_registered_at から導く固定値）。
    """

    base = fixture["fixed_registered_at"]
    jobs = {}
    for name, spec in fixture["state_fixation"]["jobs"].items():
        owner = spec["owner"]
        cart_purposes = fixture["carts"][owner]
        skus = sorted({ids["purpose_skus"][purpose] for purpose in cart_purposes + spec["add_purposes"]})
        jobs[name] = {
            "owner": owner,
            "buyer_id": ids["users"][owner],
            "cart": {"id": ids["carts"][owner], "status": "active", "coupon_id": None, "created_at": base,
                     "updated_at": base, "ordered_at": None},
            "items": [{"id": ids["cart_items"][purpose], "sku_id": ids["purpose_skus"][purpose], "quantity": 1,
                       "added_at": base} for purpose in cart_purposes],
            "skus": [{"id": sku_id, "stock_quantity": fixture["products"]["stock"], "updated_at": base}
                     for sku_id in skus],
        }
    return {
        "schema_version": 1,
        "description": "DES-010 状態の固定 S④の範囲の基準スナップショット（定義ファイルと固定 ID だけから生成）",
        "database": fixture["database"],
        "fixture_sha256": hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
        "limits": ids["limits"],
        "defined_order_ids": sorted(row["id"] for row in ids["orders"].values()),
        "jobs": jobs,
    }


# trace: DES-010
def baseline_text(baseline: dict) -> str:
    return json.dumps(baseline, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


# trace: DES-010
def seed_effects(fixture: dict, ids: dict) -> dict:
    """購入者 job の状態を変える seed ごとに、後処理の記録（S⑧）で期待する変化（要件の成功時の結果）。"""

    effects = {}
    for name, spec in fixture["state_fixation"]["jobs"].items():
        owner = spec["owner"]
        purposes = fixture["carts"][owner]
        quantity_purpose, delete_purpose = purposes[0], purposes[1]
        add_sku = ids["purpose_skus"][spec["add_purposes"][0]]
        cart_skus = sorted(ids["purpose_skus"][purpose] for purpose in purposes)
        ops = ["add", "quantity", "delete", "coupon", "uncoupon", "order"]
        for surface, op in zip(spec["repeat_surfaces"], ops, strict=True):
            effects[(name, surface)] = {
                "add": {"added": [{"sku_id": add_sku, "quantity": 1}]},
                "quantity": {"quantity_changed": [{"id": ids["cart_items"][quantity_purpose], "quantity": 2}]},
                "delete": {"removed_item_ids": [ids["cart_items"][delete_purpose]]},
                "coupon": {"coupon_applied": True},
                "uncoupon": {},
                "order": {"cart_status": "ordered", "stock_changed_sku_ids": cart_skus},
            }[op] | {"_op": op}
    return effects


# trace: DES-010
def record_problems(label: str, expected: dict | None, record: dict) -> list[str]:
    """後処理の記録（S⑧）と、seed の要件上の成功時の結果・照会の副作用なしとの照合。"""

    problems = []
    if not record.get("ok"):
        return [f"{label}: post-processing failed ({record.get('kind')})"]
    changes = {key: value for key, value in record.get("changes", {}).items() if key != "cart_touched"}
    orders = record.get("orders", {})
    op = (expected or {}).get("_op")
    if op == "order":
        if orders != {"orders_created": 1, "items_match_cart": True, "status_created": True,
                      "shipping_matches_seed": True}:
            problems.append(f"{label}: created order structure differs {orders}")
        if record.get("deleted_orders") != 1:
            problems.append(f"{label}: created order was not removed")
    elif orders.get("orders_created"):
        problems.append(f"{label}: unexpected order created")
    want = {key: value for key, value in (expected or {}).items() if key != "_op"}
    if changes != want:
        problems.append(f"{label}: cart changes {sorted(changes)} differ from {sorted(want)}")
    return problems


# trace: DES-010
def evaluate_records(sent: dict, records_by_job: dict, effects: dict) -> tuple[list[str], dict]:
    """seed_verifier の送信順序と、復元サービスの後処理の記録を対応付けて照合する。"""

    problems, summary = [], {}
    for name, records in records_by_job.items():
        labels = sent.get(name, [])
        summary[name] = {"requests": len(labels), "post_records": len(records)}
        if len(labels) != len(records):
            problems.append(f"{name}: post-processing records {len(records)} != requests {len(labels)}")
            continue
        for label, record in zip(labels, records, strict=True):
            surface = label.split(":", 1)[1] if label.startswith("REPEAT") else label
            problems.extend(record_problems(f"{name} {label}", effects.get((name, surface)), record))
    return problems, summary


# trace: DES-010
def restore_records(since_last_ready: bool = False) -> dict:
    """復元サービスの後処理の記録（S⑧）。since_last_ready は最後の起動（基準化）以後の記録だけを返す。"""

    result = docker("logs", RESTORER_CONTAINER, check=False, timeout=120)
    records: dict = {}
    for line in result.stdout.decode("utf-8", "replace").splitlines():
        if since_last_ready and line.startswith("DAST_RESTORER_READY "):
            records = {}
        elif line.startswith("DAST_RESTORE_RECORD "):
            try:
                row = json.loads(line[len("DAST_RESTORE_RECORD "):])
            except ValueError:
                continue
            records.setdefault(row.get("job"), []).append(row)
    return records


# ---------------------------------------------------------------- ZAP native 認証 context


TECH = [
    "Db", "Db.CouchDB", "Db.Firebird", "Db.HypersonicSQL", "Db.IBM DB2", "Db.MariaDB", "Db.Microsoft Access",
    "Db.Microsoft SQL Server", "Db.MongoDB", "Db.MySQL", "Db.Oracle", "Db.PostgreSQL", "Db.SAP MaxDB", "Db.SQLite",
    "Db.Sybase", "Framework", "Framework.Next.js", "Framework.React", "Language", "Language.ASP", "Language.C",
    "Language.JSP/Servlet", "Language.Java", "Language.Java.Spring", "Language.JavaScript", "Language.PHP",
    "Language.Python", "Language.Ruby", "Language.XML", "OS", "OS.Linux", "OS.MacOS", "OS.Windows", "SCM",
    "SCM.Git", "SCM.SVN", "WS", "WS.Apache", "WS.IIS", "WS.Nginx", "WS.Tomcat",
]


# trace: DES-010
def b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


# trace: DES-010
def context_xml(job: dict, fixture: dict, secret: dict) -> str:
    """ZAP 2.17.1 の context 形式（native 認証。画面はフォーム認証と Cookie、API は JSON 認証と Bearer ヘッダー）。"""

    row = next(item for item in fixture["users"] if item["job"] == job["name"])
    base = job["base_url"]
    screen = job["name"].endswith("-SCREEN")
    if screen:
        auth_type = 2
        login_url = base + "/login/"
        login_page = base + "/login/"
        body = (f"csrfmiddlewaretoken={CSRF_PLACEHOLDER}&submission_token={SUBMISSION_PLACEHOLDER}&next="
                "&email={%username%}&password={%password%}")
        logged_in = f'<span class="user-name">{re.escape(row["name"])}'
        logged_out = r"Location: /login/\?next="
        session = "            <type>0</type>\n"
    else:
        auth_type = 5
        login_url = base + "/api/auth/login"
        login_page = base + "/api/categories"
        body = '{"email":"{%username%}","password":"{%password%}"}'
        logged_in = f'"email":"{re.escape(row["email"])}"'
        logged_out = r'"code":"AUTHENTICATION_REQUIRED"'
        headers = f"{b64('Authorization')}:{b64('Bearer {%json:token%}')}"
        session = f"            <type>3</type>\n            <headers>{headers}</headers>\n"
    name = context_name(job["name"])
    tech = "".join(f"            <include>{escape(item)}</include>\n" for item in TECH)
    credentials = f"{b64(row['email'])}~{b64(secret['passwords'][row['key']])}~"
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
        "<configuration>\n"
        "    <context>\n"
        f"        <name>{escape(name)}</name>\n"
        "        <desc/>\n"
        "        <inscope>true</inscope>\n"
        f"        <incregexes>{escape(re.escape(base) + '(?:/.*)?')}</incregexes>\n"
        "        <tech>\n"
        f"{tech}"
        "        </tech>\n"
        "        <urlparser>\n"
        "            <class>org.zaproxy.zap.model.StandardParameterParser</class>\n"
        '            <config>{"kvps":"&amp;","kvs":"=","struct":[]}</config>\n'
        "        </urlparser>\n"
        "        <postparser>\n"
        "            <class>org.zaproxy.zap.model.StandardParameterParser</class>\n"
        '            <config>{"kvps":"&amp;","kvs":"=","struct":[]}</config>\n'
        "        </postparser>\n"
        "        <authentication>\n"
        f"            <type>{auth_type}</type>\n"
        "            <strategy>EACH_RESP</strategy>\n"
        "            <pollfreq>60</pollfreq>\n"
        "            <pollunits>REQUESTS</pollunits>\n"
        f"            <loggedin>{escape(logged_in)}</loggedin>\n"
        f"            <loggedout>{escape(logged_out)}</loggedout>\n"
        "            <form>\n"
        f"                <loginurl>{escape(login_url)}</loginurl>\n"
        f"                <loginbody>{escape(body)}</loginbody>\n"
        f"                <loginpageurl>{escape(login_page)}</loginpageurl>\n"
        "            </form>\n"
        "        </authentication>\n"
        "        <users>\n"
        f"            <user>{CONTEXT_USER_IDS[job['name']]};true;{b64(job['user'])};{auth_type};{credentials}</user>\n"
        "        </users>\n"
        "        <forceduser>-1</forceduser>\n"
        "        <session>\n"
        f"{session}"
        "        </session>\n"
        "        <authorization>\n"
        "            <type>0</type>\n"
        "            <basic>\n"
        "                <header/>\n"
        "                <body/>\n"
        "                <logic>AND</logic>\n"
        "                <code>-1</code>\n"
        "            </basic>\n"
        "        </authorization>\n"
        "    </context>\n"
        "</configuration>\n"
    )


# ---------------------------------------------------------------- 事前確認（遷移先・更新結果）


# trace: DES-010
def expected_state(fixture: dict, ids: dict) -> dict:
    """seed を一巡した後の DB の状態（要件の成功時の結果。FR-031、FR-034、FR-043〜FR-045、FR-001、FR-002）。

    購入者 job の受付を通るカート操作・注文確定（区分 (A)）は状態の固定の後処理で定義状態へ戻るため、注文の件数は
    定義の件数のまま、利用中カートは定義の3明細（各数量1、クーポンなし）のままである。その更新結果は後処理の記録（S⑧）
    で確認する。区分 (B) の専用注文の遷移は S④の範囲外のため DB に残る。
    """

    statuses = dict.fromkeys(ids["orders"], "created")
    statuses.update({
        "S-pay": "paid", "S-cancel": "cancelled", "A-pay": "paid", "A-cancel": "cancelled",
        "O-view-screen": "paid", "O-ship-screen": "shipped", "O-deliver-screen": "delivered",
        "O-cancel-screen": "cancelled", "O-view-api": "paid", "O-ship-api": "shipped", "O-deliver-api": "delivered",
        "O-cancel-api": "cancelled",
    })
    spec = fixture["products"]

    # trace: DES-010
    def sku(purpose: str) -> str:
        return spec["sku_format"].format(n=fixture["purpose_products"][purpose], spec=spec["spec_names"][0])

    counts = {}
    for row in fixture["users"]:
        counts[row["key"]] = sum(1 for order in fixture["orders"] if order["owner"] == row["key"])
    counts[fixture["paging_orders"]["owner"]] += fixture["paging_orders"]["count"]
    carts = {owner: {sku(purpose): 1 for purpose in purposes} for owner, purposes in fixture["carts"].items()}
    return {
        "orders": statuses,
        "order_counts": counts,
        "defined_carts": carts,
        "registered": sorted(row["email"] for row in fixture["registration"].values()),
    }


# trace: DES-010
def compare_state(expected: dict, state: dict) -> list[str]:
    problems = []
    for key, status in expected["orders"].items():
        if state["orders"].get(key) != status:
            problems.append(f"order {key}: {state['orders'].get(key)} != {status}")
    for key, count in expected["order_counts"].items():
        if state["order_counts"].get(key) != count:
            problems.append(f"order count {key}: {state['order_counts'].get(key)} != {count}")
    for key, items in expected["defined_carts"].items():
        cart = state["active_cart"].get(key, {})
        if cart.get("items") != items or cart.get("coupon") is not None:
            problems.append(f"cart of {key} is not the defined cart state")
    if state["registered"] != expected["registered"]:
        problems.append("registration result differs")
    if state["login_success"].get("order_owner", 0) < 2:
        problems.append("anonymous login seeds did not log in")
    return problems


# trace: DES-010
def relay_counts() -> dict | None:
    rows = log_lines(RELAY_CONTAINER, "DAST_RELAY_COUNTS")
    return rows[-1] if rows else None


# trace: DES-010
def prepare() -> dict:
    """S⑤の順序で準備する：(1) 投入 (2) 基準スナップショット (3) 復元サービス起動・基準化 (4) seed と反復同一性の確認
    (5) 再投入・基準スナップショットの再生成の一致・復元サービス再起動による基準化 (6) 中継の件数確認と再起動。"""

    guard_host()
    started = time.monotonic()
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    secret = load_secrets(fixture)
    previous_counts = relay_counts() if inspect("container", RELAY_CONTAINER) else None
    if previous_counts is not None:
        save_evidence("relay-counts", {"collected_before_prepare": previous_counts})
    tag, image_id = build_image()
    ensure_network(NETWORK)
    ensure_network(STATE_NETWORK)
    ensure_containers(image_id, secret, fixture)
    loader = DAST_DIR / "dast_loader.py"
    payload = {"fixture": fixture, "passwords": secret["passwords"]}
    # (1) 診断専用DBへ定義ファイルを投入する（採番を初期化した直後に定義の順で作るため ID は毎回同じ）
    ids = run_script(loader, dict(payload, mode="load"), in_app=True, image=image_id)["ids"]
    # (2) 定義ファイルと (1) の固定 ID だけから基準スナップショットを作る（以後の手順で書き換えない）
    baseline = build_baseline(fixture, ids)
    text = baseline_text(baseline)
    write_private("state/baseline.json", text)
    stage_restorer_bundle()
    # (3) 診断状態復元サービスを起動し、起動時の安全確認・基準化・再読込照合を行う
    restorer_ready = start_restorer(image_id, secret, fixture, restart=False)
    runtime, verifier = build_runtime(ids, fixture, secret)
    for job in runtime["jobs"]:
        if job["role"] != "ANONYMOUS":
            write_private(job["context_file"], context_xml(job, fixture, secret))
    write_private("runtime.json", json.dumps(runtime, ensure_ascii=False, indent=2) + "\n")
    # (4) トークン中継の受付を経由して seed と反復同一性を確認する（受付 8081・8082 へは (3) の完了後にだけ送る）
    seed_started = time.monotonic()
    verified = run_script(DAST_DIR / "seed_verifier.py", verifier, in_app=False, image=image_id)
    seed_seconds = time.monotonic() - seed_started
    failed = [item for item in verified["results"] + verified["repeat"] if not item["ok"]]
    records = restore_records()
    pre_diffs = [row for rows in records.values() for row in rows if row.get("phase") == "pre"]
    post_records = {name: [row for row in records.get(name, []) if row.get("phase") == "post"]
                    for name in fixture["state_fixation"]["jobs"]}
    record_issues, record_summary = evaluate_records(verified["sent"], post_records, seed_effects(fixture, ids))
    if pre_diffs:
        record_issues.append(f"pre-processing differences: {len(pre_diffs)}")
    state = run_script(loader, dict(payload, mode="check", ids=ids), in_app=True, image=image_id)["state"]
    state_problems = compare_state(expected_state(fixture, ids), state)
    verify_after_seeds = restorer_verify()
    counts_after_seeds = current_relay_counts()
    # (5) 再投入して (1) と同じ ID、基準スナップショットの再生成が (2) と同じであることを確認し、基準化する
    reloaded = run_script(loader, dict(payload, mode="load"), in_app=True, image=image_id)["ids"]
    regenerated = baseline_text(build_baseline(fixture, reloaded))
    restorer_rebaselined = start_restorer(image_id, secret, fixture, restart=True)
    verify_after_reload = restorer_verify()
    # (6) 中継の件数（復元の失敗・前処理の差分・待ち時間超過が0、失敗ラッチなし）を確認し、中継を再起動する
    relay_problems = relay_failures(counts_after_seeds)
    relay_id = restart_relay()
    counts_after_restart = current_relay_counts()
    listener_rows = (counts_after_seeds or {}).get("listeners", {})
    timing = {
        listener: {
            "serialized_requests": row.get("serialized_requests", 0),
            "average_processing_seconds": round(row["processing_seconds_total"] / row["serialized_requests"], 4)
            if row.get("serialized_requests") else None,
            "processing_max_seconds": row.get("processing_max_seconds"),
            "wait_max_seconds": row.get("wait_max_seconds"),
        }
        for listener, row in listener_rows.items() if listener != "8080"
    }
    summary = {
        "image": tag,
        "checked_requests": len(verified["results"]),
        "repeated_checks": len(verified["repeat"]),
        "failed_requests": failed,
        "state_problems": state_problems,
        "restore_record_problems": record_issues,
        "restore_record_summary": record_summary,
        "ids_stable": reloaded == ids,
        "baseline_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "baseline_regenerated_identical": regenerated == text,
        "restorer_ready": restorer_ready,
        "restorer_rebaselined": restorer_rebaselined,
        "verify_after_seeds": verify_after_seeds,
        "verify_after_reload": verify_after_reload,
        "relay_counts_after_check": counts_after_seeds,
        "relay_problems": relay_problems,
        "relay_id_after_restart": relay_id,
        "relay_counts_after_restart": counts_after_restart,
        "seed_check_seconds": round(seed_seconds, 2),
        "per_request_timing": timing,
        "prepare_seconds": round(time.monotonic() - started, 2),
    }
    summary["evidence"] = save_evidence("prepare-check", summary)
    if (failed or state_problems or record_issues or reloaded != ids or regenerated != text or relay_problems
            or not verify_after_seeds.get("match") or not verify_after_reload.get("match")
            or relay_failures(counts_after_restart) or (counts_after_restart or {}).get("relay_id") != relay_id):
        keys = ("failed_requests", "state_problems", "restore_record_problems", "ids_stable",
                "baseline_regenerated_identical", "relay_problems", "verify_after_seeds", "verify_after_reload")
        raise PrepareError("TEST_ERROR", json.dumps({k: summary[k] for k in keys}, ensure_ascii=False)[:4000])
    return summary


# trace: DES-010
def latest_evidence(prefix: str) -> Path | None:
    files = sorted(EVIDENCE.glob(prefix + "-*.json"), key=lambda path: path.stat().st_mtime)
    return files[-1] if files else None


# trace: DES-010
def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# trace: DES-010
def collect(summary_path: str | None) -> dict:
    """共通Runnerの実行後の件数収集と読取り専用の照合（S⑧）。非公開の証跡へ保存し、公開の要約には件数・真偽・
    識別子・sha256 だけを書く（.dast-private/evidence は共通Runnerの入力 hash の対象外）。"""

    counts = current_relay_counts()
    logged = relay_counts()
    relay_ready_rows = log_lines(RELAY_CONTAINER, "DAST_RELAY_READY")
    records = restore_records(since_last_ready=True)
    restorer_stats = {}
    for name, rows in records.items():
        posts = [row for row in rows if row.get("phase") == "post"]
        restorer_stats[name] = {
            "post_records": len(posts),
            "post_failures": sum(1 for row in posts if not row.get("ok")),
            "pre_diffs": sum(1 for row in rows if row.get("phase") == "pre"),
            "deleted_orders": sum(int(row.get("deleted_orders", 0)) for row in posts),
            "orders_created_structure_ok": sum(
                1 for row in posts if row.get("orders", {}).get("orders_created")
                and row["orders"].get("items_match_cart") and row["orders"].get("status_created")
                and row["orders"].get("shipping_matches_seed")),
            "orders_created_total": sum(int(row.get("orders", {}).get("orders_created", 0)) for row in posts),
        }
    verification = restorer_verify()
    prepared = latest_evidence("prepare-check")
    prepared_value = json.loads(prepared.read_text(encoding="utf-8")) if prepared else {}
    current_id = (counts or {}).get("relay_id")
    private = {
        "relay_counts_file": counts,
        "relay_counts_last_logged": logged,
        "relay_ready_lines": relay_ready_rows,
        "restorer_stats": restorer_stats,
        "restorer_ready_lines": log_lines(RESTORER_CONTAINER, "DAST_RESTORER_READY"),
        "read_only_verification": verification,
        "prepare_evidence": prepared.relative_to(ROOT).as_posix() if prepared else None,
        "relay_id_after_prepare_restart": prepared_value.get("relay_id_after_restart"),
    }
    evidence = save_evidence("state-fixation-collect", private)
    evidence_path = ROOT / evidence
    criteria = {
        "restore_failures_zero": bool(counts) and all(
            not row.get("restore_failures") for row in counts.get("listeners", {}).values())
        and all(not row["post_failures"] for row in restorer_stats.values()),
        "pre_diffs_zero": bool(counts) and all(not row.get("pre_diffs") for row in counts.get("listeners", {}).values())
        and all(not row["pre_diffs"] for row in restorer_stats.values()),
        "lock_timeouts_zero": bool(counts) and all(
            not row.get("lock_timeouts") for row in counts.get("listeners", {}).values()),
        "failure_latch_not_set": bool(counts) and not counts.get("latched"),
        "latched_rejections_zero": bool(counts) and all(
            not row.get("latched_rejections") for row in counts.get("listeners", {}).values()),
        "final_read_only_verification_match": bool(verification.get("match")),
        "relay_id_matches_prepare_restart": bool(current_id) and current_id == prepared_value.get(
            "relay_id_after_restart"),
    }
    result = {
        "criteria": criteria,
        "completion_criteria_met": all(criteria.values()),
        "relay_id": current_id,
        "relay_id_after_prepare_restart": prepared_value.get("relay_id_after_restart"),
        "relay": counts,
        "restorer": restorer_stats,
        "read_only_verification": verification,
        "prepare_per_request_timing": prepared_value.get("per_request_timing"),
        "private_evidence": {"path": evidence, "sha256": file_sha256(evidence_path)},
        "prepare_evidence": {"path": private["prepare_evidence"],
                             "sha256": file_sha256(prepared) if prepared else None},
    }
    if summary_path:
        write_summary(ROOT / summary_path, result)
    return result


# trace: DES-010
def write_summary(path: Path, result: dict) -> None:
    """公開の要約（reports/integration-test/dynamic-security/state-fixation-summary.json）を書く。Runner の
    case_results・execution_summary・verification は変更しない補足の証跡。"""

    receipt = json.loads(VERIFICATION.read_text(encoding="utf-8")) if VERIFICATION.is_file() else {}
    value = {
        "schema_version": 1,
        "workflow_profile": "SPEC_DRIVEN_DESIGN",
        "run_id": receipt.get("run_id"),
        "execution_round": receipt.get("execution_round"),
        "design_reference": "docs/architecture/test-strategy.md DES-010 動的診断の実施方式 状態の固定 S⑦・S⑧",
        "generated_by": "app/tests/dast/prepare_dast.py --collect-relay-counts",
        "verification": {
            "path": VERIFICATION.relative_to(ROOT).as_posix(),
            "sha256": file_sha256(VERIFICATION) if VERIFICATION.is_file() else None,
            "status": receipt.get("status"),
            "result_source": receipt.get("result_source"),
            "diagnosis_executed": receipt.get("diagnosis_executed"),
            "scan_sha256": (receipt.get("scan") or {}).get("sha256"),
            "input_state_sha256": (receipt.get("input_state") or {}).get("sha256"),
        },
        "relay_id": result["relay_id"],
        "relay_id_after_prepare_restart": result["relay_id_after_prepare_restart"],
        "relay_counts": result["relay"],
        "restorer_post_processing": result["restorer"],
        "read_only_verification": result["read_only_verification"],
        "prepare_per_request_timing": result["prepare_per_request_timing"],
        "completion_criteria": result["criteria"],
        "completion_criteria_met": result["completion_criteria_met"],
        "private_evidence": result["private_evidence"],
        "prepare_evidence": result["prepare_evidence"],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    if value["run_id"] and value["execution_round"]:
        history = path.parent / "state-fixation" / value["run_id"] / f"round-{value['execution_round']}.json"
        history.parent.mkdir(parents=True, exist_ok=True)
        history.write_text(text, encoding="utf-8", newline="\n")


# trace: DES-010
def teardown() -> None:
    for name in (RESTORER_CONTAINER, RELAY_CONTAINER, APP_CONTAINER, DB_CONTAINER):
        existing = inspect("container", name)
        if existing is not None and existing["Config"].get("Labels", {}).get(LABEL_KEY) == "1":
            docker("rm", "-f", name, timeout=120)
    for name in (STATE_NETWORK, NETWORK):
        network = inspect("network", name)
        if network is not None and network.get("Labels", {}).get(LABEL_KEY) == "1":
            docker("network", "rm", name, timeout=60)


# trace: DES-010
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect-relay-counts", action="store_true",
                        help="中継の件数・後処理の記録・読取り専用の照合を private 証跡へ保存する（S⑧）")
    parser.add_argument("--summary", help="公開の要約の出力先（--collect-relay-counts と併用）")
    parser.add_argument("--teardown", action="store_true", help="診断専用のコンテナ・ネットワークを削除する")
    args = parser.parse_args()
    try:
        if args.collect_relay_counts:
            result = collect(args.summary)
            print(json.dumps({key: result[key] for key in ("criteria", "completion_criteria_met", "relay_id",
                                                           "private_evidence")}, ensure_ascii=False))
            return 0 if result["completion_criteria_met"] else 1
        if args.teardown:
            teardown()
            print(json.dumps({"teardown": "DONE"}))
            return 0
        summary = prepare()
    except PrepareError as error:
        print(json.dumps({"status": "ERROR", "category": error.category, "error": str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps({"status": "PASS", "summary": {key: summary[key] for key in (
        "image", "checked_requests", "repeated_checks", "ids_stable", "baseline_sha256", "relay_id_after_restart",
        "per_request_timing", "prepare_seconds", "evidence")}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
