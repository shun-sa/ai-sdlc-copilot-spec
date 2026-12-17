# trace: CMP-001, IF-028, SEQ-007, SEQ-008, SEQ-009, SEQ-010
"""SCR-006 注文手続き・SCR-007 注文完了・SCR-008 支払・SCR-009 注文履歴一覧・SCR-010 注文詳細（キャンセル）。"""

from __future__ import annotations

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts import services as accounts
from cart import services as cart
from core.errors import BusinessError, PaymentServiceError, ValidationError
from orders import services as orders
from orders.prefectures import PREFECTURES
from payments import services as payments
from web import formatting
from web.decorators import screen

from .common import SEARCH_ERROR, field_errors, guarded, pager, redirect_with, rerender

CART_EMPTY_MESSAGE = "カートに商品がありません。"
SHIPPING_FIELDS = ("recipient_name", "postal_code", "prefecture_code", "address1", "address2", "phone_number")


# trace: SEQ-007
def _checkout_page(request, view, *, values=None, errors=None, page_error=None, page_error_items=None):
    total = view.amounts.total
    context = {
        "page_title": "注文手続き（配送先入力・確認）",
        "cart": view,
        "values": values or {},
        "errors": errors or {},
        "page_error": page_error,
        "page_error_items": page_error_items or [],
        "prefectures": PREFECTURES,
        "confirm_message": f"合計（税込）{total:,}円で注文を確定します。よろしいですか？",
    }
    return render(request, "web/checkout.html", context)


# trace: SEQ-007
def _item_label(view, sku_id) -> str:
    item = next((row for row in view.items if row.sku_id == sku_id), None)
    return f"{item.product_name}（{item.spec_name}）" if item else str(sku_id)


# trace: SEQ-007
def _order_error(error: BusinessError, view) -> tuple[str, list[str]]:
    """注文確定（FR-030）の業務エラーの画面文言（SCR-006-OP01）と一覧。"""

    context = error.context
    if error.code == "PRODUCT_NOT_AVAILABLE":
        return (
            "販売を終了した商品がカートに含まれています。カートから削除してください。",
            [_item_label(view, sku_id) for sku_id in context.get("sku_ids", [])],
        )
    if error.code == "QUANTITY_LIMIT_EXCEEDED":
        label = _item_label(view, context.get("sku_id"))
        return (
            f"同じ規格は1注文につき10個までです（対象：{label}、カート内数量：{context.get('current_quantity')}個）。"
            "カートで数量を変更してください。",
            [],
        )
    if error.code in ("COUPON_NOT_STARTED", "COUPON_EXPIRED"):
        period = formatting.period_text(context["valid_from"], context["valid_to"])
        return (
            f"適用中のクーポンは利用できません（有効期間：{period}）。"
            "カートでクーポンを解除するか、条件を満たしてから注文してください。",
            [],
        )
    if error.code == "COUPON_MINIMUM_NOT_MET":
        return (
            f"適用中のクーポンは利用できません（最低購入金額：{context['minimum_amount']:,}円、"
            f"現在の小計：{context['subtotal']:,}円）。カートでクーポンを解除するか、条件を満たしてから注文してください。",
            [],
        )
    if error.code == "OUT_OF_STOCK":
        return (
            "在庫が不足している商品があります。カートで数量を変更してください。",
            [f"{item['sku']}：現在の在庫数量 {item['stock_quantity']}個" for item in context.get("items", [])],
        )
    return error.message, []


# trace: SEQ-007
@require_http_methods(["GET", "POST"])
@screen("FR-030", origin="web:checkout")
def checkout(request):
    """SCR-006 注文手続き（FR-020・FR-026・FR-030）。確認ダイアログで承諾した場合だけ確定を送信する。"""

    cart_url = reverse("web:cart")
    if request.method == "GET":
        view = cart.get_cart(request.actor)
        if not view.items:
            return redirect_with(request, cart_url, "info", CART_EMPTY_MESSAGE).response
        defaults = {"recipient_name": accounts.get_me(request.actor).name}
        return _checkout_page(request, view, values=defaults)

    origin = reverse("web:checkout")

    def handle():
        values = {name: request.POST.get(name, "") for name in SHIPPING_FIELDS}
        try:
            detail = orders.place_order(request.actor, values)
        except ValidationError as error:
            response = _checkout_page(request, cart.get_cart(request.actor), values=values,
                                      errors=field_errors(error))
            return rerender(response, origin)
        except BusinessError as error:
            if error.code == "CART_EMPTY":
                return redirect_with(request, cart_url, "error", CART_EMPTY_MESSAGE)
            view = cart.get_cart(request.actor)
            message, items = _order_error(error, view)
            response = _checkout_page(request, view, values=values, page_error=message, page_error_items=items)
            return rerender(response, origin, message)
        return redirect_with(request, reverse("web:order-complete", kwargs={"order_id": detail.order_id}))

    return guarded(request, handle, origin)


