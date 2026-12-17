# trace: CMP-013
"""試験フック（決済模擬の障害モード、注文確定途中の障害注入点）。

試験フックが有効な環境（config.settings_test、または MC_ENVIRONMENT が production 以外で
MC_TEST_HOOKS_ENABLED=true）でだけ機能する。参照できるのは決済模擬（payments.mock）と
注文確定の障害注入点（orders.services）と時計に限る（DES-004 依存ルール）。
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

from django.conf import settings

PAYMENT_MODES = (
    "delay",
    "connection_error",
    "invalid_result",
    "missing_transaction_ref",
    "invalid_transaction_ref",
    "missing_processed_at",
    "missing_decline_reason",
)

FAIL_POINTS = ("order_place_after_stock",)


class InjectedFault(Exception):
    """試験フックで注入した障害。"""


@dataclass(frozen=True)
class PaymentFault:
    mode: str | None = None
    delay_seconds: float = 0.0


_lock = threading.Lock()
_payment_fault = PaymentFault()
_fail_points: set[str] = set()


def enabled() -> bool:
    return bool(getattr(settings, "MC_TEST_HOOKS_ENABLED", False)) and getattr(
        settings, "MC_ENVIRONMENT", "production"
    ) != "production"


def _require_enabled() -> None:
    if not enabled():
        raise RuntimeError("Test hooks are disabled in this environment.")


def set_payment_fault(mode: str | None, delay_seconds: float = 0.0) -> None:
    """決済模擬の障害モードを設定する（None で解除）。delay は遅延後に通常の応答を返す。"""

    global _payment_fault
    _require_enabled()
    if mode is not None and mode not in PAYMENT_MODES:
        raise ValueError(f"Unknown payment fault mode: {mode}")
    if delay_seconds < 0:
        raise ValueError("delay_seconds must be >= 0")
    with _lock:
        _payment_fault = PaymentFault(mode, float(delay_seconds))


def get_payment_fault() -> PaymentFault:
    if not enabled():
        return PaymentFault()
    with _lock:
        return _payment_fault


def set_fail_point(name: str, active: bool = True) -> None:
    """注文確定途中の障害注入点を有効・無効にする。"""

    _require_enabled()
    if name not in FAIL_POINTS:
        raise ValueError(f"Unknown fail point: {name}")
    with _lock:
        if active:
            _fail_points.add(name)
        else:
            _fail_points.discard(name)


def fail_point(name: str) -> None:
    """有効な障害注入点で InjectedFault を送出する。無効環境では何もしない。"""

    if not enabled():
        return
    with _lock:
        active = name in _fail_points
    if active:
        raise InjectedFault(name)


def reset() -> None:
    """全フックを解除する（試験の後始末用）。"""

    global _payment_fault
    with _lock:
        _payment_fault = PaymentFault()
        _fail_points.clear()
