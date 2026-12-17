# trace: CMP-001
"""全画面共通の表示内容（UI-05／UI-06、UI-44）：ログイン中の氏名（FR-004）とカート合計点数（FR-020）。

サービスが AuthenticationRequired を送出した場合（--reset で要求者の利用者行が削除済み）は、
web.middleware の業務例外の表示先振分けでログイン状態の喪失として扱う。
"""

from __future__ import annotations

from accounts import services as accounts
from accounts.services import actor_of
from cart import services as cart
from core.access import ROLE_ADMIN, ROLE_BUYER

VERIFICATION_NOTICE = "稼働確認用：決済・出荷は模擬です。実際の支払・商品発送は行いません。"
SITE_NAME = "MiniCommerce"


def common(request) -> dict:
    actor = actor_of(getattr(request, "user", None))
    context = {
        "verification_notice": VERIFICATION_NOTICE,
        "site_name": SITE_NAME,
        "nav_admin": actor.role == ROLE_ADMIN,
        "nav_buyer": actor.role == ROLE_BUYER,
        "nav_visitor": not actor.is_authenticated,
        "current_user_name": None,
        "cart_total_quantity": None,
        "header_keyword": "",
        "header_category_id": "",
        "header_sort": "",
    }
    if getattr(request, "mc_minimal_context", False):
        return context
    if actor.is_authenticated:
        context["current_user_name"] = accounts.get_me(actor).name
    if actor.role == ROLE_BUYER:
        context["cart_total_quantity"] = cart.get_cart(actor).total_quantity
    match = getattr(request, "resolver_match", None)
    if match is not None and match.view_name == "web:product-list":
        context["header_keyword"] = request.GET.get("keyword", "")
        context["header_category_id"] = request.GET.get("category_id", "")
        context["header_sort"] = request.GET.get("sort", "")
    return context
