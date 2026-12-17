# trace: CMP-001, CMP-004
"""画面の操作ID別アクセス判定（core.access の許可区分表を使う）と、ログイン画面への誘導。

未ログインで認証要の画面・操作は 302 で /login/?next=元画面のGETパス、区分違いは 403 の SCR-901。
"""

from __future__ import annotations

from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.http import HttpResponseRedirect
from django.urls import NoReverseMatch, reverse

from accounts.services import actor_of
from core.access import authorize, requires_login
from core.errors import AuthenticationRequired, PermissionDenied

AUTH_REQUIRED_MESSAGE = "ログインが必要です。ログインしていないか、30分間操作がなかったためログインが切れています。"


# trace: CMP-001
def return_path(request) -> str:
    """ログイン後の戻り先（元画面のGETパス）。POST 操作は操作の元画面のパス。"""

    if request.method == "GET":
        return request.get_full_path()
    return getattr(request, "mc_origin", None) or "/"


# trace: CMP-001
def login_redirect(request, path: str | None = None) -> HttpResponseRedirect:
    messages.warning(request, AUTH_REQUIRED_MESSAGE)
    target = path or return_path(request)
    return HttpResponseRedirect(f"{reverse('web:login')}?{urlencode({'next': target})}")


# trace: CMP-004
def operation_requires_login(request) -> bool:
    operation = getattr(request, "mc_operation", None)
    return operation is not None and requires_login(operation)


# trace: CMP-004
def origin_path(origin: str, kwargs: dict) -> str:
    """POST 操作の元画面（IF-028 の画面URL）のパス。

    操作URLの引数（注文ID等）を元画面のURLも取る場合はそれを渡し、元画面のURLが引数を取らない場合
    （SCR-005 カートの数量変更・削除：/cart/items/<cart_item_id>/... の元画面は /cart/）は引数なしで逆引きする。
    """

    if kwargs:
        try:
            return reverse(origin, kwargs=kwargs)
        except NoReverseMatch:
            pass
    return reverse(origin)


# trace: CMP-004
def screen(operation: str, *, origin: str | None = None):
    """画面ビューに操作IDを付け、許可区分表で判定するデコレーター。origin は POST 操作の元画面の URL 名。"""

    def decorate(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            request.mc_operation = operation
            request.mc_origin = origin_path(origin, kwargs) if origin else None
            request.actor = actor_of(request.user)
            try:
                authorize(operation, request.actor)
            except AuthenticationRequired:
                return login_redirect(request)
            except PermissionDenied:
                from .views.errors import render_error

                return render_error(request, "permission", 403)
            return view(request, *args, **kwargs)

        wrapper.mc_operation = operation
        return wrapper

    return decorate
