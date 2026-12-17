# trace: CMP-001, IF-028, DES-008, EC-037
"""画面のセッション関連ミドルウェア：ログイン状態の喪失時の応答・無操作30分切断・業務例外の表示先振分け。"""

from __future__ import annotations

import time
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import logout
from django.contrib.messages import constants as message_levels
from django.contrib.messages.storage.session import SessionStorage
from django.contrib.sessions.exceptions import SessionInterrupted
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.sessions.models import Session
from django.http import HttpResponseRedirect
from django.utils.cache import patch_vary_headers
from django.utils.http import http_date

from core import clock
from core.errors import AuthenticationRequired, NotFound, PermissionDenied
from core.requestctx import set_user_id
from core.text import has_nul

from .decorators import AUTH_REQUIRED_MESSAGE, login_redirect, operation_requires_login, return_path

STATIC_PREFIX = "/static/"
API_PREFIX = "/api/"


# trace: IF-028
def _is_screen(request) -> bool:
    return not (request.path.startswith(API_PREFIX) or request.path.startswith(STATIC_PREFIX))


# trace: IF-028
class LoginStateSessionMiddleware(SessionMiddleware):
    """SessionMiddleware の置き換え。応答時の保存でセッション行が存在しない場合は 400 を返さず、
    ビューの応答を破棄して未ログインの新しいセッションを発行する（IF-028 Error Contract、EC-029）。"""

    # trace: IF-028, DES-008, EC-037
    def process_request(self, request):
        """Cookie のセッションキーが NUL 文字を含む場合（引用符付き Cookie の8進エスケープ「\\000」で生じる）は、
        DB へ問い合わせず存在しないセッションと同じ扱い（未ログインの新しいセッション）にする。"""

        session_key = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
        if has_nul(session_key):
            session_key = None
        request.session = self.SessionStore(session_key)

    def process_response(self, request, response):
        try:
            return super().process_response(request, response)
        except SessionInterrupted:
            session = getattr(request, "session", None)
            key = getattr(session, "session_key", None)
            if key and Session.objects.filter(session_key=key).exists():
                raise
            return self._login_state_lost(request, response)

    def _login_state_lost(self, request, response):
        old = request.session
        carried = None
        if not operation_requires_login(request):
            carried = getattr(old, "_session_cache", {}).get("_messages")
        request.session = self.SessionStore()
        if operation_requires_login(request):
            response = HttpResponseRedirect(
                f"{settings.LOGIN_URL}?{_encode_next(return_path(request))}"
            )
            storage = SessionStorage(request)
            storage.add(message_levels.WARNING, AUTH_REQUIRED_MESSAGE)
            storage.update(response)
        elif carried:
            request.session["_messages"] = carried
        self._issue_cookie(request, response)
        response["Cache-Control"] = "no-store"
        return response

    def _issue_cookie(self, request, response) -> None:
        session = request.session
        if session.is_empty():
            response.delete_cookie(
                settings.SESSION_COOKIE_NAME,
                path=settings.SESSION_COOKIE_PATH,
                domain=settings.SESSION_COOKIE_DOMAIN,
                samesite=settings.SESSION_COOKIE_SAMESITE,
            )
            return
        session.save()
        max_age = session.get_expiry_age()
        response.set_cookie(
            settings.SESSION_COOKIE_NAME,
            session.session_key,
            max_age=max_age,
            expires=http_date(time.time() + max_age),
            domain=settings.SESSION_COOKIE_DOMAIN,
            path=settings.SESSION_COOKIE_PATH,
            secure=settings.SESSION_COOKIE_SECURE or None,
            httponly=settings.SESSION_COOKIE_HTTPONLY or None,
            samesite=settings.SESSION_COOKIE_SAMESITE,
        )
        patch_vary_headers(response, ("Cookie",))


# trace: IF-028
def _encode_next(path: str) -> str:
    return urlencode({"next": path})


# trace: CMP-001
class SessionIdleTimeoutMiddleware:
    """画面のログイン状態を最終操作から30分（検証用時計基準）の無操作で切断する（NFR-SC-09）。"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if _is_screen(request):
            user = getattr(request, "user", None)
            if user is not None and user.is_authenticated:
                now = int(clock.now().timestamp())
                last = request.session.get("last_activity")
                limit = getattr(settings, "SESSION_IDLE_TIMEOUT_SECONDS", 1800)
                if not isinstance(last, int) or now - last >= limit:
                    logout(request)
                    request.mc_session_expired = True
                else:
                    request.session["last_activity"] = now
                    set_user_id(user.pk)
        return self.get_response(request)


# trace: IF-028
class WebExceptionMiddleware:
    """画面の業務例外の表示先振分け（認証エラー＝ログイン状態の喪失、権限なし・対象なし＝SCR-901）。"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if not _is_screen(request):
            return None
        if isinstance(exception, AuthenticationRequired):
            logout(request)
            if operation_requires_login(request):
                return login_redirect(request)
            return HttpResponseRedirect(request.get_full_path() if request.method == "GET" else return_path(request))
        from .views.errors import render_error

        if isinstance(exception, NotFound):
            return render_error(request, "not_found", 404)
        if isinstance(exception, PermissionDenied):
            return render_error(request, "permission", 403)
        return None
