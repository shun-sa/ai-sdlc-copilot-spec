# trace: DES-010
"""DAST 送信トークン再取得中継（試験側。DES-010「テスト設計方針」の動的診断の実施方式、規則①〜⑧と S①〜S⑧）。

Python 標準ライブラリだけで実装する逆プロキシ。診断用 app と同じ --internal ネットワーク上のコンテナで動かし、
受付（待受けポート）を job 区分ごとに固定する（起動時の --listener 引数。要求の内容から job・利用者を推定しない）。

- 規則②〜⑦：ZAP から届いた画面の更新POST（application/x-www-form-urlencoded、/api/ 以外、csrfmiddlewaretoken
  または submission_token を含む）だけについて、同じ要求の Cookie で操作元のフォーム画面を GET して両トークンの
  最新値を取得し、正規の形式の値だけを置き換えて app へ転送する。それ以外の要求・すべての応答は変更せずに転送する。
  BUYER-API の受付（トークン処理なし）では両トークンの取得・置換を行わない。
- S①〜S③（購入者 job の受付だけ）：受付ごとの排他で要求を1件ずつ処理し、転送の前後に診断状態復元サービスへ
  job 名と前／後の区分だけを送る（復元サービスは別の --internal の状態ネットワーク上にあり、
  ZAP・app から到達できない）。
- S⑦：前処理の差分・前処理／後処理の失敗・復元サービスへの接続不可・排他の待ち時間超過のいずれかで、当該要求に固定の
  503 を返し失敗ラッチを設定する。失敗ラッチ設定後は全受付の以後の全要求に、トークン取得・前処理・転送を行わず固定の
  503 を返す。解除の手段は公開せず、中継の再起動でだけ初期化される。
- 規則⑧・S⑧：件数（受付ごと）と起動ごとの識別子だけを、一定の間隔と失敗の発生時に標準出力の件数行として出力し、
  コンテナ内の件数ファイルにも書く。本文・Cookie・トークン値・攻撃文字列・配送先の値を出力しない。

製品コード・DB・秘密値を読み込まない。製品イメージ・製品 compose へは組み込まず、診断環境の起動時に読み取り専用で
マウントする。
"""

from __future__ import annotations

import argparse
import html
import http.client
import json
import os
import re
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote_plus

CSRF_NAME = "csrfmiddlewaretoken"
SUBMISSION_NAME = "submission_token"
SESSION_COOKIE = "sessionid"
CSRF_COOKIE = "csrftoken"
# 規則⑤：置換対象とする正規の形式（攻撃文字列を含む値・欠落した項目はそのまま転送する）
CSRF_FORMAT = re.compile(r"\A(?:[A-Za-z0-9]{32}|[A-Za-z0-9]{64})\Z")
SUBMISSION_FORMAT = re.compile(r"\A[0-9a-f]{32}\Z")
FALLBACK_SOURCE = "/register/"
HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-connection",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}
# 規則③：IF-028 の表で操作元となる GET 画面
SOURCES = [
    (re.compile(r"\A/cart/(?:items/[^/]+/(?:quantity|delete)|coupon(?:/delete)?)\Z"), lambda m: "/cart/"),
    (re.compile(r"\A/checkout/\Z"), lambda m: "/checkout/"),
    (re.compile(r"\A/orders/[^/]+/payment/\Z"), lambda m: m.group(0)),
    (re.compile(r"\A(/orders/[^/]+/)cancel\Z"), lambda m: m.group(1)),
    (re.compile(r"\A(/admin/orders/[^/]+/)(?:shipment|delivery|cancel)\Z"), lambda m: m.group(1)),
    (re.compile(r"\A(/products/[^/]+/)cart-items\Z"), lambda m: m.group(1)),
    (re.compile(r"\A/(?:login|register)/\Z"), lambda m: m.group(0)),
    (re.compile(r"\A/logout/\Z"), lambda m: "/"),
]
FORM_PATTERN = re.compile(r"<form\b([^>]*)>(.*?)</form>", re.S | re.I)
ACTION_PATTERN = re.compile(r'\baction="([^"]*)"', re.I)
CSRF_FIELD = re.compile(r'name="csrfmiddlewaretoken" value="([A-Za-z0-9]+)"')
SUBMISSION_FIELD = re.compile(r'name="submission_token" value="([0-9a-f]{32})"')
JOB_NAME = re.compile(r"\A[A-Z]+-(?:SCREEN|API)\Z")
RELAY_ID = uuid.uuid4().hex
LATCH = threading.Event()


