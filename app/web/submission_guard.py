# trace: CMP-015
"""二重送信ガード（画面の更新フォームのワンタイム送信トークン。NFR-US-10、SEQ-015）。

トークンはセッションキーに HMAC で紐づけ、他のセッションのトークンは無効とする。POST 受付時に主キーの一意制約で
PROCESSING を1回だけ登録し（業務トランザクションと独立に自動コミット）、処理完了時に結果（遷移先・メッセージ）を
記録する（DONE）。処理中の重複要求は先行要求の完了を待ち（0.2秒間隔・最大15秒）、同じ結果画面へ誘導する。
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError

from core import clock

from .models import FormSubmission

TOKEN_PATTERN = re.compile(r"^[0-9a-f]{32}$")
POLL_INTERVAL_SECONDS = 0.2
RETENTION = timedelta(hours=24)


@dataclass(frozen=True)
class Previous:
    """先行要求の結果（重複要求の誘導先）。"""

    result_url: str
    message_level: str | None
    message: str | None


class InvalidToken(Exception):
    """送信トークンが無い・形式不正・他のセッションのもの。"""


class Vanished(Exception):
    """待機中に送信トークンの行が消えた（--reset による削除）。"""


class WaitTimeout(Exception):
    """15秒以内に先行要求が完了しなかった。"""


def _owner_key(session_key: str) -> str:
    return hashlib.sha256(session_key.encode("utf-8")).hexdigest()


def _signature(session_key: str, nonce: str) -> str:
    key = settings.SECRET_KEY.encode("utf-8")
    return hmac.new(key, f"{session_key}:{nonce}".encode(), hashlib.sha256).hexdigest()[:16]


def issue(request) -> str:
    """フォームに埋め込む送信トークンを発行する（セッションが無ければ作成して紐づける）。"""

    session = request.session
    session["mc_guard"] = 1
    if not session.session_key:
        session.save()
    FormSubmission.objects.filter(created_at__lt=clock.now() - RETENTION).delete()
    nonce = secrets.token_hex(8)
    return nonce + _signature(session.session_key, nonce)


def _verify(request, token) -> None:
    session_key = request.session.session_key
    if not session_key or not isinstance(token, str) or not TOKEN_PATTERN.fullmatch(token):
        raise InvalidToken()
    nonce, signature = token[:16], token[16:]
    if not hmac.compare_digest(signature, _signature(session_key, nonce)):
        raise InvalidToken()


def begin(request, token) -> Previous | None:
    """最初の要求なら None、処理中・処理済みの重複要求なら先行要求の結果を返す。"""

    _verify(request, token)
    try:
        FormSubmission.objects.create(
            token=token,
            owner_key=_owner_key(request.session.session_key),
            status=FormSubmission.STATUS_PROCESSING,
            created_at=clock.now(),
        )
        return None
    except IntegrityError:
        pass
    deadline = time.monotonic() + getattr(settings, "SUBMISSION_WAIT_SECONDS", 15)
    while True:
        row = FormSubmission.objects.filter(token=token).first()
        if row is None:
            raise Vanished()
        if row.status == FormSubmission.STATUS_DONE:
            return Previous(row.result_url or "/", row.message_level, row.message)
        if time.monotonic() >= deadline:
            raise WaitTimeout()
        time.sleep(POLL_INTERVAL_SECONDS)


def complete(token: str, result_url: str, message_level: str | None, message: str | None) -> None:
    """処理結果を記録する。--reset で行が消えている場合の更新0件は無視する。"""

    FormSubmission.objects.filter(token=token, status=FormSubmission.STATUS_PROCESSING).update(
        status=FormSubmission.STATUS_DONE,
        result_url=result_url[:512],
        message_level=message_level,
        message=(message or None) and message[:500],
    )
