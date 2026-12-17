# trace: DES-010
"""単体試験の架空データ作成関数（DES-010 テストデータ方針）。本番相当の個人情報を使わない。"""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")
DEFAULT_PASSWORD = "Passw0rdTest"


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


def actor_of(user):
    from core.access import Actor

    return Actor(user.id, user.role)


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


def put_in_cart(user, sku, quantity, *, added_at=None, coupon=None):
    """利用中カートへ明細を直接作成する（判定対象外の前提状態の準備用）。"""

    from cart.models import Cart, CartItem

    cart = Cart.objects.filter(buyer=user, status=Cart.STATUS_ACTIVE).first()
    if cart is None:
        cart = Cart.objects.create(buyer=user, status=Cart.STATUS_ACTIVE, created_at=at(2027, 1, 1),
                                   updated_at=at(2027, 1, 1))
    if coupon is not None:
        cart.coupon = coupon
        cart.save(update_fields=["coupon"])
    CartItem.objects.create(cart=cart, sku=sku, quantity=quantity, added_at=added_at or at(2027, 1, 1))
    return cart


def shipping(**overrides):
    data = {
        "recipient_name": "受取 花子",
        "postal_code": "123-4567",
        "prefecture_code": "13",
        "address1": "架空区架空町1-2-3",
        "address2": "架空ビル101",
        "phone_number": "03-1234-5678",
    }
    data.update(overrides)
    return data


def place_order_for(user, sku, quantity=1, **shipping_overrides):
    """購入者のカートに明細を入れて注文確定サービスで注文を作る（状態 created）。"""

    from orders import services as orders

    put_in_cart(user, sku, quantity)
    return orders.place_order(actor_of(user), shipping(**shipping_overrides))


def set_status(order_id, status, *, at_time=None):
    """注文状態を直接設定する（状態の前提準備用。各日時の整合を保つ）。"""

    from orders.models import Order

    moment = at_time or at(2027, 4, 15, 10)
    fields = {"status": status}
    if status in ("paid", "shipped", "delivered"):
        fields["paid_at"] = moment
    if status in ("shipped", "delivered"):
        fields["shipped_at"] = moment
    if status == "delivered":
        fields["delivered_at"] = moment
    if status == "cancelled":
        fields["cancelled_at"] = moment
    Order.objects.filter(pk=order_id).update(**fields)


def api_token(user, *, issued_at=None, hours=24):
    from datetime import timedelta

    from accounts import tokens
    from accounts.models import ApiToken

    token, token_digest = tokens.generate()
    issued = issued_at or at(2027, 4, 15, 10)
    ApiToken.objects.create(user=user, token_digest=token_digest, issued_at=issued,
                            expires_at=issued + timedelta(hours=hours))
    return token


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


def allow_cart_quantity_over_limit():
    """数量11以上のカート明細（FR-030 手順6・E-030-06 の前提状態）を準備するため、カート明細の数量の検査制約を
    外す。試験ごとのトランザクション内で実行し、試験終了時のロールバックで制約は元に戻る（使い捨て試験用DBのみ）。"""

    from django.db import connection, transaction

    assert transaction.get_connection().in_atomic_block, "test transaction required"
    with connection.cursor() as cursor:
        cursor.execute("ALTER TABLE cart_cartitem DROP CONSTRAINT cart_cartitem_quantity_check")


def web_login(client, user, now):
    """画面のログイン状態を試験クライアントに設定し、最終操作時刻を now にする（ログイン操作自体は accounts の
    試験で検証する）。"""

    client.force_login(user)
    session = client.session
    session["last_activity"] = int(now.timestamp())
    session.save()
    return client


def form_token(client, url):
    """画面を表示してフォームの送信トークン（二重送信防止の識別子。CMP-015）を取得する。"""

    import re

    response = client.get(url)
    match = re.search(r'name="submission_token" value="([0-9a-f]{32})"', response.content.decode("utf-8"))
    assert match, f"no submission token on {url} (status {response.status_code})"
    return match.group(1)


def messages_of(response):
    """画面に表示されたメッセージ（message 要素）の本文を表示順の一覧で返す。"""

    import re

    return re.findall(r'<p class="message message-[a-z]+">(.*?)</p>', response.content.decode("utf-8"), re.S)
