# trace: CMP-013
"""要求の識別子（X-Request-ID）の検証・生成・付与、アクセスログ、セキュリティヘッダーの付与。

MIDDLEWARE の最も外側に置き、画面・API・静的ファイルの全要求を対象にする（DF-012、DF-014、IF-001）。
Cache-Control: no-store は静的ファイルを除く画面・APIの全応答に付ける。
"""

from __future__ import annotations

import time

from django.conf import settings

from core import logging as applog
from core.requestctx import accept_request_id, request_id_var, user_id_var

CONTENT_SECURITY_POLICY = "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"


class RequestContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = time.monotonic()
        request_id = accept_request_id(request.headers.get("X-Request-ID"))
        request.request_id = request_id
        rid_token = request_id_var.set(request_id)
        uid_token = user_id_var.set(None)
        try:
            response = self.get_response(request)
            response["X-Request-ID"] = request_id
            static_url = getattr(settings, "STATIC_URL", "/static/") or "/static/"
            if not request.path.startswith(static_url):
                response["Cache-Control"] = "no-store"
                response.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
            response.setdefault("X-Content-Type-Options", "nosniff")
            applog.access(
                request.method,
                request.path,
                response.status_code,
                int((time.monotonic() - started) * 1000),
            )
            return response
        finally:
            user_id_var.reset(uid_token)
            request_id_var.reset(rid_token)
