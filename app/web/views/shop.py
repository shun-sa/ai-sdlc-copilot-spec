# trace: CMP-001, IF-028, SEQ-004, SEQ-005, SEQ-006
"""SCR-001 商品一覧・SCR-002 商品詳細（カートに入れる）・SCR-005 カート（数量変更・削除・クーポン）。"""

from __future__ import annotations

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from cart import services as cart
from catalog import services as catalog
from core.errors import BusinessError, ValidationError
from core.text import digits_to_int, is_digits
from web import formatting
from web.decorators import screen

from .common import SEARCH_ERROR, field_errors, guarded, pager, redirect_with, rerender

SORT_CHOICES = [
    ("newest", "新着順"),
    ("price_asc", "価格の安い順"),
    ("price_desc", "価格の高い順"),
    ("name", "商品名順"),
]
SEARCH_FIELD_LABELS = {"category_id": "商品分類", "sort": "並び順", "page": "ページ"}
LIMIT_TEMPLATE = "同じ規格は1注文につき10個までです（現在のカート内数量：{current}個）。"
STOCK_TEMPLATE = "在庫が不足しています（現在の在庫数量：{stock}個）。"


# trace: SEQ-005
def cart_error_message(error: BusinessError) -> str:
    """カート操作（FR-021・FR-022）の業務エラーの画面文言。"""

    if error.code == "QUANTITY_LIMIT_EXCEEDED":
        return LIMIT_TEMPLATE.format(current=error.context.get("current_quantity", 0))
    if error.code == "OUT_OF_STOCK":
        items = error.context.get("items") or [{}]
        return STOCK_TEMPLATE.format(stock=items[0].get("stock_quantity", 0))
    return error.message


# trace: SEQ-006
def coupon_error_message(error: BusinessError) -> str:
    """クーポン適用（FR-024）の業務エラーの画面文言（SCR-005-OP03）。"""

    context = error.context
    if error.code == "CART_EMPTY":
        return "カートに商品がないため、クーポンを適用できません。"
    if error.code == "COUPON_ALREADY_APPLIED":
        return (
            f"クーポンは1注文につき1枚までです（適用中のクーポン：{context.get('coupon_code')}）。"
            "別のクーポンを使う場合は、適用中のクーポンを解除してください。"
        )
    if error.code == "COUPON_NOT_FOUND":
        return "入力したクーポンコードは存在しません。"
    if error.code == "COUPON_NOT_STARTED":
        period = formatting.period_text(context["valid_from"], context["valid_to"])
        return f"このクーポンは有効期間の開始前です（有効期間：{period}）。"
    if error.code == "COUPON_EXPIRED":
        period = formatting.period_text(context["valid_from"], context["valid_to"])
        return f"このクーポンは有効期間が終了しています（有効期間：{period}）。"
    if error.code == "COUPON_MINIMUM_NOT_MET":
        return (
            f"小計が最低購入金額に達していません（最低購入金額：{context['minimum_amount']:,}円、"
            f"現在の小計：{context['subtotal']:,}円）。"
        )
    return error.message


# trace: SEQ-004
def _category_tree(categories, selected: str) -> list[dict]:
    return [
        {"category": item, "selected": str(item.category_id) == selected, "indent": item.depth - 1}
        for item in categories
    ]


# trace: SEQ-004
@require_GET
@screen("FR-011")
def product_list(request):
    """SCR-001 商品一覧（FR-010 商品分類一覧・FR-011 商品一覧検索）。"""

    params = {
        "category_id": request.GET.get("category_id", ""),
        "keyword": request.GET.get("keyword", ""),
        "sort": request.GET.get("sort", ""),
    }
    query = dict(params, page=request.GET.get("page"))
    categories = catalog.list_categories()
    context = {
        "page_title": "商品一覧",
        "params": params,
        "sort_choices": SORT_CHOICES,
        "current_sort": params["sort"] or "newest",
        "categories": _category_tree(categories, params["category_id"]),
        "selected_category": next(
            (item for item in categories if str(item.category_id) == params["category_id"]), None
        ),
    }
    try:
        page = catalog.search_products(query)
    except ValidationError as error:
        errors = field_errors(error)
        context["keyword_error"] = errors.pop("keyword", "")
        context["search_errors"] = [
            f"{SEARCH_FIELD_LABELS.get(name, name)}：{reason}" for name, reason in errors.items()
        ]
        context["search_error"] = SEARCH_ERROR if errors else ""
        return render(request, "web/product_list.html", context)
    context["page"] = page
    context["pager"] = pager(page, reverse("web:product-list"), params)
    return render(request, "web/product_list.html", context)


# trace: SEQ-004
def _product_context(request, product_id, *, values=None, errors=None, page_error=None) -> dict:
    product = catalog.get_product(product_id)
    in_stock = [sku for sku in product.skus if sku.in_stock]
    selected = (values or {}).get("sku_id") or (str(in_stock[0].sku_id) if in_stock else "")
    return {
        "page_title": "商品詳細",
        "product": product,
        "all_out_of_stock": not in_stock,
        "selected_sku": selected,
        "quantity_value": (values or {}).get("quantity", "1"),
        "errors": errors or {},
        "page_error": page_error,
    }


