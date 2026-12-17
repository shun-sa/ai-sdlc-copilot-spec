# trace: CMP-012
"""監査ログ記録（追記のみ）。メールアドレス・パスワード・トークン・個人情報を受け取らない引数設計とする。"""

from __future__ import annotations

import json
from datetime import datetime

from django.db import transaction

from core import clock

from .models import AuditLog

LOGIN_SUCCESS = AuditLog.EVENT_LOGIN_SUCCESS
LOGIN_FAILURE = AuditLog.EVENT_LOGIN_FAILURE
LOGOUT = AuditLog.EVENT_LOGOUT
INITIAL_DATA_LOAD = AuditLog.EVENT_INITIAL_DATA_LOAD
SUCCESS = AuditLog.RESULT_SUCCESS
FAILURE = AuditLog.RESULT_FAILURE


def _detail(counts: dict[str, int] | None) -> str | None:
    if counts is None:
        return None
    return json.dumps({key: int(value) for key, value in counts.items()}, ensure_ascii=False, separators=(",", ":"))


def record(
    event_type: str,
    result: str,
    user_id: int | None = None,
    counts: dict[str, int] | None = None,
    occurred_at: datetime | None = None,
) -> AuditLog:
    """呼出し元のトランザクション内で1件追記する（成功系：業務処理と同一トランザクション）。"""

    return AuditLog.objects.create(
        occurred_at=occurred_at or clock.now(),
        event_type=event_type,
        user_id=user_id,
        result=result,
        detail=_detail(counts),
    )


def record_independent(
    event_type: str,
    result: str,
    user_id: int | None = None,
    counts: dict[str, int] | None = None,
    occurred_at: datetime | None = None,
) -> AuditLog:
    """業務トランザクションの外で独立に確定させる（失敗系：業務エラー応答の前に確定）。"""

    with transaction.atomic():
        return record(event_type, result, user_id, counts, occurred_at)