# trace: DES-010
class Counters:
    """受付ごとの件数だけの記録（規則⑧・S⑧）。本文・値は持たない。"""

    NAMES = (
        "requests",
        "form_posts",
        "csrf_replaced",
        "submission_replaced",
        "cookie_completed",
        "fallback_source_used",
        "token_fetch_failed",
        "irregular_value_kept",
        "upstream_errors",
        "latched_rejections",
        "serialized_requests",
        "pre_diffs",
        "restore_failures",
        "lock_timeouts",
        "deleted_orders",
        "wait_over_1s",
        "client_disconnects",
    )
    MAXIMA = ("wait_max_seconds", "processing_max_seconds")
    TOTALS = ("processing_seconds_total",)

    # trace: DES-010
    def __init__(self):
        self._lock = threading.Lock()
        self._values: dict[str, dict] = {}
        self._latch_kind: str | None = None
        self._dirty = True
        self._failed = False

    # trace: DES-010
    def register(self, listener: str) -> None:
        with self._lock:
            row = dict.fromkeys(self.NAMES, 0)
            row.update(dict.fromkeys(self.MAXIMA + self.TOTALS, 0.0))
            self._values[listener] = row

    # trace: DES-010
    def add(self, listener: str, name: str, amount: int = 1) -> None:
        with self._lock:
            self._values[listener][name] += amount
            self._dirty = True

    # trace: DES-010
    def peak(self, listener: str, name: str, value: float) -> None:
        with self._lock:
            row = self._values[listener]
            if value > row[name]:
                row[name] = round(value, 4)
            self._dirty = True

    # trace: DES-010
    def total(self, listener: str, name: str, value: float) -> None:
        with self._lock:
            self._values[listener][name] = round(self._values[listener][name] + value, 4)
            self._dirty = True

    # trace: DES-010
    def fail(self, listener: str, kind: str) -> None:
        """失敗を計上して失敗ラッチを設定する（S⑦）。最初の失敗の区分だけを残す。"""

        with self._lock:
            self._values[listener][kind] += 1
            if self._latch_kind is None:
                self._latch_kind = kind
            self._dirty = True
            self._failed = True
        LATCH.set()

    # trace: DES-010
    def snapshot(self) -> tuple[dict, bool, bool]:
        with self._lock:
            dirty, failed = self._dirty, self._failed
            self._dirty = False
            self._failed = False
            value = {
                "relay_id": RELAY_ID,
                "latched": LATCH.is_set(),
                "latch_kind": self._latch_kind,
                "listeners": {name: dict(row) for name, row in self._values.items()},
            }
            return value, dirty, failed


COUNTERS = Counters()
# 標準出力の行（READY・件数行）は複数のスレッドから書くため、1行を1回の書込みで改行まで出し、行の混在を防ぐ
# （print は本文と改行を別々に書くため、READY 行が件数行の末尾へ連結され準備の READY 検出が失敗した。TD-IT-17）
OUTPUT_LOCK = threading.Lock()


# trace: DES-010
def emit(marker: str, value: dict) -> None:
    line = marker + " " + json.dumps(value, sort_keys=True) + "\n"
    with OUTPUT_LOCK:
        sys.stdout.write(line)
        sys.stdout.flush()


# trace: DES-010
def source_for(path: str) -> str:
    """更新POSTのパスから操作元の GET 画面のパスを決める（該当なしは代替の取得元）。"""

    for pattern, build in SOURCES:
        match = pattern.match(path)
        if match:
            return build(match)
    return FALLBACK_SOURCE


# trace: DES-010
def parse_cookie(value: str | None) -> list[tuple[str, str]]:
    pairs = []
    for part in (value or "").split(";"):
        name, sep, item = part.strip().partition("=")
        if sep and name:
            pairs.append((name, item))
    return pairs


# trace: DES-010
def set_cookie_pairs(headers: list[str]) -> list[tuple[str, str]]:
    """応答の Set-Cookie から名前と値を取り出す（削除の指示は除く）。"""

    pairs = []
    for header in headers:
        first = header.split(";", 1)[0].strip()
        name, sep, value = first.partition("=")
        if sep and name and value and "max-age=0" not in header.lower():
            pairs.append((name, value))
    return pairs


