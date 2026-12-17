# trace: CMP-002, IF-001, IF-002, IF-003, IF-004, IF-005, IF-006, IF-007, IF-008, IF-009, IF-010, IF-011, IF-012
# trace: IF-013, IF-014, IF-015, IF-016, IF-017, IF-018, IF-019, IF-020, IF-021, IF-022, IF-023, IF-024, IF-025
"""Web API のビュー（/api・/api/admin の24操作）。

各ビューは HTTPメソッド→操作ID の表（operations）を持ち、権限クラスが許可区分表で判定する。
要求本文の取得とサービス（IF-029）の呼出し、応答の JSON 化と成功ステータスの決定だけを行う。
"""

from __future__ import annotations

import json

from rest_framework.response import Response
from rest_framework.views import APIView

from accounts import services as accounts
from accounts.services import actor_of
from cart import services as cart
from catalog import services as catalog
from core import errors
from core.text import digits_to_int
from orders import services as orders
from payments import services as payments

from . import presenters

BODY_REASON = "要求本文をJSONオブジェクトとして解釈できません。"


# trace: IF-001
def _reject_constant(value: str):
    raise ValueError(value)


# trace: IF-001
def _parse_int(text: str) -> int:
    """JSON の整数。整数変換上限（既定4300桁）を超える桁数も例外にせず、DB の整数上限を超える値として扱う。"""

    if text.startswith("-"):
        return -digits_to_int(text[1:])
    return digits_to_int(text)


# trace: IF-001
def json_body(request, *, optional: bool = False) -> dict:
    """要求本文を JSON オブジェクトとして取得する。解釈できない・オブジェクトでない場合は field=body の入力エラー。"""

    raw = request.body or b""
    if not raw.strip():
        if optional:
            return {}
        raise errors.ValidationError([errors.FieldError("body", BODY_REASON)])
    try:
        data = json.loads(raw.decode("utf-8"), parse_constant=_reject_constant, parse_int=_parse_int)
    except (UnicodeDecodeError, ValueError):
        raise errors.ValidationError([errors.FieldError("body", BODY_REASON)]) from None
    if data is None and optional:
        return {}
    if not isinstance(data, dict):
        raise errors.ValidationError([errors.FieldError("body", BODY_REASON)])
    return data


# trace: IF-001
def query_of(request, *names: str, lists: tuple[str, ...] = ()) -> dict:
    params = request.query_params
    query = {name: params.get(name) for name in names}
    for name in lists:
        query[name] = params.getlist(name)
    return query


# trace: IF-001
class OperationView(APIView):
    """操作ID表を持つ API ビューの基底。未定義メソッドは 405。"""

    operations: dict[str, str] = {}

    def get_actor(self):
        return actor_of(self.request.user)

    @classmethod
    def as_view(cls, **initkwargs):
        cls.http_method_names = [method.lower() for method in cls.operations]
        return super().as_view(**initkwargs)


# trace: IF-002
class RegisterView(OperationView):
    operations = {"POST": "FR-001"}

    def post(self, request):
        user = accounts.register(self.get_actor(), json_body(request))
        return Response(presenters.to_json(user), status=201)


# trace: IF-003
class LoginView(OperationView):
    operations = {"POST": "FR-002"}

    def post(self, request):
        return Response(presenters.login(accounts.login_api(json_body(request))))


# trace: IF-004
class LogoutView(OperationView):
    operations = {"POST": "FR-003"}

    def post(self, request):
        accounts.logout_api(self.get_actor(), request.auth.token_digest)
        return Response(status=204)


# trace: IF-005
class MeView(OperationView):
    operations = {"GET": "FR-004"}

    def get(self, request):
        return Response(presenters.to_json(accounts.get_me(self.get_actor())))


# trace: IF-006
class CategoriesView(OperationView):
    operations = {"GET": "FR-010"}

    def get(self, request):
        return Response(presenters.to_json(catalog.list_categories()))


# trace: IF-007
class ProductsView(OperationView):
    operations = {"GET": "FR-011"}

    def get(self, request):
        query = query_of(request, "category_id", "keyword", "sort", "page")
        return Response(presenters.page(catalog.search_products(query)))


# trace: IF-008
class ProductDetailView(OperationView):
    operations = {"GET": "FR-012"}

    def get(self, request, product_id):
        return Response(presenters.to_json(catalog.get_product(product_id)))


