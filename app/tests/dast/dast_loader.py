# trace: DES-010
"""動的診断専用DBの診断データの初期化・投入・状態確認（DES-010 動的診断の実施方式・診断データ）。

prepare_dast.py が本ファイルと定義（dast_fixture.json と private の資格情報）を標準入力で診断用 app コンテナの
Python へ渡して実行する（コンテナへマウントしない）。診断専用DB（--internal ネットワーク上の使い捨て DB）である
ことを確認できない場合は何もせずに拒否する。機能試験・本番・受入用のDBには接続しない。
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta

RESULT_MARKER = "DAST_RESULT "
KEEP_TABLES = {"django_migrations", "django_content_type", "auth_permission", "auth_group", "auth_group_permissions"}


# trace: DES-010
def setup_django() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    if "/app" not in sys.path:
        sys.path.insert(0, "/app")
    import django

    django.setup()


# trace: DES-010
def guard(fixture: dict) -> None:
    """本番・機能試験のDBで動かないための安全条件（SR-ARC-DAST-001）。"""

    from django.conf import settings

    database = settings.DATABASES["default"]
    expected = fixture["database"]
    problems = []
    if os.environ.get("MC_DAST_ISOLATED") != "1":
        problems.append("MC_DAST_ISOLATED marker missing")
    if settings.MC_ENVIRONMENT != "verification":
        problems.append("environment is not verification")
    if settings.DEBUG or settings.MC_TEST_HOOKS_ENABLED:
        problems.append("DEBUG or test hooks enabled")
    if database["NAME"] != expected["name"] or database["USER"] != expected["user"]:
        problems.append("not the dedicated diagnostic database")
    if database["HOST"] != expected["host"]:
        problems.append("not the isolated diagnostic database host")
    if problems:
        raise SystemExit("REFUSED: " + "; ".join(problems))


# trace: DES-010
def reset() -> None:
    """診断用DBの業務データ・セッション・送信トークン・トークン・監査ログを空にし、採番を初期値へ戻す。"""

    from django.db import connection

    tables = [
        name
        for name in connection.introspection.django_table_names(only_existing=True, include_views=False)
        if name not in KEEP_TABLES
    ]
    quoted = ", ".join(connection.ops.quote_name(name) for name in sorted(tables))
    with connection.cursor() as cursor:
        cursor.execute(f"TRUNCATE {quoted} RESTART IDENTITY CASCADE")
        cursor.execute("ALTER SEQUENCE orders_order_number_seq RESTART")


# trace: DES-010
def load(fixture: dict, passwords: dict) -> dict:
    """定義の順に作成する（採番を初期化した直後に同じ順で作るため、ID は毎回同じになる）。"""

    from django.contrib.auth.hashers import make_password

    from accounts.models import User
    from accounts.services import actor_of
    from cart import services as cart
    from catalog.models import Category, Coupon, Product, ProductCategory, Sku, Supplier
    from orders import services as orders
    from payments import services as payments

    base = datetime.fromisoformat(fixture["fixed_registered_at"])
    ids: dict = {"suppliers": {}, "categories": {}, "products": {}, "skus": {}, "users": {}, "orders": {}}
    suppliers = {}
    for row in fixture["suppliers"]:
        suppliers[row["code"]] = Supplier.objects.create(code=row["code"], name=row["name"])
        ids["suppliers"][row["code"]] = suppliers[row["code"]].pk
    categories = {}
    for row in fixture["categories"]:
        parent = categories.get(row["parent"]) if row["parent"] else None
        categories[row["key"]] = Category.objects.create(
            code=row["code"], name=row["name"], parent=parent, depth=1 if parent is None else parent.depth + 1,
            display_order=row["display_order"],
        )
        ids["categories"][row["key"]] = categories[row["key"]].pk
    spec = fixture["products"]
    for number in range(1, spec["count"] + 1):
        product = Product.objects.create(
            code=spec["code_format"].format(n=number), name=spec["name_format"].format(n=number),
            description=spec["description"], is_published=True, registered_at=base + timedelta(days=number),
        )
        ProductCategory.objects.create(product=product, category=categories[spec["category"]])
        ids["products"][str(number)] = product.pk
        for index, spec_name in enumerate(spec["spec_names"]):
            code = spec["sku_format"].format(n=number, spec=spec_name)
            sku = Sku.objects.create(
                product=product, supplier=suppliers[spec["suppliers"][(number + index) % len(spec["suppliers"])]],
                sku=code, spec_name=spec_name, price=spec["price"], stock_quantity=spec["stock"], updated_at=base,
            )
            ids["skus"][code] = sku.pk
    coupon = fixture["coupon"]
    Coupon.objects.create(
        code=coupon["code"], name=coupon["name"], discount_type=coupon["discount_type"],
        discount_value=coupon["discount_value"], minimum_amount=coupon["minimum_amount"],
        valid_from=datetime.fromisoformat(coupon["valid_from"]), valid_to=datetime.fromisoformat(coupon["valid_to"]),
    )
    users = {}
    for row in fixture["users"]:
        users[row["key"]] = User.objects.create(
            email=row["email"], password=make_password(passwords[row["key"]]), name=row["name"], role=row["role"],
            registered_at=base,
        )
        ids["users"][row["key"]] = users[row["key"]].pk

    # trace: DES-010
    def first_sku(purpose: str) -> int:
        number = fixture["purpose_products"][purpose]
        return ids["skus"][spec["sku_format"].format(n=number, spec=spec["spec_names"][0])]

    ids["purpose_skus"] = {purpose: first_sku(purpose) for purpose in fixture["purpose_products"]}
    ids["purpose_products"] = {
        purpose: ids["products"][str(number)] for purpose, number in fixture["purpose_products"].items()
    }
    admin = actor_of(users[fixture["transition_admin"]])
    order_rows = list(fixture["orders"])
    paging = fixture["paging_orders"]
    for number in range(1, paging["count"] + 1):
        order_rows.append({"key": paging["key_format"].format(n=number), "owner": paging["owner"],
                           "state": paging["state"]})
    for row in order_rows:
        owner = actor_of(users[row["owner"]])
        cart.add_item(owner, {"sku_id": ids["purpose_skus"]["order_source"], "quantity": 1})
        detail = orders.place_order(owner, dict(fixture["shipping"]))
        if row["state"] in ("paid", "shipped"):
            payments.pay(owner, detail.order_id, {"mock_instruction": "approve"})
        if row["state"] == "shipped":
            orders.ship_order(admin, detail.order_id, {"tracking_number": fixture["tracking_number"]})
        ids["orders"][row["key"]] = {"id": detail.order_id, "number": detail.order_number}
    ids["cart_items"] = {}
    for owner_key, purposes in fixture["carts"].items():
        owner = actor_of(users[owner_key])
        for purpose in purposes:
            view = cart.add_item(owner, {"sku_id": ids["purpose_skus"][purpose], "quantity": 1})
            item = next(row for row in view.items if row.sku_id == ids["purpose_skus"][purpose])
            ids["cart_items"][purpose] = item.cart_item_id
    # 状態の固定（DES-010 S④・S⑤）：カートの定義状態の利用中カートと、投入直後の各表の最大 ID（定義上限 ID）
    from django.db.models import Max

    from cart.models import Cart, CartItem
    from orders.models import Order

    ids["carts"] = {
        owner_key: Cart.objects.get(buyer_id=ids["users"][owner_key], status=Cart.STATUS_ACTIVE).pk
        for owner_key in fixture["carts"]
    }
    ids["limits"] = {
        "order": Order.objects.aggregate(value=Max("id"))["value"] or 0,
        "cart": Cart.objects.aggregate(value=Max("id"))["value"] or 0,
        "cart_item": CartItem.objects.aggregate(value=Max("id"))["value"] or 0,
    }
    return ids


# trace: DES-010
def check(fixture: dict, ids: dict) -> dict:
    """seed 実行後の更新結果（DB の状態）を取得する（期待値との照合は prepare_dast.py が行う）。"""

    from accounts.models import AuditLog, User
    from cart.models import Cart
    from orders.models import Order

    state: dict = {"orders": {}, "order_counts": {}, "latest_order": {}, "active_cart": {}, "registered": [],
                   "login_success": {}}
    for key, row in ids["orders"].items():
        state["orders"][key] = Order.objects.get(pk=row["id"]).status
    for row in fixture["users"]:
        user_id = ids["users"][row["key"]]
        state["order_counts"][row["key"]] = Order.objects.filter(buyer_id=user_id).count()
        latest = Order.objects.filter(buyer_id=user_id).order_by("-id").first()
        if latest is not None:
            state["latest_order"][row["key"]] = {
                "id": latest.pk,
                "status": latest.status,
                "coupon": latest.coupon_code,
                "items": {item.sku_code: item.quantity for item in latest.items.all()},
            }
        active = Cart.objects.filter(buyer_id=user_id, status=Cart.STATUS_ACTIVE).first()
        state["active_cart"][row["key"]] = {
            "items": {item.sku.sku: item.quantity for item in active.items.select_related("sku")} if active else {},
            "coupon": active.coupon.code if active and active.coupon else None,
        }
        state["login_success"][row["key"]] = AuditLog.objects.filter(
            event_type=AuditLog.EVENT_LOGIN_SUCCESS, user_id=user_id
        ).count()
    emails = [row["email"] for row in fixture["registration"].values()]
    state["registered"] = sorted(User.objects.filter(email__in=emails).values_list("email", flat=True))
    return state


# trace: DES-010
def main(payload: dict) -> None:
    setup_django()
    fixture = payload["fixture"]
    guard(fixture)
    result: dict = {"mode": payload["mode"]}
    if payload["mode"] == "load":
        reset()
        result["ids"] = load(fixture, payload["passwords"])
    elif payload["mode"] == "check":
        result["state"] = check(fixture, payload["ids"])
    else:
        raise SystemExit("unknown mode")
    print(RESULT_MARKER + json.dumps(result, sort_keys=True), flush=True)