# trace: DES-010
def extract_tokens(text: str, action_path: str) -> tuple[str, str] | None:
    """要求のパスと action が一致するフォーム、無ければ両トークンを持つ任意のフォームの値を返す。"""

    candidates = []
    for attributes, body in FORM_PATTERN.findall(text):
        csrf = CSRF_FIELD.search(body)
        submission = SUBMISSION_FIELD.search(body)
        if not csrf or not submission:
            continue
        action = ACTION_PATTERN.search(attributes)
        action_value = html.unescape(action.group(1)).split("?", 1)[0] if action else ""
        candidates.append((action_value == action_path, csrf.group(1), submission.group(1)))
    if not candidates:
        return None
    candidates.sort(key=lambda item: not item[0])
    _matched, csrf, submission = candidates[0]
    return csrf, submission


# trace: DES-010
def replace_tokens(body: bytes, csrf: str, submission: str, listener: str) -> bytes:
    """正規の形式の両トークンの値だけを置き換える。他の項目は元のバイト列のまま残す。"""

    parts = body.split(b"&")
    for index, part in enumerate(parts):
        name, sep, value = part.partition(b"=")
        if not sep:
            continue
        decoded_name = unquote_plus(name.decode("latin-1"))
        decoded_value = unquote_plus(value.decode("latin-1"))
        if decoded_name == CSRF_NAME:
            if CSRF_FORMAT.match(decoded_value):
                parts[index] = name + b"=" + csrf.encode("ascii")
                COUNTERS.add(listener, "csrf_replaced")
            else:
                COUNTERS.add(listener, "irregular_value_kept")
        elif decoded_name == SUBMISSION_NAME:
            if SUBMISSION_FORMAT.match(decoded_value):
                parts[index] = name + b"=" + submission.encode("ascii")
                COUNTERS.add(listener, "submission_replaced")
            else:
                COUNTERS.add(listener, "irregular_value_kept")
    return b"&".join(parts)


# trace: DES-010
def has_token_field(body: bytes) -> bool:
    for part in body.split(b"&"):
        name = unquote_plus(part.partition(b"=")[0].decode("latin-1"))
        if name in (CSRF_NAME, SUBMISSION_NAME):
            return True
    return False


# trace: DES-010
class Restorer:
    """診断状態復元サービスへの前処理・後処理の要求（job 名と前／後の区分だけを送る。S②・S③）。"""

    host = "restorer"
    port = 8090
    timeout_seconds = 60

    # trace: DES-010
    @classmethod
    def call(cls, job: str, phase: str) -> dict:
        body = json.dumps({"job": job, "phase": phase}).encode("ascii")
        connection = http.client.HTTPConnection(cls.host, cls.port, timeout=cls.timeout_seconds)
        try:
            connection.request("POST", "/", body=body, headers={"Content-Type": "application/json"})
            response = connection.getresponse()
            data = response.read()
            value = json.loads(data.decode("utf-8")) if data else {}
            if response.status != 200 or not isinstance(value, dict):
                return {"ok": False, "kind": "restore_failures"}
            return value
        except (OSError, http.client.HTTPException, ValueError):
            return {"ok": False, "kind": "restore_failures"}
        finally:
            connection.close()


