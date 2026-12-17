# trace: DES-010
"""結合試験の架空データ作成・API/画面操作の補助（DES-010 テストデータ方針）。業務の期待値は各試験が要件から持つ。

本番相当の個人情報を使わない。値はすべて架空。
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")
DEFAULT_PASSWORD = "Passw0rdTest"
SHIPPING = {
    "recipient_name": "受取 花子",
    "postal_code": "123-4567",
    "prefecture_code": "13",
    "address1": "架空区架空町1-2-3",
    "address2": "架空ビル101",
    "phone_number": "03-1234-5678",
}


def at(year, month, day, hour=0, minute=0, second=0, micro=0) -> datetime:
    return datetime(year, month, day, hour, minute, second, micro, tzinfo=JST)


@lru_cache(maxsize=16)
def hashed(password: str) -> str:
    from django.contrib.auth.hashers import make_password

    return make_password(password)


def make_user(email, *, role="buyer", name="試験 太郎", password=DEFAULT_PASSWORD, registered_at=None):
    from accounts.models import User

    return User.objects.create(
        email=email, password=hashed(password), name=name, role=role, registered_at=registered_at or at(2027, 1, 1)
    )


def make_supplier(code, name=None):
    from catalog.models import Supplier

    return Supplier.objects.create(code=code, name=name or f"仕入先{code}")


def make_category(code, name, parent=None, display_order=0):
    from catalog.models import Category

    depth = 1 if parent is None else parent.depth + 1
    return Category.objects.create(code=code, name=name, parent=parent, depth=depth, display_order=display_order)


def make_product(code, name, *, description="", published=True, registered_at=None, categories=()):
    from catalog.models import Product, ProductCategory

    product = Product.objects.create(
        code=code, name=name, description=description, is_published=published,
        registered_at=registered_at or at(2027, 1, 1),
    )
    for category in categories:
        ProductCategory.objects.create(product=product, category=category)
    return product


def make_sku(product, supplier, sku, *, price=1000, stock=10, spec="標準"):
    from catalog.models import Sku

    return Sku.objects.create(
        product=product, supplier=supplier, sku=sku, spec_name=spec, price=price, stock_quantity=stock,
        updated_at=at(2027, 1, 1),
    )


def make_coupon(code, *, discount_type="fixed", value=500, minimum=0, valid_from=None, valid_to=None, name=None):
    from catalog.models import Coupon

    return Coupon.objects.create(
        code=code, name=name or f"クーポン{code}", discount_type=discount_type, discount_value=value,
        minimum_amount=minimum, valid_from=valid_from or at(2027, 1, 1),
        valid_to=valid_to or at(2027, 12, 31, 23, 59, 59),
    )


def build_catalog():
    """仕入先2、分類（キッチン＞食器＞マグ、キッチン＞調理器具、文房具）、商品6、在庫単位7。"""

    sup_a = make_supplier("SUP-A", "仕入エー")
    sup_b = make_supplier("SUP-B", "仕入ビー")
    kitchen = make_category("kitchen", "キッチン", display_order=10)
    tableware = make_category("tableware", "食器", kitchen, display_order=10)
    mugs = make_category("mugs", "マグ", tableware, display_order=10)
    cookware = make_category("cookware", "調理器具", kitchen, display_order=20)
    stationery = make_category("stationery", "文房具", display_order=20)
    mug = make_product("P-1", "Stone Mug", description="陶器のマグ", registered_at=at(2027, 1, 1), categories=[mugs])
    board = make_product("P-2", "Cutting Board", description="oak board", registered_at=at(2027, 1, 2),
                         categories=[cookware])
    note = make_product("P-3", "Note A5", description="方眼ノート", registered_at=at(2027, 1, 3),
                        categories=[stationery])
    hidden = make_product("P-4", "Hidden Pot", published=False, registered_at=at(2027, 1, 4), categories=[tableware])
    no_sku = make_product("P-5", "Skuless", registered_at=at(2027, 1, 5), categories=[stationery])
    jar = make_product("P-6", "Glass Jar", registered_at=at(2027, 1, 6), categories=[cookware])
    return {
        "sup_a": sup_a, "sup_b": sup_b,
        "kitchen": kitchen, "tableware": tableware, "mugs": mugs, "cookware": cookware, "stationery": stationery,
        "mug": mug, "board": board, "note": note, "hidden": hidden, "no_sku": no_sku, "jar": jar,
        "mug_blue": make_sku(mug, sup_a, "MUG-BL", price=1500, stock=20, spec="ブルー"),
        "mug_white": make_sku(mug, sup_a, "MUG-WH", price=1500, stock=3, spec="ホワイト"),
        "board_l": make_sku(board, sup_b, "BRD-L", price=3200, stock=10, spec="L"),
        "note_grid": make_sku(note, sup_b, "NOTE-GR", price=400, stock=100, spec="方眼"),
        "note_dot": make_sku(note, sup_b, "NOTE-DT", price=400, stock=0, spec="ドット"),
        "pot": make_sku(hidden, sup_a, "POT-WH", price=5000, stock=5, spec="白"),
        "jar_500": make_sku(jar, sup_b, "JAR-500", price=1200, stock=0, spec="500ml"),
    }


def stock_of(sku) -> int:
    from catalog.models import Sku

    return Sku.objects.get(pk=sku.pk).stock_quantity


def set_status(order_id, status, *, at_time=None):
    """注文状態を直接設定する（状態の前提準備用。各日時の整合を保ち、該当しない日時は null にする）。"""

    from orders.models import Order

    moment = at_time or at(2027, 4, 15, 10)
    fields = {"status": status, "paid_at": None, "shipped_at": None, "delivered_at": None, "cancelled_at": None}
    if status in ("paid", "shipped", "delivered"):
        fields["paid_at"] = moment
    if status in ("shipped", "delivered"):
        fields["shipped_at"] = moment
    if status == "delivered":
        fields["delivered_at"] = moment
    if status == "cancelled":
        fields["cancelled_at"] = moment
    Order.objects.filter(pk=order_id).update(**fields)


# ---------------------------------------------------------------- Web API


class Api:
    """1利用者分の Web API 呼出し（Bearer トークンを保持。役割間で共有しない）。"""

    def __init__(self, client, token=None):
        self.client = client
        self.token = token

    def call(self, method, path, data=None, *, raw=None, token=..., headers=None):
        token = self.token if token is ... else token
        extra = {}
        if token:
            extra["HTTP_AUTHORIZATION"] = f"Bearer {token}"
        for key, value in (headers or {}).items():
            extra["HTTP_" + key.upper().replace("-", "_")] = value
        body = raw if raw is not None else (json.dumps(data) if data is not None else None)
        function = getattr(self.client, method.lower())
        if method.upper() == "GET":
            return function(path, **extra)
        # 本文なしの要求は空の本文で送る（試験クライアント既定の multipart 本文を送らない）
        return function(path, body if body is not None else "", content_type="application/json", **extra)

    def json(self, method, path, data=None, **kwargs):
        response = self.call(method, path, data, **kwargs)
        content = response.content.decode("utf-8")
        return response.status_code, (json.loads(content) if content else None)

    def get(self, path, **kwargs):
        return self.json("GET", path, **kwargs)

    def post(self, path, data=None, **kwargs):
        return self.json("POST", path, data, **kwargs)

    def patch(self, path, data=None, **kwargs):
        return self.json("PATCH", path, data, **kwargs)

    def delete(self, path, **kwargs):
        return self.json("DELETE", path, **kwargs)

    def login(self, email, password=DEFAULT_PASSWORD):
        status, body = self.post("/api/auth/login", {"email": email, "password": password})
        assert status == 200, body
        self.token = body["token"]
        return body


def anonymous_api():
    from django.test import Client

    return Api(Client())


def api_for(user, password=DEFAULT_PASSWORD):
    """利用者ごとに独立した試験クライアントでログインした API 呼出しを返す。"""

    api = anonymous_api()
    api.login(user.email, password)
    return api


def error_of(body):
    return body["error"]["code"]


def fields_of(body):
    return [item["field"] for item in body["error"]["details"]]


def place_order(api, sku, quantity=1, **shipping_overrides):
    """API でカートへ追加し注文確定する（状態 created の注文表現を返す）。"""

    status, body = api.post("/api/cart/items", {"sku_id": sku.pk, "quantity": quantity})
    assert status == 200, body
    data = dict(SHIPPING, **shipping_overrides)
    status, body = api.post("/api/orders", data)
    assert status == 201, body
    return body


# ---------------------------------------------------------------- 画面


def csrf_of(client, url):
    response = client.get(url)
    text = response.content.decode("utf-8")
    csrf = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', text)
    token = re.search(r'name="submission_token" value="([0-9a-f]{32})"', text)
    assert csrf and token, f"form tokens missing on {url} ({response.status_code})"
    return csrf.group(1), token.group(1)


def screen_post(client, form_url, action, data, *, with_csrf=True):
    """フォームを表示して CSRF・送信トークンを取り出し、action へ POST する。"""

    csrf, token = csrf_of(client, form_url)
    payload = dict(data)
    payload["submission_token"] = token
    if with_csrf:
        payload["csrfmiddlewaretoken"] = csrf
    return client.post(action, payload)


def screen_login(client, email, password=DEFAULT_PASSWORD, next_path=""):
    data = {"email": email, "password": password}
    url = "/login/"
    if next_path:
        data["next"] = next_path
        url = f"/login/?next={next_path}"
    return screen_post(client, url, "/login/", data)


def new_client(enforce_csrf=True):
    from django.test import Client

    return Client(enforce_csrf_checks=enforce_csrf)


def screen_client_for(user, password=DEFAULT_PASSWORD):
    client = new_client()
    response = screen_login(client, user.email, password)
    assert response.status_code == 302, response.status_code
    return client


def messages_of(response):
    return re.findall(r'<p class="message message-[a-z]+">(.*?)</p>', response.content.decode("utf-8"), re.S)


def text_of(response):
    return response.content.decode("utf-8")


def advance(clock, **delta):
    return clock.set(clock.now() + timedelta(**delta))
