# trace: CMP-001, IF-028, SEQ-010, SEQ-011, SEQ-012
"""SCR-101 在庫単位一覧（管理）・SCR-102 注文一覧（管理）・SCR-103 注文詳細（管理）と出荷・配達完了・キャンセル。"""

from __future__ import annotations

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from catalog import services as catalog
from core.errors import BusinessError, ValidationError
from orders import services as orders
from orders.state_machine import STATUS_LABELS, STATUSES
from web import formatting
from web.decorators import screen

from .common import SEARCH_ERROR, field_errors, guarded, pager, redirect_with, rerender

LOW_STOCK_CHOICES = [("false", "指定しない"), ("true", "指定する")]
SKU_FIELD_LABELS = {"supplier_id": "仕入先", "page": "ページ", "low_stock_only": "低在庫のみ"}
ORDER_QUERY_SESSION_KEY = "admin_orders_query"


# trace: SEQ-011
@require_GET
@screen("FR-040")
def sku_list(request):
    """SCR-101 在庫単位一覧（管理、FR-040）。仕入先の選択肢は list_suppliers。"""

    params = {
        "sku": request.GET.get("sku", ""),
        "product_name": request.GET.get("product_name", ""),
        "supplier_id": request.GET.get("supplier_id", ""),
        "low_stock_only": request.GET.get("low_stock_only", ""),
    }
    context = {
        "page_title": "在庫単位一覧（管理）",
        "params": params,
        "suppliers": catalog.list_suppliers(request.actor),
        "low_stock_choices": LOW_STOCK_CHOICES,
    }
    try:
        page = catalog.list_skus_admin(request.actor, dict(params, page=request.GET.get("page")))
    except ValidationError as error:
        errors = field_errors(error)
        context["errors"] = errors
        listed = {name: reason for name, reason in errors.items() if name in SKU_FIELD_LABELS}
        if listed:
            context["search_error"] = SEARCH_ERROR
            context["search_errors"] = [f"{SKU_FIELD_LABELS[name]}：{reason}" for name, reason in listed.items()]
        return render(request, "web/admin/sku_list.html", context)
    context["page"] = page
    context["pager"] = pager(page, reverse("web:admin-skus"), params)
    return render(request, "web/admin/sku_list.html", context)


# trace: SEQ-012
@require_GET
@screen("FR-041")
def order_list(request):
    """SCR-102 注文一覧（管理、FR-041）。検索条件・ページは注文詳細の「注文一覧へ戻る」で復元する。"""

    params = {
        "order_number": request.GET.get("order_number", ""),
        "status": request.GET.getlist("status"),
        "ordered_from": request.GET.get("ordered_from", ""),
        "ordered_to": request.GET.get("ordered_to", ""),
        "buyer_email": request.GET.get("buyer_email", ""),
    }
    context = {
        "page_title": "注文一覧（管理）",
        "params": params,
        "status_choices": [(status, STATUS_LABELS[status]) for status in STATUSES],
    }
    try:
        page = orders.search_orders_admin(request.actor, dict(params, page=request.GET.get("page")))
    except ValidationError as error:
        errors = field_errors(error)
        context["errors"] = errors
        if "page" in errors:
            context["search_error"] = SEARCH_ERROR
            context["search_errors"] = [f"ページ：{errors['page']}"]
        return render(request, "web/admin/order_list.html", context)
    request.session[ORDER_QUERY_SESSION_KEY] = request.GET.urlencode()
    context["page"] = page
    context["pager"] = pager(page, reverse("web:admin-orders"), params)
    return render(request, "web/admin/order_list.html", context)


# trace: SEQ-012
def _detail_page(request, detail, *, values=None, errors=None, page_error=None):
    number = detail.order_number
    cancel_message = f"注文 {number} をキャンセルし、在庫を戻します。よろしいですか？"
    if detail.status == "paid":
        cancel_message += "返金は本システム外で5営業日以内に行ってください。"
    saved = request.session.get(ORDER_QUERY_SESSION_KEY)
    back_url = reverse("web:admin-orders") + (f"?{saved}" if saved else "")
    context = {
        "page_title": "注文詳細（管理）",
        "order": detail,
        "values": values or {},
        "errors": errors or {},
        "page_error": page_error,
        "ship_message": f"注文 {number} を出荷済にします。よろしいですか？",
        "deliver_message": f"注文 {number} を配達完了にします。よろしいですか？",
        "cancel_message": cancel_message,
        "back_url": back_url,
    }
    return render(request, "web/admin/order_detail.html", context)


# trace: SEQ-012
@require_GET
@screen("FR-042")
def order_detail(request, order_id):
    """SCR-103 注文詳細（管理、FR-042）。支払の操作は表示しない。"""

    return _detail_page(request, orders.get_order_admin(request.actor, order_id))


# trace: SEQ-012
def _status_message(prefix: str, error: BusinessError) -> str:
    return f"{prefix}（現在の状態：{formatting.status_label(error.context.get('current_status'))}）。"


# trace: SEQ-012
@require_POST
@screen("FR-043", origin="web:admin-order-detail")
def ship(request, order_id):
    """SCR-103 出荷登録（FR-043。確認ダイアログで承諾した場合だけ送信される）。"""

    origin = reverse("web:admin-order-detail", kwargs={"order_id": order_id})

    def handle():
        tracking = request.POST.get("tracking_number", "")
        try:
            orders.ship_order(request.actor, order_id, {"tracking_number": tracking})
        except ValidationError as error:
            detail = orders.get_order_admin(request.actor, order_id)
            response = _detail_page(request, detail, values={"tracking_number": tracking},
                                    errors=field_errors(error))
            return rerender(response, origin)
        except BusinessError as error:
            return redirect_with(request, origin, "error", _status_message("この注文は出荷登録できません", error))
        return redirect_with(request, origin, "success", "出荷登録しました。")

    return guarded(request, handle, origin)


# trace: SEQ-012
@require_POST
@screen("FR-044", origin="web:admin-order-detail")
def deliver(request, order_id):
    """SCR-103 配達完了登録（FR-044。確認ダイアログで承諾した場合だけ送信される）。"""

    origin = reverse("web:admin-order-detail", kwargs={"order_id": order_id})

    def handle():
        try:
            orders.deliver_order(request.actor, order_id)
        except BusinessError as error:
            return redirect_with(request, origin, "error", _status_message("この注文は配達完了登録できません", error))
        return redirect_with(request, origin, "success", "配達完了を登録しました。")

    return guarded(request, handle, origin)


# trace: SEQ-010
@require_POST
@screen("FR-045", origin="web:admin-order-detail")
def cancel(request, order_id):
    """SCR-103 キャンセル（FR-045。確認ダイアログで承諾した場合だけ送信される）。"""

    origin = reverse("web:admin-order-detail", kwargs={"order_id": order_id})

    def handle():
        try:
            orders.cancel_order_admin(request.actor, order_id)
        except BusinessError as error:
            return redirect_with(request, origin, "error", _status_message("この注文はキャンセルできません", error))
        return redirect_with(request, origin, "success", "注文をキャンセルしました。在庫を戻しました。")

    return guarded(request, handle, origin)

