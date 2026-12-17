# trace: CMP-006, IF-009, IF-010, IF-011, IF-012, IF-013, IF-014, IF-029, DES-008, SEQ-005, EC-034, SEQ-006
"""カートサービス（IF-029）：カート照会・明細追加・数量変更・削除・クーポン適用・解除。

全関数は transaction.atomic 開始後の最初の文で要求者の利用者行を FOR KEY SHARE で取得し（lock_actor）、
利用中カート行を SELECT FOR UPDATE でロックして同一カートの操作を直列化する。在庫数量は参照だけで変更しない。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from django.db import IntegrityError, transaction

from accounts.services import lock_actor
from catalog.models import Coupon, Sku
from core import clock
from core.access import Actor
from core.errors import BusinessError, ErrorCollector, NotFound
from core.text import is_integer, norm_text, parse_identifier
from pricing.calculator import Amounts, CouponTerms, Line, calculate, subtotal_of

from .models import Cart, CartItem

QUANTITY_LIMIT = 10
COUPON_CODE_PATTERN = re.compile(r"^[A-Z0-9\-]{1,20}$")

REASON_SKU_REQUIRED = "在庫単位IDを指定してください。"
REASON_SKU_INTEGER = "在庫単位IDは整数で指定してください。"
REASON_QUANTITY = "数量は1以上の整数で入力してください。"
REASON_COUPON_CODE = "クーポンコードは英字・数字・ハイフンの20文字以内で入力してください。"


# trace: IF-009
@dataclass(frozen=True)
class CartItemView:
    cart_item_id: int
    sku_id: int
    sku: str
    product_id: int
    product_name: str
    spec_name: str
    unit_price: int
    quantity: int
    line_amount: int
    stock_quantity: int


# trace: IF-009
@dataclass(frozen=True)
class CartCouponView:
    coupon_code: str
    coupon_name: str
    discount_type: str
    discount_value: int
    minimum_amount: int
    valid_from: datetime
    valid_to: datetime
    is_applicable: bool
    inapplicable_reason: str | None


# trace: IF-009
@dataclass(frozen=True)
class CartView:
    items: list[CartItemView]
    total_quantity: int
    coupon: CartCouponView | None
    amounts: Amounts


# trace: IF-009
def coupon_terms(coupon: Coupon) -> CouponTerms:
    return CouponTerms(
        coupon.discount_type, coupon.discount_value, coupon.minimum_amount, coupon.valid_from, coupon.valid_to
    )


# trace: IF-009
def _active_cart_locked(buyer_id: int) -> Cart | None:
    return Cart.objects.select_for_update().filter(buyer_id=buyer_id, status=Cart.STATUS_ACTIVE).first()


# trace: IF-009
def _get_or_create_active_cart(buyer_id: int, now: datetime) -> Cart:
    """利用中カートを取得して行ロックする。無ければ作成し、同時作成の一意制約違反は再取得する。"""

    cart = _active_cart_locked(buyer_id)
    if cart is not None:
        return cart
    try:
        with transaction.atomic():
            return Cart.objects.create(buyer_id=buyer_id, status=Cart.STATUS_ACTIVE, created_at=now, updated_at=now)
    except IntegrityError:
        return Cart.objects.select_for_update().get(buyer_id=buyer_id, status=Cart.STATUS_ACTIVE)


# trace: IF-009
def build_view(cart: Cart | None, now: datetime) -> CartView:
    """カート内容（明細・合計点数・クーポン・金額）を組み立てる。金額は現在の価格と時刻で算出する。"""

    if cart is None:
        result = calculate([], None, now)
        return CartView([], 0, None, result.amounts)
    rows = list(
        CartItem.objects.filter(cart_id=cart.id).select_related("sku__product").order_by("added_at", "id")
    )
    items = [
        CartItemView(
            row.id,
            row.sku_id,
            row.sku.sku,
            row.sku.product_id,
            row.sku.product.name,
            row.sku.spec_name,
            row.sku.price,
            row.quantity,
            row.sku.price * row.quantity,
            row.sku.stock_quantity,
        )
        for row in rows
    ]
    coupon = Coupon.objects.filter(pk=cart.coupon_id).first() if cart.coupon_id else None
    terms = coupon_terms(coupon) if coupon else None
    result = calculate([Line(item.unit_price, item.quantity) for item in items], terms, now)
    coupon_view = None
    if coupon is not None:
        coupon_view = CartCouponView(
            coupon.code,
            coupon.name,
            coupon.discount_type,
            coupon.discount_value,
            coupon.minimum_amount,
            coupon.valid_from,
            coupon.valid_to,
            bool(result.is_applicable),
            result.inapplicable_reason,
        )
    return CartView(items, sum(item.quantity for item in items), coupon_view, result.amounts)


# trace: IF-010
def _quantity(value, errors: ErrorCollector) -> int | None:
    if not is_integer(value) or value < 1:
        errors.add("quantity", REASON_QUANTITY)
        return None
    return value


# trace: IF-010
def _limit_error(sku_id: int, current: int, requested: int) -> BusinessError:
    return BusinessError(
        "QUANTITY_LIMIT_EXCEEDED",
        {"sku_id": sku_id, "limit": QUANTITY_LIMIT, "current_quantity": current, "requested_quantity": requested},
    )


# trace: IF-010
def _stock_error(sku: Sku, requested: int) -> BusinessError:
    return BusinessError(
        "OUT_OF_STOCK",
        {
            "items": [
                {
                    "sku_id": sku.id,
                    "sku": sku.sku,
                    "requested_quantity": requested,
                    "stock_quantity": sku.stock_quantity,
                }
            ]
        },
    )


# trace: IF-009
def get_cart(actor: Actor) -> CartView:
    """カート照会（FR-020）。利用中カートが無い場合は明細0件・クーポンなしで作成する。"""

    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        cart = _get_or_create_active_cart(actor.user_id, now)
        return build_view(cart, now)


# trace: IF-010, SEQ-005, DES-008, EC-034
def add_item(actor: Actor, data: dict) -> CartView:
    """カート明細追加（FR-021）。同一在庫単位の合算数量が10以下かつ在庫数量以下であること。

    NUL（U+0000）を含む sku_id・quantity は既存の整数の判定で不備（EC-034。NUL 専用の判定を先に行わない）。
    """

    errors = ErrorCollector()
    raw_sku = data.get("sku_id")
    if raw_sku is None or raw_sku == "":
        errors.add("sku_id", REASON_SKU_REQUIRED)
    elif not is_integer(raw_sku):
        errors.add("sku_id", REASON_SKU_INTEGER)
    quantity = _quantity(data.get("quantity"), errors)
    errors.raise_if_any()

    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        sku_id = parse_identifier(raw_sku)
        sku = Sku.objects.select_related("product").filter(pk=sku_id).first() if sku_id else None
        if sku is None or not sku.product.is_published:
            raise NotFound("sku")
        cart = _get_or_create_active_cart(actor.user_id, now)
        item = CartItem.objects.filter(cart_id=cart.id, sku_id=sku.id).first()
        current = item.quantity if item else 0
        combined = current + quantity
        if combined > QUANTITY_LIMIT:
            raise _limit_error(sku.id, current, combined)
        if combined > sku.stock_quantity:
            raise _stock_error(sku, combined)
        if item is None:
            CartItem.objects.create(cart_id=cart.id, sku_id=sku.id, quantity=combined, added_at=now)
        else:
            item.quantity = combined
            item.save(update_fields=["quantity"])
        cart.updated_at = now
        cart.save(update_fields=["updated_at"])
        return build_view(cart, now)


# trace: IF-011
def _locked_item(actor: Actor, cart_item_id) -> tuple[Cart, CartItem]:
    cart = _active_cart_locked(actor.user_id)
    identifier = parse_identifier(cart_item_id)
    item = None
    if cart is not None and identifier is not None:
        item = CartItem.objects.select_related("sku__product").filter(pk=identifier, cart_id=cart.id).first()
    if item is None:
        raise NotFound("cart_item")
    return cart, item


# trace: IF-011, SEQ-005, DES-008, EC-034
def change_quantity(actor: Actor, cart_item_id, data: dict) -> CartView:
    """カート明細数量変更（FR-022）。変更後の数量が10以下かつ在庫数量以下であること。

    NUL（U+0000）を含む quantity は既存の数量の判定で不備（EC-034）。
    """

    errors = ErrorCollector()
    quantity = _quantity(data.get("quantity"), errors)
    errors.raise_if_any()

    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        cart, item = _locked_item(actor, cart_item_id)
        if quantity > QUANTITY_LIMIT:
            raise _limit_error(item.sku_id, item.quantity, quantity)
        if quantity > item.sku.stock_quantity:
            raise _stock_error(item.sku, quantity)
        item.quantity = quantity
        item.save(update_fields=["quantity"])
        cart.updated_at = now
        cart.save(update_fields=["updated_at"])
        return build_view(cart, now)


# trace: IF-012
def remove_item(actor: Actor, cart_item_id) -> CartView:
    """カート明細削除（FR-023）。クーポンの適用は変更しない。"""

    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        cart, item = _locked_item(actor, cart_item_id)
        item.delete()
        cart.updated_at = now
        cart.save(update_fields=["updated_at"])
        return build_view(cart, now)


# trace: IF-013
def normalize_coupon_code(value) -> str | None:
    text = norm_text(value)
    return text.upper() if text is not None else None


# trace: IF-013, SEQ-006, DES-008, EC-034
def apply_coupon(actor: Actor, data: dict) -> CartView:
    """クーポン適用（FR-024）。判定順：明細0件→適用中→存在→開始→終了→最低購入金額。

    NUL（U+0000）を含む coupon_code はクーポンコードの形式の不備（EC-034）。
    """

    code = normalize_coupon_code(data.get("coupon_code"))
    if code is None or not COUPON_CODE_PATTERN.fullmatch(code):
        errors = ErrorCollector()
        errors.add("coupon_code", REASON_COUPON_CODE)
        errors.raise_if_any()

    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        cart = _active_cart_locked(actor.user_id)
        lines = []
        if cart is not None:
            lines = [
                Line(row.sku.price, row.quantity)
                for row in CartItem.objects.filter(cart_id=cart.id).select_related("sku")
            ]
        if not lines:
            raise BusinessError("CART_EMPTY")
        if cart.coupon_id is not None:
            applied = Coupon.objects.filter(pk=cart.coupon_id).values_list("code", flat=True).first()
            raise BusinessError("COUPON_ALREADY_APPLIED", {"coupon_code": applied})
        coupon = Coupon.objects.filter(code=code).first()
        if coupon is None:
            raise BusinessError("COUPON_NOT_FOUND")
        if now < coupon.valid_from:
            raise BusinessError("COUPON_NOT_STARTED", {"valid_from": coupon.valid_from, "valid_to": coupon.valid_to})
        if now > coupon.valid_to:
            raise BusinessError("COUPON_EXPIRED", {"valid_from": coupon.valid_from, "valid_to": coupon.valid_to})
        subtotal = subtotal_of(lines)
        if subtotal < coupon.minimum_amount:
            raise BusinessError(
                "COUPON_MINIMUM_NOT_MET", {"minimum_amount": coupon.minimum_amount, "subtotal": subtotal}
            )
        cart.coupon_id = coupon.id
        cart.updated_at = now
        cart.save(update_fields=["coupon", "updated_at"])
        return build_view(cart, now)


# trace: IF-014
def remove_coupon(actor: Actor) -> CartView:
    """クーポン解除（FR-025）。未適用でも正常終了。利用中カートが無ければ作成する。"""

    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        cart = _get_or_create_active_cart(actor.user_id, now)
        if cart.coupon_id is not None:
            cart.coupon_id = None
            cart.updated_at = now
            cart.save(update_fields=["coupon", "updated_at"])
        return build_view(cart, now)
