# trace: FR-026, NFR-LG-02, CMP-007
"""CMP-007 注文金額計算（FR-026 6.14.4 手順1〜8・計算例1〜7）と税込価格（CMN-32、NFR-LG-02）の単体試験。"""

from __future__ import annotations

import itertools
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from pricing.calculator import (
    REASON_BELOW_MINIMUM,
    REASON_EMPTY_CART,
    REASON_EXPIRED,
    REASON_NOT_STARTED,
    CouponTerms,
    Line,
    calculate,
    price_incl_tax,
)

JST = ZoneInfo("Asia/Tokyo")
NOW = datetime(2027, 4, 15, 12, 0, 0, tzinfo=JST)
FROM = datetime(2027, 4, 1, 0, 0, 0, tzinfo=JST)
TO = datetime(2027, 4, 30, 23, 59, 59, tzinfo=JST)


# trace: FR-026, CMP-007
def coupon(kind, value, minimum=0):
    return CouponTerms(kind, value, minimum, FROM, TO)


# trace: FR-026, CMP-007
@pytest.mark.parametrize(
    ("example", "lines", "terms", "expected"),
    [
        (1, [Line(5000, 1)], None, (5000, 0, 5000, 0, 500, 5500)),
        (2, [Line(4999, 1)], None, (4999, 0, 4999, 500, 549, 6048)),
        (3, [Line(5550, 1)], ("percent", 10, 0), (5550, 555, 4995, 500, 549, 6044)),
        (4, [Line(3000, 2)], ("fixed", 1000, 0), (6000, 1000, 5000, 0, 500, 5500)),
        (5, [Line(400, 2)], ("fixed", 1000, 0), (800, 800, 0, 500, 50, 550)),
        (6, [Line(1999, 1)], ("percent", 15, 0), (1999, 299, 1700, 500, 220, 2420)),
    ],
)
def test_calculation_examples_1_to_6(example, lines, terms, expected):
    """FR-026 計算例1〜6：小計・割引額・割引後小計・送料・消費税額・合計。"""

    result = calculate(lines, coupon(*terms) if terms else None, NOW)
    amounts = result.amounts
    assert (
        amounts.subtotal,
        amounts.discount_amount,
        amounts.discounted_subtotal,
        amounts.shipping_fee,
        amounts.tax_amount,
        amounts.total,
    ) == expected, f"計算例{example}"
    if terms is None:
        assert result.is_applicable is None and result.inapplicable_reason is None
    else:
        assert result.is_applicable is True and result.inapplicable_reason is None


# trace: FR-026, CMP-007
def test_calculation_example_7_empty_cart_with_coupon():
    """計算例7：明細0件でクーポン適用中は全金額0、適用不可・理由「カート明細0件」。"""

    result = calculate([], coupon("fixed", 500), NOW)
    assert result.amounts == type(result.amounts)(0, 0, 0, 0, 0, 0)
    assert result.is_applicable is False
    assert result.inapplicable_reason == REASON_EMPTY_CART


# trace: FR-026, CMP-007
def test_empty_cart_without_coupon_is_all_zero_and_no_applicability():
    result = calculate([], None, NOW)
    assert (result.amounts.total, result.amounts.shipping_fee) == (0, 0)
    assert result.is_applicable is None and result.inapplicable_reason is None


# trace: FR-026, CMP-007
@pytest.mark.parametrize(
    ("subtotal", "shipping"),
    [(4999, 500), (5000, 0), (5001, 0), (1, 500)],
)
def test_shipping_fee_boundary_on_discounted_subtotal(subtotal, shipping):
    """手順6：割引後小計 5,000円以上は送料0円、未満は500円（境界 4,999／5,000）。"""

    assert calculate([Line(subtotal, 1)], None, NOW).amounts.shipping_fee == shipping


# trace: FR-026, CMP-007
def test_shipping_is_judged_after_discount():
    """送料は割引後小計で判定する（小計6,000円・定額1,001円引き→割引後4,999円で送料500円）。"""

    amounts = calculate([Line(6000, 1)], coupon("fixed", 1001), NOW).amounts
    assert (amounts.discounted_subtotal, amounts.shipping_fee) == (4999, 500)