# trace: DES-010
class RelayHandler(BaseHTTPRequestHandler):
    """全メソッドを転送し、対象の画面更新POSTだけ両トークンを置き換える。購入者 job の受付は状態の固定を行う。"""

    protocol_version = "HTTP/1.1"
    upstream_host = "app"
    upstream_port = 8000
    timeout_seconds = 120
    lock_timeout_seconds = 120.0

    # trace: DES-010
    def log_message(self, format, *args):
        """要求行（攻撃文字列を含みうる）を出力しない。"""

    # trace: DES-010
    @property
    def listener(self) -> str:
        return self.server.listener_name

    # trace: DES-010
    def _fetch(self, path: str, host: str, cookie: str | None) -> tuple[int, str, list[str]]:
        """取得元の GET（Host と Cookie だけを付け、リダイレクトを追わない。規則④）。"""

        connection = http.client.HTTPConnection(self.upstream_host, self.upstream_port, timeout=self.timeout_seconds)
        try:
            connection.putrequest("GET", path, skip_host=True, skip_accept_encoding=True)
            connection.putheader("Host", host)
            if cookie:
                connection.putheader("Cookie", cookie)
            connection.endheaders()
            response = connection.getresponse()
            data = response.read()
            return response.status, data.decode("utf-8", "replace"), response.headers.get_all("Set-Cookie") or []
        finally:
            connection.close()

    # trace: DES-010
    def _refresh(self, path: str, body: bytes, headers: list[tuple[str, str]]):
        listener = self.listener
        COUNTERS.add(listener, "form_posts")
        host = next((value for name, value in headers if name.lower() == "host"), "")
        cookie_header = next((value for name, value in headers if name.lower() == "cookie"), None)
        pairs = parse_cookie(cookie_header)
        has_session = any(name == SESSION_COOKIE for name, _value in pairs)
        fetch_cookie = cookie_header if has_session else None
        tokens = None
        new_cookies: list[tuple[str, str]] = []
        for index, source in enumerate((source_for(path), FALLBACK_SOURCE)):
            if index == 1:
                COUNTERS.add(listener, "fallback_source_used")
            try:
                status, text, set_cookies = self._fetch(source, host, fetch_cookie)
            except (OSError, http.client.HTTPException):
                COUNTERS.add(listener, "upstream_errors")
                continue
            tokens = extract_tokens(text, path) if status == 200 else None
            if tokens:
                new_cookies = set_cookie_pairs(set_cookies)
                break
        if not tokens:
            COUNTERS.add(listener, "token_fetch_failed")
            return body, headers
        if not has_session:
            # 規則⑥：画面セッションの Cookie が無い要求は、取得元の応答の Set-Cookie を転送する POST に設定する
            kept = [(name, value) for name, value in pairs if name not in (SESSION_COOKIE, CSRF_COOKIE)]
            issued = [(name, value) for name, value in new_cookies if name in (SESSION_COOKIE, CSRF_COOKIE)]
            merged = "; ".join(f"{name}={value}" for name, value in kept + issued)
            headers = [(name, value) for name, value in headers if name.lower() != "cookie"]
            if merged:
                headers.append(("Cookie", merged))
            COUNTERS.add(listener, "cookie_completed")
        return replace_tokens(body, tokens[0], tokens[1], listener), headers

    # trace: DES-010
    def _forward(self, body: bytes, length: int, headers: list[tuple[str, str]]):
        """app へ転送し (status, reason, headers, data) を返す。接続できない場合は None。"""

        connection = http.client.HTTPConnection(self.upstream_host, self.upstream_port, timeout=self.timeout_seconds)
        try:
            connection.putrequest(self.command, self.path, skip_host=True, skip_accept_encoding=True)
            for name, value in headers:
                if name.lower() != "content-length":
                    connection.putheader(name, value)
            if body or length or self.command in ("POST", "PUT", "PATCH"):
                connection.putheader("Content-Length", str(len(body)))
            connection.endheaders(body or None)
            response = connection.getresponse()
            data = response.read()
            return response.status, response.reason, response.getheaders(), data
        except (OSError, http.client.HTTPException):
            COUNTERS.add(self.listener, "upstream_errors")
            return None
        finally:
            connection.close()

    # trace: DES-010
    def _send(self, status: int, reason: str, headers: list[tuple[str, str]], data: bytes) -> None:
        """規則⑦：応答（ステータス、ヘッダー、Set-Cookie、本文）は変更せずに返す（転送の枠組みだけ付け直す）。"""

        try:
            self.send_response_only(status, reason)
            for name, value in headers:
                if name.lower() not in HOP_BY_HOP and name.lower() != "content-length":
                    self.send_header(name, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except OSError:
            # ZAP 側の切断（応答待ちの打切り）。処理と状態の復元は完了しているため失敗にしない
            COUNTERS.add(self.listener, "client_disconnects")
            self.close_connection = True

    # trace: DES-010
    def _unavailable(self) -> None:
        """S⑦：固定の 503（本文なし）。"""

        self._send(503, "Service Unavailable", [], b"")

    # trace: DES-010
    def _transfer(self, body: bytes, length: int, headers: list[tuple[str, str]]):
        path_only = self.path.split("?", 1)[0]
        content_type = (self.headers.get("Content-Type") or "").lower()
        if (
            self.server.token_refresh
            and self.command == "POST"
            and content_type.startswith("application/x-www-form-urlencoded")
            and not (path_only == "/api" or path_only.startswith("/api/"))
            and has_token_field(body)
        ):
            body, headers = self._refresh(path_only, body, headers)
        return self._forward(body, length, headers)

    # trace: DES-010
    def _serialized(self, body: bytes, length: int, headers: list[tuple[str, str]], arrived: float):
        """S①〜S③：受付の排他の中で、前処理→トークン取得・転送→後処理を1区間として行う。"""

        listener, job, lock = self.listener, self.server.job, self.server.lock
        acquired = lock.acquire(timeout=self.lock_timeout_seconds)
        waited = time.monotonic() - arrived
        COUNTERS.peak(listener, "wait_max_seconds", waited)
        if waited >= 1.0:
            COUNTERS.add(listener, "wait_over_1s")
        if not acquired:
            COUNTERS.fail(listener, "lock_timeouts")
            return None
        try:
            if LATCH.is_set():
                COUNTERS.add(listener, "latched_rejections")
                return None
            started = time.monotonic()
            COUNTERS.add(listener, "serialized_requests")
            pre = Restorer.call(job, "pre")
            if not pre.get("ok"):
                COUNTERS.fail(listener, "pre_diffs" if pre.get("kind") == "pre_diff" else "restore_failures")
                return None
            response = self._transfer(body, length, headers)
            post = Restorer.call(job, "post")
            if not post.get("ok"):
                COUNTERS.fail(listener, "restore_failures")
                return None
            COUNTERS.add(listener, "deleted_orders", int(post.get("deleted_orders", 0)))
            elapsed = time.monotonic() - started
            COUNTERS.total(listener, "processing_seconds_total", elapsed)
            COUNTERS.peak(listener, "processing_max_seconds", elapsed)
            return response if response is not None else (502, "Bad Gateway", [], b"")
        finally:
            lock.release()

    # trace: DES-010
    def _relay(self):
        arrived = time.monotonic()
        listener = self.listener
        COUNTERS.add(listener, "requests")
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length > 0 else b""
        if LATCH.is_set():
            COUNTERS.add(listener, "latched_rejections")
            self._unavailable()
            return
        headers = [(name, value) for name, value in self.headers.items() if name.lower() not in HOP_BY_HOP]
        if self.server.job:
            response = self._serialized(body, length, headers, arrived)
            if response is None:
                self._unavailable()
                return
        else:
            response = self._transfer(body, length, headers)
            if response is None:
                response = (502, "Bad Gateway", [], b"")
        self._send(*response)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = _relay


# trace: DES-010
def report_counters(interval: float, counts_file: str) -> None:
    """件数をコンテナ内の件数ファイルへ1秒ごとに、標準出力へ報告間隔ごと・失敗の発生時に書く（本文・値は書かない）。"""

    last_print = 0.0
    pending_print = True
    while True:
        values, dirty, failed = COUNTERS.snapshot()
        if dirty:
            temporary = counts_file + ".tmp"
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump(values, handle, sort_keys=True)
            os.replace(temporary, counts_file)
            pending_print = True
        now = time.monotonic()
        if pending_print and (failed or now - last_print >= interval):
            emit("DAST_RELAY_COUNTS", values)
            last_print = now
            pending_print = False
        time.sleep(1.0)


# trace: DES-010
def parse_listener(value: str) -> tuple[int, str | None, bool]:
    """PORT:JOB:MODE（JOB は SHARED または購入者 job 名、MODE は tokens または plain）。"""

    port, job, mode = value.split(":")
    if job != "SHARED" and not JOB_NAME.match(job):
        raise argparse.ArgumentTypeError("invalid job name")
    if mode not in ("tokens", "plain"):
        raise argparse.ArgumentTypeError("invalid listener mode")
    return int(port), (None if job == "SHARED" else job), mode == "tokens"


# trace: DES-010
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--listen", default="0.0.0.0")
    parser.add_argument("--listener", action="append", type=parse_listener, required=True)
    parser.add_argument("--upstream", default="app:8000")
    parser.add_argument("--restorer", default="restorer:8090")
    parser.add_argument("--lock-timeout-seconds", type=float, default=120.0)
    parser.add_argument("--report-seconds", type=float, default=15.0)
    parser.add_argument("--counts-file", default="/tmp/dast-relay-counts.json")
    args = parser.parse_args()
    host, _sep, port = args.upstream.partition(":")
    RelayHandler.upstream_host = host
    RelayHandler.upstream_port = int(port or 80)
    RelayHandler.lock_timeout_seconds = args.lock_timeout_seconds
    restorer_host, _sep, restorer_port = args.restorer.partition(":")
    Restorer.host = restorer_host
    Restorer.port = int(restorer_port or 80)
    servers = []
    for port_number, job, token_refresh in args.listener:
        server = ThreadingHTTPServer((args.listen, port_number), RelayHandler)
        server.daemon_threads = True
        server.listener_name = str(port_number)
        server.job = job
        server.token_refresh = token_refresh
        server.lock = threading.Lock() if job else None
        COUNTERS.register(server.listener_name)
        servers.append(server)
    threading.Thread(target=report_counters, args=(args.report_seconds, args.counts_file), daemon=True).start()
    for server in servers[1:]:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    listeners = {server.listener_name: server.job or "SHARED" for server in servers}
    emit("DAST_RELAY_READY", {"relay_id": RELAY_ID, "listeners": listeners})
    servers[0].serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
