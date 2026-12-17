# trace: CMP-008
"""注文状態の遷移表と操作可否（機能要件 8.1。状態遷移は本表で一元判定する）。"""

from __future__ import annotations

CREATED = "created"
PAID = "paid"
SHIPPED = "shipped"
DELIVERED = "delivered"
CANCELLED = "cancelled"

STATUSES = (CREATED, PAID, SHIPPED, DELIVERED, CANCELLED)

STATUS_LABELS = {
    CREATED: "注文受付",
    PAID: "支払済",
    SHIPPED: "出荷済",
    DELIVERED: "配達完了",
    CANCELLED: "キャンセル済",
}

TRANSITIONS = {
    (None, CREATED),
    (CREATED, PAID),
    (CREATED, CANCELLED),
    (PAID, CANCELLED),
    (PAID, SHIPPED),
    (SHIPPED, DELIVERED),
}


def can_transition(current: str | None, target: str) -> bool:
    return (current, target) in TRANSITIONS


def can_pay(status: str) -> bool:
    return can_transition(status, PAID)


def can_cancel(status: str) -> bool:
    return can_transition(status, CANCELLED)


def can_ship(status: str) -> bool:
    return can_transition(status, SHIPPED)


def can_deliver(status: str) -> bool:
    return can_transition(status, DELIVERED)
