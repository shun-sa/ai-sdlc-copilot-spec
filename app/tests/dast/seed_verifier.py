# trace: DES-010
"""診断環境の preflight の事前確認（DES-010 動的診断の実施方式・preflight の正常判定）。

prepare_dast.py が本ファイルと runtime の要求定義を標準入力で、診断用 --internal ネットワーク上の使い捨てコンテナ
（app イメージの Python）へ渡して実行する。共通 worker と同じ順序で auth_probe・各対象・各 seed を送り、
正常 status と固有の本文を確認する。共通 worker が検査しない PRG の 302 は、遷移先が IF-028 の成功時の遷移先であり
/login/ への誤遷移でないことをここで確認する。ログイン済み job は画面のフォーム認証（トークン中継経由）・API の JSON
認証で本人としてログインする。応答本文・Cookie・トークン・資格情報は出力しない。
"""

from __future__ import annotations

import http.client
import json
import re
from urllib.parse import urlencode, urlsplit

RESULT_MARKER = "DAST_RESULT "


# trace: DES-010
def parse_raw(raw: str) -> tuple[str, str, list[tuple[str, str]], bytes]:
    head, _sep, body = raw.partition("\r\n\r\n")
    lines = head.split("\r\n")
    method, path, _version = lines[0].split(" ", 2)
    headers = []
    for line in lines[1:]:
        name, _colon, value = line.partition(":")
        headers.append((name.strip(), value.strip()))
    return method, path, headers, body.encode("utf-8")


# trace: DES-010
class Client:
    """1 job 分の HTTP 送信（ログイン済み画面 job は Cookie、API job は Bearer を保持する）。"""

    # trace: DES-010
    def __init__(self, base_url: str, log: list | None = None):
        parsed = urlsplit(base_url)
        self.host = parsed.hostname
        self.port = parsed.port or 80
        self.netloc = parsed.netloc
        self.cookies: dict[str, str] | None = None
        self.token: str | None = None
        self.log = log if log is not None else []
        self.label = ""

    # trace: DES-010
    def send(self, method, path, headers, body):
        # 送信した要求の順序（購入者 job の受付では、各要求の後処理の記録と順序で対応付ける。S⑧）
        self.log.append(self.label or f"{method} {path.split('?', 1)[0]}")
        connection = http.client.HTTPConnection(self.host, self.port, timeout=120)
        try:
            connection.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            for name, value in headers:
                if name.lower() not in ("content-length", "cookie", "authorization"):
                    connection.putheader(name, value)
            if self.cookies:
                connection.putheader("Cookie", "; ".join(f"{k}={v}" for k, v in self.cookies.items()))
            if self.token:
                connection.putheader("Authorization", "Bearer " + self.token)
            if body or method in ("POST", "PUT", "PATCH"):
                connection.putheader("Content-Length", str(len(body)))
            connection.endheaders(body or None)
            response = connection.getresponse()
            data = response.read()
            if self.cookies is not None:
                for header in response.headers.get_all("Set-Cookie") or []:
                    first = header.split(";", 1)[0]
                    name, _sep, value = first.partition("=")
                    if not value or "max-age=0" in header.lower():
                        self.cookies.pop(name.strip(), None)
                    else:
                        self.cookies[name.strip()] = value
            return response.status, response.getheader("Location") or "", data.decode("utf-8", "replace")
        finally:
            connection.close()

    # trace: DES-010
    def send_raw(self, raw):
        method, path, headers, body = parse_raw(raw)
        return self.send(method, path, headers, body)


# trace: DES-010
def login(client: Client, job: dict, credential: dict, placeholders: dict) -> tuple[bool, str]:
    host = [("Host", client.netloc)]
    if job["name"].endswith("-SCREEN"):
        client.cookies = {}
        client.label = "LOGIN-PAGE"
        status, _location, _text = client.send("GET", "/login/", host, b"")
        client.label = ""
        if status != 200:
            return False, f"login page status {status}"
        body = urlencode(
            [
                ("csrfmiddlewaretoken", placeholders["csrf"]),
                ("submission_token", placeholders["submission"]),
                ("next", ""),
                ("email", credential["email"]),
                ("password", credential["password"]),
            ]
        ).encode("ascii")
        headers = host + [("Content-Type", "application/x-www-form-urlencoded")]
        client.label = "LOGIN"
        status, location, _text = client.send("POST", "/login/", headers, body)
        client.label = ""
        expected = "/admin/orders/" if job["role"] == "ADMIN" else "/"
        return status == 302 and location == expected, f"screen login status {status}"
    body = json.dumps({"email": credential["email"], "password": credential["password"]}).encode("utf-8")
    client.label = "LOGIN"
    status, _location, text = client.send("POST", "/api/auth/login", host + [("Content-Type", "application/json")],
                                          body)
    client.label = ""
    if status != 200:
        return False, f"api login status {status}"
    client.token = json.loads(text)["token"]
    return True, "api login"


