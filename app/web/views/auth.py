# trace: CMP-001, IF-028, SEQ-001, SEQ-002, SEQ-003, EC-025, EC-037, EC-032
"""SCR-003 会員登録・SCR-004 ログイン・共通表示のログアウト。"""

from __future__ import annotations

from django.shortcuts import render
from django.urls import Resolver404, resolve, reverse
from django.views.decorators.http import require_http_methods, require_POST

from accounts import services as accounts
from core.access import ROLE_ADMIN
from core.errors import BusinessError, InvalidCredentials, ValidationError
from web.decorators import screen

from .common import field_errors, guarded, redirect_with, rerender

REGISTERED_MESSAGE = "会員登録が完了しました。ログインしてください。"
EMAIL_TAKEN_MESSAGE = "このメールアドレスは既に登録されています。"
INVALID_CREDENTIALS_MESSAGE = "メールアドレスまたはパスワードが正しくありません。"
LOGGED_OUT_MESSAGE = "ログアウトしました。"

RETURNABLE_SCREENS = {
    "product-list",
    "product-detail",
    "cart",
    "checkout",
    "order-complete",
    "order-payment",
    "order-list",
    "order-detail",
    "admin-skus",
    "admin-orders",
    "admin-order-detail",
}


# trace: SEQ-002, EC-025, EC-037
def safe_next(value) -> str | None:
    """戻り先は「/」で始まり「//」「/\\」で始まらない、URL解決できる同一サイト内の画面パス
    （/api 以外）だけを採用する。NUL（U+0000）・制御文字を含む値は破棄する（EC-037）。"""

    if not isinstance(value, str) or not value.startswith("/") or value.startswith(("//", "/\\")):
        return None
    if any(char in value for char in "\\\r\n\t\x00"):
        return None
    path = value.split("?", 1)[0]
    if path == "/api" or path.startswith("/api/"):
        return None
    try:
        match = resolve(path)
    except Resolver404:
        return None
    if match.namespace != "web" or match.url_name not in RETURNABLE_SCREENS:
        return None
    return value


# trace: SEQ-001
@require_http_methods(["GET", "POST"])
@screen("FR-001")
def register_view(request):
    """SCR-003 会員登録。成功時は SCR-004 へ遷移し完了メッセージを表示する（自動ログインしない）。"""

    if request.method == "GET":
        return render(request, "web/register.html", {"page_title": "会員登録", "values": {}})

    def handle():
        data = {
            "email": request.POST.get("email", ""),
            "password": request.POST.get("password", ""),
            "password_confirmation": request.POST.get("password_confirmation", ""),
            "name": request.POST.get("name", ""),
        }
        values = {"email": data["email"], "name": data["name"]}
        context = {"page_title": "会員登録", "values": values}
        try:
            accounts.register(request.actor, data)
        except ValidationError as error:
            context["errors"] = field_errors(error)
            return rerender(render(request, "web/register.html", context), reverse("web:register"))
        except BusinessError:
            context["page_error"] = EMAIL_TAKEN_MESSAGE
            return rerender(render(request, "web/register.html", context), reverse("web:register"),
                            EMAIL_TAKEN_MESSAGE)
        return redirect_with(request, reverse("web:login"), "success", REGISTERED_MESSAGE)

    return guarded(request, handle, reverse("web:register"))


# trace: SEQ-002, EC-032
@require_http_methods(["GET", "POST"])
@screen("FR-002")
def login_view(request):
    """SCR-004 ログイン。成功時は戻り先（検証済み）または利用者区分の既定画面へ遷移する。"""

    if request.method == "GET":
        context = {"page_title": "ログイン", "next": safe_next(request.GET.get("next")) or "", "values": {}}
        return render(request, "web/login.html", context)

    next_path = safe_next(request.POST.get("next")) or ""

    def handle():
        data = {"email": request.POST.get("email", ""), "password": request.POST.get("password", "")}
        context = {"page_title": "ログイン", "next": next_path, "values": {"email": data["email"]}}
        login_url = reverse("web:login")
        try:
            user = accounts.login_web(request, data)
        except ValidationError as error:
            context["errors"] = field_errors(error)
            return rerender(render(request, "web/login.html", context), login_url)
        except InvalidCredentials:
            context["page_error"] = INVALID_CREDENTIALS_MESSAGE
            return rerender(render(request, "web/login.html", context), login_url, INVALID_CREDENTIALS_MESSAGE)
        default = reverse("web:admin-orders") if user.role == ROLE_ADMIN else reverse("web:product-list")
        return redirect_with(request, next_path or default)

    return guarded(request, handle, reverse("web:login"))


# trace: SEQ-003
@require_POST
@screen("FR-003", origin="web:product-list")
def logout_view(request):
    """共通表示のログアウト。SCR-001 へ遷移し「ログアウトしました。」を表示する。"""

    def handle():
        accounts.logout_web(request, request.actor)
        return redirect_with(request, reverse("web:product-list"), "success", LOGGED_OUT_MESSAGE)

    return guarded(request, handle, reverse("web:product-list"))