# trace: SEQ-004
@require_GET
@screen("FR-012")
def product_detail(request, product_id):
    """SCR-002 商品詳細（FR-012）。管理者には規格・数量の選択とカートに入れるを表示しない。"""

    return render(request, "web/product_detail.html", _product_context(request, product_id))


# trace: SEQ-005
def form_int(value):
    """フォームの文字列を整数に変換する（数字だけの場合）。それ以外はそのまま渡しサービスが判定する。

    整数変換上限（既定4300桁）を超える数字列は DB の整数上限を超える値（OVERSIZED_INT）とし、在庫単位IDは
    対象なし（FR-021 手順4）、数量は上限超過（FR-021 手順7・FR-022）としてサービスが判定する。
    """

    if isinstance(value, str) and is_digits(value.strip()):
        return digits_to_int(value.strip())
    return value


# trace: SEQ-005
@require_POST
@screen("FR-021", origin="web:product-detail")
def add_to_cart(request, product_id):
    """SCR-002 カートに入れる（FR-021）。成功・失敗とも商品詳細に留まる。"""

    origin = reverse("web:product-detail", kwargs={"product_id": product_id})

    def handle():
        values = {"sku_id": request.POST.get("sku_id", ""), "quantity": request.POST.get("quantity", "")}
        data = {
            "sku_id": None if values["sku_id"] == "" else form_int(values["sku_id"]),
            "quantity": form_int(values["quantity"]),
        }
        try:
            view = cart.add_item(request.actor, data)
        except ValidationError as error:
            context = _product_context(request, product_id, values=values, errors=field_errors(error))
            return rerender(render(request, "web/product_detail.html", context), origin)
        except BusinessError as error:
            message = cart_error_message(error)
            context = _product_context(request, product_id, values=values, page_error=message)
            return rerender(render(request, "web/product_detail.html", context), origin, message)
        added = next((item for item in view.items if item.sku_id == data["sku_id"]), None)
        spec = added.spec_name if added else ""
        message = f"カートに追加しました（{spec}、{data['quantity']}個）。"
        return redirect_with(request, origin, "success", message)

    return guarded(request, handle, origin)


# trace: SEQ-005
def _cart_page(request, *, values=None, item_errors=None, coupon_error=None, page_error=None, view=None):
    view = view or cart.get_cart(request.actor)
    context = {
        "page_title": "カート",
        "cart": view,
        "quantity_values": values or {},
        "item_errors": item_errors or {},
        "coupon_error": coupon_error,
        "coupon_value": (values or {}).get("coupon_code", ""),
        "page_error": page_error,
    }
    return render(request, "web/cart.html", context)


# trace: SEQ-005
@require_GET
@screen("FR-020")
def cart_view(request):
    """SCR-005 カート（FR-020・FR-026）。"""

    return _cart_page(request)


# trace: SEQ-005
@require_POST
@screen("FR-022", origin="web:cart")
def change_quantity(request, cart_item_id):
    """SCR-005 数量を変更（FR-022）。"""

    origin = reverse("web:cart")

    def handle():
        raw = request.POST.get("quantity", "")
        try:
            cart.change_quantity(request.actor, cart_item_id, {"quantity": form_int(raw)})
        except ValidationError as error:
            response = _cart_page(
                request,
                values={str(cart_item_id): raw},
                item_errors={str(cart_item_id): field_errors(error).get("quantity", "")},
            )
            return rerender(response, origin)
        except BusinessError as error:
            message = cart_error_message(error)
            return rerender(_cart_page(request, values={str(cart_item_id): raw}, page_error=message), origin, message)
        return redirect_with(request, origin, "success", "数量を変更しました。")

    return guarded(request, handle, origin)


# trace: SEQ-005
@require_POST
@screen("FR-023", origin="web:cart")
def remove_item(request, cart_item_id):
    """SCR-005 削除（FR-023。確認ダイアログで承諾した場合だけ送信される）。"""

    origin = reverse("web:cart")

    def handle():
        cart.remove_item(request.actor, cart_item_id)
        return redirect_with(request, origin, "success", "カートから削除しました。")

    return guarded(request, handle, origin)


# trace: SEQ-006
@require_POST
@screen("FR-024", origin="web:cart")
def apply_coupon(request):
    """SCR-005 クーポンの適用する（FR-024）。"""

    origin = reverse("web:cart")

    def handle():
        code = request.POST.get("coupon_code", "")
        try:
            cart.apply_coupon(request.actor, {"coupon_code": code})
        except ValidationError as error:
            response = _cart_page(
                request, values={"coupon_code": code}, coupon_error=field_errors(error).get("coupon_code")
            )
            return rerender(response, origin)
        except BusinessError as error:
            message = coupon_error_message(error)
            return rerender(_cart_page(request, values={"coupon_code": code}, page_error=message), origin, message)
        return redirect_with(request, origin, "success", "クーポンを適用しました。")

    return guarded(request, handle, origin)


# trace: SEQ-006
@require_POST
@screen("FR-025", origin="web:cart")
def remove_coupon(request):
    """SCR-005 クーポンの解除する（FR-025）。"""

    origin = reverse("web:cart")

    def handle():
        cart.remove_coupon(request.actor)
        return redirect_with(request, origin, "success", "クーポンを解除しました。")

    return guarded(request, handle, origin)
