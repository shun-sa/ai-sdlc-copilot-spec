# trace: CMP-013
"""要求の識別子・ログイン中の利用者の伝播（contextvars。DF-012〜DF-014 のログへ付与する）。"""

from __future__ import annotations

import re
import uuid
from contextvars import ContextVar

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:\-]{1,128}$")

request_id_var: ContextVar[str | None] = ContextVar("mc_request_id", default=None)
user_id_var: ContextVar[int | None] = ContextVar("mc_user_id", default=None)


def accept_request_id(value: str | None) -> str:
    """受信値が条件（1〜128文字、英数字と . _ : -）を満たせば引き継ぎ、それ以外は UUID4 を生成する。"""

    if value is not None and REQUEST_ID_PATTERN.fullmatch(value):
        return value
    return str(uuid.uuid4())


def set_user_id(user_id: int | None) -> None:
    user_id_var.set(int(user_id) if user_id is not None else None)


def current_request_id() -> str | None:
    return request_id_var.get()


def current_user_id() -> int | None:
    return user_id_var.get()
