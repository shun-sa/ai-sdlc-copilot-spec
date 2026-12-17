# trace: CMP-004
"""Bearer トークン認証（DRF に登録する唯一の認証クラス）。

不正・失効・期限切れのトークンは未認証として扱い（例外にしない）、認証要の操作は権限クラスが 401 にする。
認証不要の操作では不正なトークンを無視して来訪者として扱う（IF-001）。
"""

from __future__ import annotations

from rest_framework.authentication import BaseAuthentication

from accounts import tokens
from core import clock
from core.requestctx import set_user_id


class BearerTokenAuthentication(BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if not header:
            return None
        parts = header.split(" ")
        if len(parts) != 2 or parts[0] != self.keyword:
            return None
        record = tokens.find_valid(parts[1], clock.now())
        if record is None:
            return None
        set_user_id(record.user_id)
        return record.user, record

    def authenticate_header(self, request):
        return self.keyword