# trace: SEQ-007
@require_GET
@screen("FR-033")
def order_complete(request, order_id):
    """SCR-007 注文完了（FR-033 の注文番号・合計・状態）。再表示で注文確定は再実行されない。"""

    detail = orders.get_my_order(request.actor, order_id)
    return render(request, "web/order_complete.html", {"page_title": "注文完了", "order": detail})


# trace: SEQ-008
def _not_payable_message(status: str) -> str:
    return f"この注文は支払できません（現在の状態：{formatting.status_label(status)}）。"


# trace: SEQ-008
def _payment_page(request, detail, *, page_error=None, errors=None, value="approve"):
    context = {
        "page_title": "支払（模擬決済）",
        "order": detail,
        "page_error": page_error,
        "errors": errors or {},
        "instruction": value,
    }
    return render(request, "web/payment.html", context)


# trace: SEQ-008
@require_http_methods(["GET", "POST"])
@screen("FR-031", origin="web:order-payment")
def payment(request, order_id):
    """SCR-008 支払（模擬決済、FR-031）。注文受付の注文だけを表示する。"""

    detail_url = reverse("web:order-detail", kwargs={"order_id": order_id})
    if request.method == "GET":
        detail = orders.get_my_order(request.actor, order_id)
        if not detail.can_pay:
            return redirect_with(request, detail_url, "error", _not_payable_message(detail.status)).response
        return _payment_page(request, detail)

    origin = reverse("web:order-payment", kwargs={"order_id": order_id})

    def handle():
        value = request.POST.get("mock_instruction", "")
        try:
            payments.pay(request.actor, order_id, {"mock_instruction": value})
        except ValidationError as error:
            detail = orders.get_my_order(request.actor, order_id)
            response = _payment_page(request, detail, errors=field_errors(error), value=value)
            return rerender(response, origin)
        except PaymentServiceError:
            message = (
                "決済サービスとの通信でエラーが発生しました。お支払いは完了していません。"
                "時間をおいて再度お支払いください。"
            )
            detail = orders.get_my_order(request.actor, order_id)
            return rerender(_payment_page(request, detail, page_error=message, value=value), origin, message)
        except BusinessError as error:
            if error.code == "INVALID_ORDER_STATUS":
                message = _not_payable_message(error.context.get("current_status"))
                return redirect_with(request, detail_url, "error", message)
            message = "決済が承認されませんでした。お支払いは完了していません。再度お支払いください。"
            detail = orders.get_my_order(request.actor, order_id)
            return rerender(_payment_page(request, detail, page_error=message, value=value), origin, message)
        return redirect_with(request, detail_url, "success", "支払が完了しました。")

    return guarded(request, handle, origin)


# trace: SEQ-009
@require_GET
@screen("FR-032")
def order_list(request):
    """SCR-009 注文履歴一覧（FR-032）。"""

    context = {"page_title": "注文履歴"}
    try:
        page = orders.list_my_orders(request.actor, {"page": request.GET.get("page")})
    except ValidationError as error:
        context["search_error"] = SEARCH_ERROR
        context["search_errors"] = [f"ページ：{reason}" for reason in field_errors(error).values()]
        return render(request, "web/order_list.html", context)
    context["page"] = page
    context["pager"] = pager(page, reverse("web:order-list"), {})
    return render(request, "web/order_list.html", context)


# trace: SEQ-009
@require_GET
@screen("FR-033")
def order_detail(request, order_id):
    """SCR-010 注文詳細（FR-033）。決済記録は表示しない。"""

    detail = orders.get_my_order(request.actor, order_id)
    cancel_message = f"注文 {detail.order_number} をキャンセルします。よろしいですか？"
    if detail.status == "paid":
        cancel_message += "返金は当社が5営業日以内に行います。"
    context = {"page_title": "注文詳細", "order": detail, "cancel_message": cancel_message}
    return render(request, "web/order_detail.html", context)


# trace: SEQ-010
@require_POST
@screen("FR-034", origin="web:order-detail")
def cancel_order(request, order_id):
    """SCR-010 キャンセルする（FR-034。確認ダイアログで承諾した場合だけ送信される）。"""

    origin = reverse("web:order-detail", kwargs={"order_id": order_id})

    def handle():
        try:
            detail = orders.cancel_my_order(request.actor, order_id)
        except BusinessError as error:
            status = formatting.status_label(error.context.get("current_status"))
            return redirect_with(request, origin, "error", f"この注文はキャンセルできません（現在の状態：{status}）。")
        message = "注文をキャンセルしました。"
        if detail.paid_at is not None:
            message += "返金は当社が5営業日以内に行います。"
        return redirect_with(request, origin, "success", message)

    return guarded(request, handle, origin)
