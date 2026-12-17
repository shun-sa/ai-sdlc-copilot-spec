# trace: CMP-013
"""業務の現在時刻（Asia/Tokyo・秒未満切捨て）と試験用の上書き（DES-009 横断的な設計判断）。

業務コードは datetime.now()・timezone.now() を直接呼ばず、この now() だけを使う。
上書き（set_now）は試験フックが有効な環境（config.settings_test、または検証環境で MC_TEST_HOOKS_ENABLED=true）
でだけ受け付ける。共通試験基盤の ClockController は get_now／set_now を getter／setter として使う。
"""

from __future__ import annotations

import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone

JST = ZoneInfo("Asia/Tokyo")

_lock = threading.Lock()
_override: datetime | None = None


def _hooks_enabled() -> bool:
    return bool(getattr(settings, "MC_TEST_HOOKS_ENABLED", False)) and getattr(
        settings, "MC_ENVIRONMENT", "production"
    ) != "production"


def now() -> datetime:
    """業務処理の現在時刻（Asia/Tokyo、秒未満切捨て）。"""

    with _lock:
        value = _override
    if value is None or not _hooks_enabled():
        value = timezone.now()  # noqa: TID251 - 時計の唯一の実装
    return value.astimezone(JST).replace(microsecond=0)


def get_now() -> datetime:
    """ClockController の getter。"""

    return now()


def set_now(value: datetime | None) -> None:
    """ClockController の setter。None で上書きを解除する。試験フック無効時は拒否する。"""

    global _override
    if not _hooks_enabled():
        raise RuntimeError("Test clock override is disabled in this environment.")
    if value is not None and (value.tzinfo is None or value.utcoffset() is None):
        raise ValueError("Timezone-aware datetime is required.")
    with _lock:
        _override = value


def reset() -> None:
    """上書きを解除する（試験の後始末用。無効環境では何もしない）。"""

    global _override
    with _lock:
        _override = None
