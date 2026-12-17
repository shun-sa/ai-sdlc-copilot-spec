# trace: IF-001
"""サービスの表現（不変データクラス）を IF-001〜IF-025 の JSON 表現へ変換する。

日時は ISO 8601 の +09:00 付き秒精度、金額は整数の円、なしは null。
"""

from __future__ import annotations

import dataclasses
from datetime import date, datetime

from core.clock import JST
from core.pagination import Page


def iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(JST).replace(microsecond=0).isoformat(timespec="seconds")


def to_json(value):
    """データクラス・リスト・辞書・日時を JSON 化できる値へ再帰的に変換する。"""

    if isinstance(value, datetime):
        return iso(value)
    if isinstance(value, date):
        return value.isoformat()
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {item.name: to_json(getattr(value, item.name)) for item in dataclasses.fields(value)}
    if isinstance(value, dict):
        return {str(key): to_json(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [to_json(item) for item in value]
    return value


def page(value: Page) -> dict:
    return {
        "results": to_json(value.results),
        "page": value.page,
        "page_size": value.page_size,
        "total_count": value.total_count,
        "total_pages": value.total_pages,
    }


def login(result) -> dict:
    user = result.user
    return {
        "token": result.token,
        "expires_at": iso(result.expires_at),
        "user": {"user_id": user.user_id, "email": user.email, "name": user.name, "role": user.role},
    }


def error_body(code: str, message: str, details=None, context=None) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": [{"field": item.field, "reason": item.reason} for item in (details or [])],
            "context": to_json(context or {}),
        }
    }