# trace: DES-010
def check(client: Client, job_name: str, item_id: str, request: dict, locations: dict) -> dict:
    client.label = item_id
    status, location, text = client.send_raw(request["request"])
    client.label = ""
    problems = []
    if status not in request["expected_status"]:
        problems.append(f"status {status}")
    if not re.search(request["response_regex"], text):
        problems.append("body marker")
    expected_location = locations.get(f"{job_name}|{item_id}")
    if status in (301, 302, 303):
        if expected_location is None:
            problems.append("unexpected redirect")
        elif not re.fullmatch(expected_location, location):
            problems.append("redirect target differs (wrong transition or /login/)")
    elif expected_location is not None:
        problems.append("expected PRG redirect missing")
    return {"job": job_name, "id": item_id, "status": status, "ok": not problems, "problems": problems}


# trace: DES-010
def normalized(text: str, limits: dict, defined_numbers: set) -> object:
    """API の本文から、要求で新たに作られた行の ID・注文番号・日時の項目を除く（DES-010 preflight の反復同一性）。"""

    try:
        value = json.loads(text) if text else None
    except ValueError:
        return text

    # trace: DES-010
    def walk(item):
        if isinstance(item, dict):
            result = {}
            for key, entry in item.items():
                if key == "order_id" and isinstance(entry, int) and entry > limits["order"]:
                    result[key] = "<new-order-id>"
                elif key == "cart_item_id" and isinstance(entry, int) and entry > limits["cart_item"]:
                    result[key] = "<new-cart-item-id>"
                elif key == "order_number" and isinstance(entry, str) and entry not in defined_numbers:
                    result[key] = "<new-order-number>"
                elif key.endswith("_at") and isinstance(entry, str):
                    result[key] = "<datetime>"
                else:
                    result[key] = walk(entry)
            return result
        if isinstance(item, list):
            return [walk(entry) for entry in item]
        return item

    return walk(value)


# trace: DES-010
def repeat(job: dict, payload: dict, log: list) -> list[dict]:
    """購入者 job の状態を変える各 seed を同じ受付へ2回続けて送り、応答の同一性を確かめる（反復同一性）。"""

    client = Client(job["base_url"], log)
    ok, note = login(client, job, payload["credentials"][job["name"]], payload["placeholders"])
    if not ok:
        return [{"job": job["name"], "id": "REPEAT-LOGIN", "ok": False, "problems": [note]}]
    requests = {}
    for target in job["targets"]:
        requests[target["target_id"]] = target
        for seed in target.get("seeds", []):
            requests[seed["surface_id"]] = seed
    limits = payload["limits"]
    numbers = set(payload["defined_order_numbers"])
    results = []
    for item_id in payload["repeat"][job["name"]]:
        request = requests.get(item_id)
        if request is None:
            results.append({"job": job["name"], "id": item_id, "ok": False, "problems": ["seed missing"]})
            continue
        observed = []
        stale = False
        for attempt in (1, 2):
            client.label = f"REPEAT{attempt}:{item_id}"
            status, location, text = client.send_raw(request["request"])
            client.label = ""
            order = re.fullmatch(r"/orders/(\d+)/complete/", location)
            if order:
                # 採番は戻さないため注文IDは回ごとに異なり、基準スナップショットの定義上限IDより大きい
                if int(order.group(1)) > limits["order"]:
                    location = "/orders/<new-order-id>/complete/"
                else:
                    stale = True
            body = "" if job["name"].endswith("-SCREEN") else normalized(text, limits, numbers)
            observed.append({"status": status, "location": location, "body": body})
        problems = []
        if stale:
            problems.append("order ID is not above the definition upper-limit ID")
        if observed[0] != observed[1]:
            problems.append("responses of the two identical requests differ")
        if observed[0]["status"] not in request["expected_status"]:
            problems.append(f"status {observed[0]['status']}")
        expected_location = payload["locations"].get(f"{job['name']}|{item_id}")
        if expected_location is not None and not re.fullmatch(expected_location, observed[0]["location"].replace(
                "<new-order-id>", str(limits["order"] + 1))):
            problems.append("redirect target differs")
        results.append({"job": job["name"], "id": item_id, "ok": not problems, "problems": problems,
                        "statuses": [row["status"] for row in observed]})
    return results


# trace: DES-010
def main(payload: dict) -> None:
    results = []
    logs: dict[str, list] = {}
    for job in payload["jobs"]:
        log = logs.setdefault(job["name"], [])
        client = Client(job["base_url"], log)
        if job["role"] != "ANONYMOUS":
            ok, note = login(client, job, payload["credentials"][job["name"]], payload["placeholders"])
            results.append({"job": job["name"], "id": "LOGIN", "ok": ok, "problems": [] if ok else [note]})
            if not ok:
                continue
        results.append(check(client, job["name"], "AUTH_PROBE", job["auth_probe"], payload["locations"]))
        for target in job["targets"]:
            results.append(check(client, job["name"], target["target_id"], target, payload["locations"]))
            for seed in target.get("seeds", []):
                results.append(check(client, job["name"], seed["surface_id"], seed, payload["locations"]))
    repeated = []
    for job in payload["jobs"]:
        if job["name"] in payload.get("repeat", {}):
            repeated.extend(repeat(job, payload, logs[job["name"]]))
    print(RESULT_MARKER + json.dumps({"results": results, "repeat": repeated, "sent": logs}, sort_keys=True),
          flush=True)
