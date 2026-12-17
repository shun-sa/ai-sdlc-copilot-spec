# trace: CMP-007
"""注文金額計算（FR-026）と税込価格の純粋関数。Django・DB・現在時刻に依存しない（DES-004 依存ルール）。

金額は整数の円で、端数は各段階で切り捨てる。計算時刻は引数で受け取る。
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

TAX_RATE_PERCENT = 10
FREE_SHIPPING_THRESHOLD = 5000
SHIPPING_FEE = 500

DISCOUNT_FIXED = "fixed"
DISCOUNT_PERCENT = "percent"

REASON_NOT_STARTED = "not_started"
REASON_EXPIRED = "expired"
REASON_BELOW_MINIMUM = "below_minimum"
REASON_EMPTY_CART = "empty_cart"


@dataclass(frozen=True)
class Line:
    """明細（税抜単価・数量）。"""

    unit_price: int
    quantity: int


@dataclass(frozen=True)
class CouponTerms:
    """適用中のクーポンの条件。"""

    discount_type: str
    discount_value: int
    minimum_amount: int
    valid_from: datetime
    valid_to: datetime


@dataclass(frozen=True)
class Amounts:
    subtotal: int
    discount_amount: int
    discounted_subtotal: int
    shipping_fee: int
    tax_amount: int
    total: int


@dataclass(frozen=True)
class Calculation:
    """算出結果。クーポン未適用の場合 is_applicable・inapplicable_reason は None。"""

    amounts: Amounts
    is_applicable: bool | None
    inapplicable_reason: str | None


ZERO = Amounts(0, 0, 0, 0, 0, 0)


def price_incl_tax(price: int) -> int:
    """税込価格（税抜価格×110÷100 の1円未満切り捨て）。"""

    return price * (100 + TAX_RATE_PERCENT) // 100


def subtotal_of(lines: Iterable[Line]) -> int:
    return sum(line.unit_price * line.quantity for line in lines)


def period_status(coupon: CouponTerms, at: datetime) -> str | None:
    """有効期間の判定（両端を含む、秒単位）。期間内は None。"""

    moment = at.replace(microsecond=0)
    if moment < coupon.valid_from:
        return REASON_NOT_STARTED
    if moment > coupon.valid_to:
        return REASON_EXPIRED
    return None


def discount_of(coupon: CouponTerms, subtotal: int) -> int:
    if coupon.discount_type == DISCOUNT_FIXED:
        return min(coupon.discount_value, subtotal)
    return subtotal * coupon.discount_value // 100


def _finish(subtotal: int, discount: int) -> Amounts:
    discounted = subtotal - discount
    shipping = 0 if discounted >= FREE_SHIPPING_THRESHOLD else SHIPPING_FEE
    tax = (discounted + shipping) * TAX_RATE_PERCENT // 100
    return Amounts(subtotal, discount, discounted, shipping, tax, discounted + shipping + tax)


def calculate(lines: Iterable[Line], coupon: CouponTerms | None, at: datetime) -> Calculation:
    """FR-026 6.14.4 手順1〜8 の算出。"""

    items = list(lines)
    if not items:
        if coupon is None:
            return Calculation(ZERO, None, None)
        return Calculation(ZERO, False, REASON_EMPTY_CART)
    subtotal = subtotal_of(items)
    if coupon is None:
        return Calculation(_finish(subtotal, 0), None, None)
    reason = period_status(coupon, at)
    if reason is None and subtotal < coupon.minimum_amount:
        reason = REASON_BELOW_MINIMUM
    if reason is not None:
        return Calculation(_finish(subtotal, 0), False, reason)
    return Calculation(_finish(subtotal, discount_of(coupon, subtotal)), True, None)
