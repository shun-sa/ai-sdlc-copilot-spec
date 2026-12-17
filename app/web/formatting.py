# trace: CMP-001
"""画面の表示規約（UI-23〜UI-33）：金額・日時・表示名・郵便番号等の書式と、業務エラーの画面文言。

業務規則は持たない。税込価格は CMP-007 の関数を共用する。
"""

from __future__ import annotations

from datetime import datetime

from core.clock import JST
from orders.state_machine import STATUS_LABELS
from pricing.calculator import price_incl_tax

DASH = "－"
PAYMENT_LABELS = {"approved": "承認", "declined": "否認", "error": "連携エラー"}
ROLE_LABELS = {"buyer": "購入者", "admin": "管理者"}
DISCOUNT_TYPE_LABELS = {"fixed": "定額", "percent": "定率"}
INAPPLICABLE_REASONS = {
    "not_started": "有効期間の開始前です",
    "expired": "有効期間が終了しています",
    "below_minimum": "小計が最低購入金額に達していません",
    "empty_cart": "カートに商品がありません",
}


def yen(value) -> str:
    if value is None:
        return DASH
    return f"{int(value):,}円"


def datetime_text(value: datetime | None) -> str:
    if value is None:
        return DASH
    return value.astimezone(JST).strftime("%Y/%m/%d %H:%M")


def price_pair(price: int) -> str:
    """税込価格を主・税抜価格を併記（UI-25）。"""

    return f"{price_incl_tax(price):,}円（税込）／{price:,}円（税抜）"


def status_label(status: str | None) -> str:
    return STATUS_LABELS.get(status or "", DASH) if status else DASH


def discount_text(discount_type: str, value: int) -> str:
    if discount_type == "percent":
        return f"{value}%引き"
    return f"{value:,}円引き"


def postal_text(value: str | None) -> str:
    if not value:
        return DASH
    return f"{value[:3]}-{value[3:]}"


def period_text(valid_from: datetime, valid_to: datetime) -> str:
    return f"{datetime_text(valid_from)}〜{datetime_text(valid_to)}"
