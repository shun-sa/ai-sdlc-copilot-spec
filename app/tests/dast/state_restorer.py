# trace: DES-010
"""診断状態復元サービス（試験側。DES-010「テスト設計方針」の動的診断の実施方式、状態の固定 S②〜S⑥・S⑧）。

構築済みの診断用 app イメージの Python・Django を流用したコンテナで動かす（追加依存なし、外部から取得しない）。
トークン中継と db だけが参加する別の --internal の状態ネットワークにだけ公開し、ZAP・app からは到達できない。
マウントは .dast-private/state（/state、読取り専用）の1つだけで、本ファイルと定義ファイルは Adapter が同じ内容の写しを
/state/restorer/ へ置いて渡す（Mounts の並び順を決定的にし、共通Runnerの配置の指紋を安定させる）。

- serve：起動時の安全確認（S⑥）の後、基準スナップショット（.dast-private/state/ を読取り専用でマウント）の値で
  S④の範囲を書き直し（基準化）、同じトランザクション内の再読込照合が一致した場合だけ待受けを始める。
  トークン中継から受け付ける要求は job 名（基準スナップショットの購入者 job）と前／後の区分だけとし、他は拒否する。
  - 前処理（S②）：S④の範囲を基準スナップショットと照合し、注文・カート・カート明細の各表の要求前の最大 ID を記録する。
    差分があれば定義状態へ戻したうえで差分（失敗）を返す。
  - 後処理（S③）：作られた注文の構造を記録した後（S⑧。真偽・件数だけ）、当該 job の購入者の行のうち ID が定義上限 ID
    を超える注文（子行は連鎖削除）・カート・カート明細を削除し、定義のカート（値が異なる場合は削除して同じ ID・同じ値で
    再作成）と在庫単位の在庫数量・更新日時を定義値へ戻し、同じトランザクション内で再読込照合する。
    削除する行のすべての ID が要求前の最大 ID を超えることを確かめる。
- verify：読取り専用の照合（S⑧。DB を変更しない）。コンテナ内のコマンドとしてだけ実行できる。

DB の操作は ORM による S④の範囲の行の DELETE・INSERT と在庫単位の UPDATE だけとし、DDL（ALTER TABLE、トリガーの
無効化、session_replication_role の変更、TRUNCATE、シーケンスの変更を含む）と生SQLを実行しない。採番を変更しない。
UPDATE 禁止トリガーの対象表（監査ログ・注文状態履歴）を UPDATE しない。標準出力には件数・真偽・ID・区分だけを書き、
配送先の値・本文・資格情報を書かない。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

PHASES = ("pre", "post")


# trace: DES-010
class RestoreFailure(Exception):
    """後処理・基準化の失敗（S⑦の失敗として中継へ返す）。"""


# trace: DES-010
def setup_django() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    if "/app" not in sys.path:
        sys.path.insert(0, "/app")
    import django

    django.setup()


# trace: DES-010
def safety_problems(fixture: dict, fixture_sha256: str, baseline: dict | None) -> list[str]:
    """起動時の安全確認（S⑥）。満たさない項目の区分だけを返す（値は返さない）。"""

    from django.conf import settings

    problems = []
    production = os.environ.get("MC_ENVIRONMENT", "").strip().lower() == "production"
    if production or settings.MC_ENVIRONMENT != "verification":
        problems.append("environment is production or not verification")
    if os.environ.get("MC_DAST_ISOLATED") != "1":
        problems.append("MC_DAST_ISOLATED marker missing")
    if settings.DEBUG or settings.MC_TEST_HOOKS_ENABLED:
        problems.append("DEBUG or test hooks enabled")
    database = settings.DATABASES["default"]
    expected = fixture["database"]
    if (database["NAME"], database["USER"], database["HOST"]) != (expected["name"], expected["user"], expected["host"]):
        problems.append("not the dedicated diagnostic database")
    if baseline is None:
        problems.append("baseline snapshot missing")
    else:
        jobs = set(fixture.get("state_fixation", {}).get("jobs", {}))
        if baseline.get("database") != expected or set(baseline.get("jobs", {})) != jobs or not jobs:
            problems.append("baseline snapshot does not match the fixture database/jobs")
        if baseline.get("fixture_sha256") != fixture_sha256:
            problems.append("baseline snapshot was not generated from the mounted fixture")
    return problems


# trace: DES-010
def moment(value: str) -> datetime:
    return datetime.fromisoformat(value)


# trace: DES-010
class Scope:
    """1 job 分の S④の範囲（基準スナップショットの値）。"""

    # trace: DES-010
    def __init__(self, name: str, spec: dict, limits: dict, shipping: dict):
        self.name = name
        self.buyer_id = spec["buyer_id"]
        cart = spec["cart"]
        self.cart_id = cart["id"]
        self.cart = {
            "buyer_id": self.buyer_id,
            "status": cart["status"],
            "coupon_id": cart["coupon_id"],
            "created_at": moment(cart["created_at"]),
            "updated_at": moment(cart["updated_at"]),
            "ordered_at": None if cart["ordered_at"] is None else moment(cart["ordered_at"]),
        }
        self.items = [
            {"id": row["id"], "sku_id": row["sku_id"], "quantity": row["quantity"], "added_at": moment(row["added_at"])}
            for row in spec["items"]
        ]
        self.skus = {row["id"]: (row["stock_quantity"], moment(row["updated_at"])) for row in spec["skus"]}
        self.limits = limits
        self.order_lines = sorted((row["sku_id"], row["quantity"]) for row in spec["items"])
        self.shipping = shipping

    # ------------------------------------------------------------ 照合（読取りだけ）

    # trace: DES-010
    def differences(self) -> list[str]:
        """S④の範囲が基準スナップショットと一致しない箇所の区分を返す（読取りだけ）。"""

        from cart.models import Cart, CartItem
        from catalog.models import Sku
        from orders.models import Order

        problems = []
        row = Cart.objects.filter(pk=self.cart_id).values(*self.cart).first()
        if row is None:
            problems.append("cart_missing")
        elif row != self.cart:
            problems.append("cart_values")
        items = list(
            CartItem.objects.filter(cart_id=self.cart_id).order_by("id").values("id", "sku_id", "quantity", "added_at")
        )
        if items != self.items:
            problems.append("cart_items")
        if Cart.objects.filter(buyer_id=self.buyer_id, id__gt=self.limits["cart"]).exists():
            problems.append("extra_carts")
        if CartItem.objects.filter(cart__buyer_id=self.buyer_id, id__gt=self.limits["cart_item"]).exists():
            problems.append("extra_cart_items")
        if Order.objects.filter(buyer_id=self.buyer_id, id__gt=self.limits["order"]).exists():
            problems.append("extra_orders")
        skus = {row["id"]: (row["stock_quantity"], row["updated_at"])
                for row in Sku.objects.filter(pk__in=list(self.skus)).values("id", "stock_quantity", "updated_at")}
        if skus != self.skus:
            problems.append("sku_stock")
        return problems

    # trace: DES-010
    def changes(self) -> dict:
        """後処理の記録（S⑧）：カートの定義状態からの変化（ID・数量・区分だけ）。"""

        from cart.models import Cart, CartItem
        from catalog.models import Sku

        result: dict = {}
        row = Cart.objects.filter(pk=self.cart_id).values(*self.cart).first()
        if row is None:
            result["cart_status"] = "missing"
        else:
            if row["status"] != self.cart["status"]:
                result["cart_status"] = row["status"]
            if row["coupon_id"] is not None:
                result["coupon_applied"] = True
            if (row["created_at"], row["updated_at"]) != (self.cart["created_at"], self.cart["updated_at"]):
                result["cart_touched"] = True
        current = {item["id"]: item for item in CartItem.objects.filter(cart_id=self.cart_id).values("id", "quantity")}
        removed = [item["id"] for item in self.items if item["id"] not in current]
        changed = [{"id": item["id"], "quantity": current[item["id"]]["quantity"]} for item in self.items
                   if item["id"] in current and current[item["id"]]["quantity"] != item["quantity"]]
        added = list(CartItem.objects.filter(cart__buyer_id=self.buyer_id, id__gt=self.limits["cart_item"])
                     .order_by("id").values("sku_id", "quantity"))
        if removed:
            result["removed_item_ids"] = removed
        if changed:
            result["quantity_changed"] = changed
        if added:
            result["added"] = added
        new_carts = Cart.objects.filter(buyer_id=self.buyer_id, id__gt=self.limits["cart"]).count()
        if new_carts:
            result["new_carts"] = new_carts
        stock = sorted(row["id"] for row in Sku.objects.filter(pk__in=list(self.skus)).values("id", "stock_quantity")
                       if row["stock_quantity"] != self.skus[row["id"]][0])
        if stock:
            result["stock_changed_sku_ids"] = stock
        return result

    # trace: DES-010
    def order_structure(self) -> dict:
        """作られた注文の構造（件数と真偽だけ。配送先の値は出力しない）。"""

        from orders.models import Order, ShippingAddress

        orders = list(Order.objects.filter(buyer_id=self.buyer_id, id__gt=self.limits["order"]).order_by("id"))
        result: dict = {"orders_created": len(orders)}
        if orders:
            result["items_match_cart"] = all(
                sorted((item.sku_id, item.quantity) for item in order.items.all()) == self.order_lines
                for order in orders
            )
            result["status_created"] = all(order.status == Order.STATUS_CREATED for order in orders)
            matches = []
            for order in orders:
                address = ShippingAddress.objects.filter(order_id=order.id).values(*self.shipping).first()
                matches.append(address == self.shipping)
            result["shipping_matches_seed"] = all(matches)
        return result

    # ------------------------------------------------------------ 復元（ORM の DELETE・INSERT と在庫単位の UPDATE）

    # trace: DES-010
    def restore(self, before: dict | None) -> int:
        """S④の範囲を定義状態へ戻す。before があれば削除する行の ID がすべて要求前の最大 ID を超えることを確かめる。"""

        from cart.models import Cart, CartItem
        from catalog.models import Sku
        from orders.models import Order

        new_orders = Order.objects.filter(buyer_id=self.buyer_id, id__gt=self.limits["order"])
        new_carts = Cart.objects.filter(buyer_id=self.buyer_id, id__gt=self.limits["cart"])
        new_items = CartItem.objects.filter(cart__buyer_id=self.buyer_id, id__gt=self.limits["cart_item"])
        if before is not None:
            for queryset, key in ((new_orders, "order"), (new_carts, "cart"), (new_items, "cart_item")):
                if queryset.filter(id__lte=before[key]).exists():
                    raise RestoreFailure("rows created before the current request remain")
        deleted = new_orders.count()
        new_orders.delete()
        new_items.delete()
        new_carts.delete()
        row = Cart.objects.filter(pk=self.cart_id).values(*self.cart).first()
        items = list(
            CartItem.objects.filter(cart_id=self.cart_id).order_by("id").values("id", "sku_id", "quantity", "added_at")
        )
        if row != self.cart or items != self.items:
            # 注文済となったカートは製品の規則で更新しないため、UPDATE ではなく削除と同じ ID・同じ値での再作成で戻す
            Cart.objects.filter(pk=self.cart_id).delete()
            Cart.objects.create(id=self.cart_id, **self.cart)
            CartItem.objects.bulk_create([CartItem(cart_id=self.cart_id, **item) for item in self.items])
        for sku_id, (stock, updated_at) in self.skus.items():
            Sku.objects.filter(pk=sku_id).exclude(stock_quantity=stock, updated_at=updated_at).update(
                stock_quantity=stock, updated_at=updated_at
            )
        return deleted


# trace: DES-010
def table_maxima() -> dict:
    from django.db.models import Max

    from cart.models import Cart, CartItem
    from orders.models import Order

    return {
        "order": Order.objects.aggregate(value=Max("id"))["value"] or 0,
        "cart": Cart.objects.aggregate(value=Max("id"))["value"] or 0,
        "cart_item": CartItem.objects.aggregate(value=Max("id"))["value"] or 0,
    }


# trace: DES-010
class Service:
    """前処理・後処理（S②・S③）。中継の受付ごとの直列化に加え、本サービスも要求を1件ずつ処理する。"""

    # trace: DES-010
    def __init__(self, baseline: dict, fixture: dict):
        shipping = fixture["shipping"]
        expected_shipping = {
            "recipient_name": shipping["recipient_name"],
            "postal_code": re.sub(r"\D", "", shipping["postal_code"]),
            "prefecture_code": shipping["prefecture_code"],
            "address1": shipping["address1"],
            "address2": shipping["address2"],
            "phone_number": re.sub(r"\D", "", shipping["phone_number"]),
        }
        self.scopes = {name: Scope(name, spec, baseline["limits"], expected_shipping)
                       for name, spec in baseline["jobs"].items()}
        self.before: dict[str, dict] = {}
        self.sequence = dict.fromkeys(self.scopes, 0)

    # trace: DES-010
    def baseline_all(self) -> dict:
        """基準化：S④の範囲を基準スナップショットの値で書き直し、同じトランザクション内で再読込照合する。"""

        from django.db import transaction

        result = {}
        for name, scope in self.scopes.items():
            with transaction.atomic():
                scope.restore(None)
                problems = scope.differences()
                if problems:
                    raise RestoreFailure("baseline reread mismatch: " + name + " " + ",".join(problems))
            result[name] = "MATCH"
        return result

    # trace: DES-010
    def verify_all(self) -> dict:
        from django.db import transaction

        with transaction.atomic():
            return {name: scope.differences() for name, scope in self.scopes.items()}

    # trace: DES-010
    def pre(self, name: str) -> dict:
        from django.db import transaction

        scope = self.scopes[name]
        self.before.pop(name, None)
        with transaction.atomic():
            problems = scope.differences()
            maxima = table_maxima()
        if problems:
            try:
                with transaction.atomic():
                    scope.restore(None)
                    remaining = scope.differences()
            except Exception:  # noqa: BLE001 - 失敗の区分だけを返す
                remaining = ["restore_error"]
            emit("DAST_RESTORE_RECORD", {"job": name, "phase": "pre", "ok": False, "kind": "pre_diff",
                                         "differences": problems, "restored": not remaining})
            return {"ok": False, "kind": "pre_diff"}
        self.before[name] = maxima
        return {"ok": True}

    # trace: DES-010
    def post(self, name: str) -> dict:
        from django.db import transaction

        scope = self.scopes[name]
        before = self.before.pop(name, None)
        self.sequence[name] += 1
        record = {"job": name, "phase": "post", "seq": self.sequence[name]}
        if before is None:
            record.update(ok=False, kind="post_without_pre")
            emit("DAST_RESTORE_RECORD", record)
            return {"ok": False, "kind": "failure"}
        try:
            with transaction.atomic():
                record["changes"] = scope.changes()
                record["orders"] = scope.order_structure()
                deleted = scope.restore(before)
                problems = scope.differences()
                if problems:
                    raise RestoreFailure("reread mismatch: " + ",".join(problems))
        except Exception as error:  # noqa: BLE001 - 失敗の区分だけを返す（例外の詳細は出力しない）
            record.update(ok=False, kind="failure", error_type=type(error).__name__)
            emit("DAST_RESTORE_RECORD", record)
            return {"ok": False, "kind": "failure"}
        record.update(ok=True, deleted_orders=deleted)
        emit("DAST_RESTORE_RECORD", record)
        return {"ok": True, "deleted_orders": deleted}


# trace: DES-010
def emit(marker: str, value: dict) -> None:
    print(marker + " " + json.dumps(value, sort_keys=True, ensure_ascii=True), flush=True)


# trace: DES-010
class Handler(BaseHTTPRequestHandler):
    """job 名と前／後の区分だけを受け付ける（他は拒否する）。"""

    service: Service

    # trace: DES-010
    def log_message(self, format, *args):
        """要求行を出力しない。"""

    # trace: DES-010
    def _reply(self, status: int, value: dict) -> None:
        data = json.dumps(value).encode("ascii")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # trace: DES-010
    def do_POST(self):  # noqa: N802 - http.server の規約
        from django.db import close_old_connections

        length = int(self.headers.get("Content-Length") or 0)
        if self.path != "/" or not 0 < length <= 200:
            self._reply(400, {"ok": False, "kind": "rejected"})
            return
        try:
            value = json.loads(self.rfile.read(length).decode("ascii"))
        except (UnicodeDecodeError, ValueError):
            self._reply(400, {"ok": False, "kind": "rejected"})
            return
        if (not isinstance(value, dict) or set(value) != {"job", "phase"} or value["phase"] not in PHASES
                or value["job"] not in self.service.scopes):
            self._reply(400, {"ok": False, "kind": "rejected"})
            return
        close_old_connections()
        try:
            result = getattr(self.service, value["phase"])(value["job"])
        except Exception as error:  # noqa: BLE001 - 接続断等も失敗として返す
            emit("DAST_RESTORE_RECORD", {"job": value["job"], "phase": value["phase"], "ok": False,
                                         "kind": "failure", "error_type": type(error).__name__})
            result = {"ok": False, "kind": "failure"}
        self._reply(200, result)

    # trace: DES-010
    def do_GET(self):  # noqa: N802 - http.server の規約
        self._reply(405, {"ok": False, "kind": "rejected"})

    do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = do_GET


# trace: DES-010
def load_inputs(args) -> tuple[dict, str, dict | None]:
    with open(args.fixture, "rb") as handle:
        raw = handle.read()
    fixture = json.loads(raw.decode("utf-8"))
    baseline = None
    if os.path.isfile(args.baseline):
        with open(args.baseline, encoding="utf-8") as handle:
            baseline = json.load(handle)
    return fixture, hashlib.sha256(raw).hexdigest(), baseline


# trace: DES-010
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("serve", "verify"))
    parser.add_argument("--listen", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--baseline", default="/state/baseline.json")
    parser.add_argument("--fixture", default="/state/restorer/dast_fixture.json")
    args = parser.parse_args()
    setup_django()
    fixture, fixture_sha256, baseline = load_inputs(args)
    problems = safety_problems(fixture, fixture_sha256, baseline)
    if problems:
        emit("DAST_RESTORER_REFUSED", {"problems": problems})
        return 2
    service = Service(baseline, fixture)
    baseline_sha256 = hashlib.sha256(json.dumps(baseline, sort_keys=True).encode("utf-8")).hexdigest()
    if args.mode == "verify":
        differences = service.verify_all()
        emit("DAST_RESTORER_VERIFY", {"match": not any(differences.values()), "differences": differences,
                                      "baseline_sha256": baseline_sha256})
        return 0
    try:
        result = service.baseline_all()
    except Exception as error:  # noqa: BLE001 - 起動を拒否する
        emit("DAST_RESTORER_REFUSED", {"problems": ["baselining failed"], "error_type": type(error).__name__})
        return 3
    Handler.service = service
    server = HTTPServer((args.listen, args.port), Handler)
    emit("DAST_RESTORER_READY", {"baseline": result, "baseline_sha256": baseline_sha256})
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