# trace: IF-009
class CartView(OperationView):
    operations = {"GET": "FR-020"}

    def get(self, request):
        return Response(presenters.to_json(cart.get_cart(self.get_actor())))


# trace: IF-010
class CartItemsView(OperationView):
    operations = {"POST": "FR-021"}

    def post(self, request):
        return Response(presenters.to_json(cart.add_item(self.get_actor(), json_body(request))))


# trace: IF-011, IF-012
class CartItemView(OperationView):
    operations = {"PATCH": "FR-022", "DELETE": "FR-023"}

    def patch(self, request, cart_item_id):
        view = cart.change_quantity(self.get_actor(), cart_item_id, json_body(request))
        return Response(presenters.to_json(view))

    def delete(self, request, cart_item_id):
        return Response(presenters.to_json(cart.remove_item(self.get_actor(), cart_item_id)))


# trace: IF-013, IF-014
class CouponView(OperationView):
    operations = {"POST": "FR-024", "DELETE": "FR-025"}

    def post(self, request):
        return Response(presenters.to_json(cart.apply_coupon(self.get_actor(), json_body(request))))

    def delete(self, request):
        return Response(presenters.to_json(cart.remove_coupon(self.get_actor())))


# trace: IF-015, IF-017
class OrdersView(OperationView):
    operations = {"GET": "FR-032", "POST": "FR-030"}

    def get(self, request):
        return Response(presenters.page(orders.list_my_orders(self.get_actor(), query_of(request, "page"))))

    def post(self, request):
        detail = orders.place_order(self.get_actor(), json_body(request))
        return Response(presenters.to_json(detail), status=201)


# trace: IF-018
class OrderDetailView(OperationView):
    operations = {"GET": "FR-033"}

    def get(self, request, order_id):
        return Response(presenters.to_json(orders.get_my_order(self.get_actor(), order_id)))


# trace: IF-016
class PaymentView(OperationView):
    operations = {"POST": "FR-031"}

    def post(self, request, order_id):
        detail = payments.pay(self.get_actor(), order_id, json_body(request, optional=True))
        return Response(presenters.to_json(detail))


# trace: IF-019
class OrderCancelView(OperationView):
    operations = {"POST": "FR-034"}

    def post(self, request, order_id):
        return Response(presenters.to_json(orders.cancel_my_order(self.get_actor(), order_id)))


# trace: IF-020
class AdminSkusView(OperationView):
    operations = {"GET": "FR-040"}

    def get(self, request):
        query = query_of(request, "sku", "product_name", "supplier_id", "low_stock_only", "page")
        return Response(presenters.page(catalog.list_skus_admin(self.get_actor(), query)))


# trace: IF-021
class AdminOrdersView(OperationView):
    operations = {"GET": "FR-041"}

    def get(self, request):
        query = query_of(request, "order_number", "ordered_from", "ordered_to", "buyer_email", "page",
                         lists=("status",))
        return Response(presenters.page(orders.search_orders_admin(self.get_actor(), query)))


# trace: IF-022
class AdminOrderDetailView(OperationView):
    operations = {"GET": "FR-042"}

    def get(self, request, order_id):
        return Response(presenters.to_json(orders.get_order_admin(self.get_actor(), order_id)))


# trace: IF-023
class AdminShipmentView(OperationView):
    operations = {"POST": "FR-043"}

    def post(self, request, order_id):
        detail = orders.ship_order(self.get_actor(), order_id, json_body(request, optional=True))
        return Response(presenters.to_json(detail))


# trace: IF-024
class AdminDeliveryView(OperationView):
    operations = {"POST": "FR-044"}

    def post(self, request, order_id):
        return Response(presenters.to_json(orders.deliver_order(self.get_actor(), order_id)))


# trace: IF-025
class AdminCancelView(OperationView):
    operations = {"POST": "FR-045"}

    def post(self, request, order_id):
        return Response(presenters.to_json(orders.cancel_order_admin(self.get_actor(), order_id)))


# trace: IF-001
class UndefinedView(APIView):
    """定義されていない /api 配下のパス：全メソッドで 404 NOT_FOUND（共通エラー形式）。"""

    authentication_classes: list = []
    permission_classes: list = []

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        raise errors.NotFound()
