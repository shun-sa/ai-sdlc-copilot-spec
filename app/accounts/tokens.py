# trace: CMP-003
"""Web API のログイン状態（APIトークン）。256ビット乱数を発行し、DBには SHA256 ダイジェストだけを保存する。"""

from __future__ import annotations

import hashlib
import re
import secrets
from datetime import datetime, timedelta

from django.conf import settings

from .models import ApiToken

TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_\-]{43}$")


def generate() -> tuple[str, str]:
    """(トークン平文, ダイジェスト) を返す。平文は応答で1回だけ返し、保存・ログ出力しない。"""

    token = secrets.token_urlsafe(32)
    return token, digest(token)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def expires_at(issued_at: datetime) -> datetime:
    return issued_at + timedelta(hours=getattr(settings, "API_TOKEN_TTL_HOURS", 24))


def is_well_formed(token: str | None) -> bool:
    return isinstance(token, str) and bool(TOKEN_PATTERN.fullmatch(token))


def find_valid(token: str | None, now: datetime) -> ApiToken | None:
    """有効なトークン（未失効かつ 現在時刻（秒）＜有効期限）を利用者と共に返す。無効は None。"""

    if not is_well_formed(token):
        return None
    record = (
        ApiToken.objects.select_related("user")
        .filter(token_digest=digest(token), revoked_at__isnull=True)
        .first()
    )
    if record is None or not now < record.expires_at:
        return None
    return record