# trace: FR-026, CMP-007
def test_period_boundaries_are_inclusive_and_second_based():
    """手順3①：有効開始日時ちょうど・有効終了日時ちょうど（ミリ秒以下切捨て）は有効、その前後は不可。"""

    terms = coupon("fixed", 100)
    lines = [Line(1000, 1)]
    assert calculate(lines, terms, FROM).is_applicable is True
    assert calculate(lines, terms, TO).is_applicable is True
    assert calculate(lines, terms, TO.replace(microsecond=900000)).is_applicable is True
    before = calculate(lines, terms, datetime(2027, 3, 31, 23, 59, 59, tzinfo=JST))
    after = calculate(lines, terms, datetime(2027, 5, 1, 0, 0, 0, tzinfo=JST))
    assert (before.is_applicable, before.inapplicable_reason, before.amounts.discount_amount) == (
        False, REASON_NOT_STARTED, 0)
    assert (after.is_applicable, after.inapplicable_reason, after.amounts.discount_amount) == (
        False, REASON_EXPIRED, 0)


# trace: FR-026, CMP-007
def test_minimum_amount_boundary():
    """手順3②：小計≧最低購入金額で可（3,000円に対し 2,999 は不可・3,000 は可）。"""

    terms = coupon("fixed", 300, minimum=3000)
    below = calculate([Line(2999, 1)], terms, NOW)
    exact = calculate([Line(3000, 1)], terms, NOW)
    assert (below.is_applicable, below.inapplicable_reason, below.amounts.discount_amount) == (
        False, REASON_BELOW_MINIMUM, 0)
    assert (exact.is_applicable, exact.amounts.discount_amount) == (True, 300)


# trace: FR-026, CMP-007
def test_period_is_judged_before_minimum_amount():
    """手順3：①（期間）を②（最低購入金額）より先に判定する。"""

    terms = CouponTerms("fixed", 300, 99999, FROM, TO)
    result = calculate([Line(100, 1)], terms, datetime(2027, 5, 1, tzinfo=JST))
    assert result.inapplicable_reason == REASON_EXPIRED


# trace: FR-026, CMP-007
def test_percent_discount_truncates_and_fixed_is_capped():
    assert calculate([Line(999, 1)], coupon("percent", 10), NOW).amounts.discount_amount == 99
    assert calculate([Line(100, 1)], coupon("percent", 100), NOW).amounts.discount_amount == 100
    assert calculate([Line(700, 1)], coupon("fixed", 9999999), NOW).amounts.discount_amount == 700


# trace: FR-026, CMP-007
def test_amount_invariants_hold_for_generated_carts(sdlc_test_support):
    """性質：割引後小計＝小計−割引額、合計＝割引後小計＋送料＋消費税額、全金額0以上、税は切捨て。"""

    rng = sdlc_test_support.fixture_rng(20261217)
    prices = [0, 1, 99, 400, 1500, 4999, 5000, 9999999]
    choices = [None, coupon("fixed", 500), coupon("percent", 15), coupon("fixed", 1, minimum=5000)]
    for count, terms in itertools.product(range(0, 4), choices):
        lines = [Line(rng.choice(prices), rng.randint(1, 10)) for _ in range(count)]
        amounts = calculate(lines, terms, NOW).amounts
        assert amounts.discounted_subtotal == amounts.subtotal - amounts.discount_amount
        assert amounts.total == amounts.discounted_subtotal + amounts.shipping_fee + amounts.tax_amount
        assert min(amounts.subtotal, amounts.discount_amount, amounts.discounted_subtotal, amounts.shipping_fee,
                   amounts.tax_amount, amounts.total) >= 0
        if lines:
            assert amounts.tax_amount == (amounts.discounted_subtotal + amounts.shipping_fee) * 10 // 100


# trace: NFR-LG-02, FR-026, CMP-007
@pytest.mark.parametrize(("price", "incl"), [(0, 0), (1, 1), (9, 9), (10, 11), (1500, 1650), (1999, 2198),
                                             (9999999, 10999998)])
def test_price_including_tax_truncates(price, incl):
    """CMN-32：税込価格＝税抜価格×110÷100 の1円未満切り捨て（総額表示 NFR-LG-02）。"""

    assert price_incl_tax(price) == incl
