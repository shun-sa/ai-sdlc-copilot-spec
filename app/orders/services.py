# trace: CMP-008, IF-015, IF-017, IF-018, IF-019, IF-021, IF-022, IF-023, IF-024, IF-025, IF-029
# trace: DES-008, SEQ-007, EC-034, EC-035, SEQ-009, SEQ-012, EC-033
"""注文サービス（IF-029）：注文確定・注文履歴・注文詳細・キャンセル（購入者・管理者）・管理者の注文検索・
注文詳細・出荷登録・配達完了登録。

更新系はトランザクションの最初の文で要求者の利用者行を FOR KEY SHARE で取得し（lock_actor）、
ロック順は「要求者の利用者行 → カート → 注文 → 在庫単位（ID昇順）」とする。
照会系は read_snapshot の中で最初の問合せとして ensure_actor により要求者を確認する。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from django.db import connection, transaction
from django.db.models import Sum

from accounts.services import ensure_actor, lock_actor
from cart.models import Cart, CartItem
from cart.services import QUANTITY_LIMIT, coupon_terms
from catalog.models import Coupon, Sku
from core import clock, testhooks
from core import logging as applog
from core.access import ROLE_ADMIN, ROLE_BUYER, Actor
from core.db import read_snapshot
from core.errors import BusinessError, ErrorCollector, NotFound
from core.pagination import Page, bounds, parse_page, total_pages
from core.text import has_nul, norm_text, parse_identifier
from pricing.calculator import Amounts, Line, calculate, period_status, subtotal_of

from . import state_machine
from .models import Order, OrderItem, OrderStatusHistory, PaymentRecord, ShippingAddress
from .prefectures import PREFECTURE_NAMES

ORDER_PAGE_SIZE = 20
FAIL_POINT_AFTER_STOCK = "order_place_after_stock"

POSTAL_PATTERN = re.compile(r"^(?:[0-9]{7}|[0-9]{3}-[0-9]{4})$")
PHONE_PATTERN = re.compile(r"^[0-9\-]+$")
ORDER_NUMBER_PATTERN = re.compile(r"^PO-[0-9]{8}$")
DATE_PATTERN = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
TRACKING_PATTERN = re.compile(r"^[A-Za-z0-9\-]+$")

REASON_TYPE = "文字列で入力してください。"
REASON_RECIPIENT_REQUIRED = "受取人氏名を入力してください。"
REASON_RECIPIENT_LENGTH = "受取人氏名は50文字以内で入力してください。"
REASON_POSTAL_REQUIRED = "郵便番号を入力してください。"
REASON_POSTAL_FORMAT = "郵便番号は「1234567」または「123-4567」の形式で入力してください。"
REASON_PREFECTURE = "都道府県を選択してください。"
REASON_ADDRESS1_REQUIRED = "住所1（市区町村・番地）を入力してください。"
REASON_ADDRESS1_LENGTH = "住所1（市区町村・番地）は100文字以内で入力してください。"
REASON_ADDRESS2_LENGTH = "住所2（建物名・部屋番号）は100文字以内で入力してください。"
REASON_RECIPIENT_INVALID_CHAR = "受取人氏名に使用できない文字が含まれています。"
REASON_ADDRESS1_INVALID_CHAR = "住所1（市区町村・番地）に使用できない文字が含まれています。"
REASON_ADDRESS2_INVALID_CHAR = "住所2（建物名・部屋番号）に使用できない文字が含まれています。"
REASON_PHONE_REQUIRED = "電話番号を入力してください。"
REASON_PHONE_FORMAT = "電話番号は数字とハイフンで、ハイフンを除いた10桁または11桁で入力してください。"
REASON_ORDER_NUMBER = "注文番号は「PO-」と数字8桁で入力してください。"
REASON_STATUS = "注文状態は注文受付・支払済・出荷済・配達完了・キャンセル済から指定してください。"
REASON_DATE = "日付を正しく入力してください。"
REASON_DATE_RANGE = "注文日（開始）には注文日（終了）以前の日付を指定してください。"
REASON_EMAIL_LENGTH = "購入者のメールアドレスは254文字以内で入力してください。"
REASON_TRACKING = "配送伝票番号は英数字とハイフンの30文字以内で入力してください。"


# trace: IF-015
@dataclass(frozen=True)
class OrderItemView:
    sku_id: int
    sku: str
    product_name: str
    spec_name: str
    unit_price: int
    quantity: int
    line_amount: int


# trace: IF-015
@dataclass(frozen=True)
class OrderCouponView:
    coupon_code: str
    discount_type: str
    discount_value: int


# trace: IF-015
@dataclass(frozen=True)
class ShippingAddressView:
    recipient_name: str
    postal_code: str
    prefecture_code: str
    prefecture_name: str
    address1: str
    address2: str | None
    phone_number: str


# trace: IF-015
@dataclass(frozen=True)
class StatusHistoryView:
    from_status: str | None
    to_status: str
    changed_at: datetime
    actor_role: str


# trace: IF-022
@dataclass(frozen=True)
class AdminStatusHistoryView:
    from_status: str | None
    to_status: str
    changed_at: datetime
    actor_role: str
    actor_user_id: int


# trace: IF-015
@dataclass(frozen=True)
class OrderDetailView:
    """購入者向け注文詳細表現（決済記録と実行者の利用者IDを含めない）。"""

    order_id: int
    order_number: str
    status: str
    ordered_at: datetime
    paid_at: datetime | None
    shipped_at: datetime | None
    delivered_at: datetime | None
    cancelled_at: datetime | None
    tracking_number: str | None
    items: list[OrderItemView]
    coupon: OrderCouponView | None
    amounts: Amounts
    shipping_address: ShippingAddressView
    status_history: list[StatusHistoryView]
    can_pay: bool
    can_cancel: bool


# trace: IF-022
@dataclass(frozen=True)
class BuyerView:
    user_id: int
    email: str
    name: str


# trace: IF-022
@dataclass(frozen=True)
class PaymentView:
    result: str
    amount: int
    transaction_ref: str | None
    processed_at: datetime


# trace: IF-022
@dataclass(frozen=True)
class AdminOrderDetailView:
    """管理者向け注文詳細表現（IF-022。IF-023〜IF-025 も同じ形）。"""

    order_id: int
    order_number: str
    status: str
    ordered_at: datetime
    paid_at: datetime | None
    shipped_at: datetime | None
    delivered_at: datetime | None
    cancelled_at: datetime | None
    tracking_number: str | None
    items: list[OrderItemView]
    coupon: OrderCouponView | None
    amounts: Amounts
    shipping_address: ShippingAddressView
    status_history: list[AdminStatusHistoryView]
    can_pay: bool
    can_cancel: bool
    buyer: BuyerView
    payments: list[PaymentView]
    can_ship: bool
    can_deliver: bool


# trace: IF-017
@dataclass(frozen=True)
class OrderSummaryView:
    order_id: int
    order_number: str
    ordered_at: datetime
    status: str
    total: int
    total_quantity: int


# trace: IF-021
@dataclass(frozen=True)
class AdminOrderSummaryView:
    order_id: int
    order_number: str
    ordered_at: datetime
    buyer_email: str
    buyer_name: str
    status: str
    total: int
    total_quantity: int


# trace: IF-015
def _common_parts(order: Order) -> dict:
    items = [
        OrderItemView(row.sku_id, row.sku_code, row.product_name, row.spec_name, row.unit_price, row.quantity,
                      row.line_amount)
        for row in OrderItem.objects.filter(order_id=order.id).order_by("line_no")
    ]
    address = ShippingAddress.objects.get(order_id=order.id)
    coupon = None
    if order.coupon_code is not None:
        coupon = OrderCouponView(order.coupon_code, order.discount_type, order.discount_value)
    return {
        "order_id": order.id,
        "order_number": order.order_number,
        "status": order.status,
        "ordered_at": order.ordered_at,
        "paid_at": order.paid_at,
        "shipped_at": order.shipped_at,
        "delivered_at": order.delivered_at,
        "cancelled_at": order.cancelled_at,
        "tracking_number": order.tracking_number,
        "items": items,
        "coupon": coupon,
        "amounts": Amounts(order.subtotal, order.discount_amount, order.discounted_subtotal, order.shipping_fee,
                           order.tax_amount, order.total),
        "shipping_address": ShippingAddressView(
            address.recipient_name,
            address.postal_code,
            address.prefecture_code,
            PREFECTURE_NAMES.get(address.prefecture_code, ""),
            address.address1,
            address.address2,
            address.phone_number,
        ),
        "can_pay": state_machine.can_pay(order.status),
        "can_cancel": state_machine.can_cancel(order.status),
    }


# trace: IF-015
def build_buyer_detail(order: Order) -> OrderDetailView:
    """購入者向け注文詳細表現を組み立てる（更新系の応答では同じトランザクション内で呼ぶ）。"""

    with read_snapshot():
        history = [
            StatusHistoryView(row.from_status, row.to_status, row.changed_at, row.actor_role)
            for row in OrderStatusHistory.objects.filter(order_id=order.id).order_by("changed_at", "id")
        ]
        return OrderDetailView(status_history=history, **_common_parts(order))


# trace: IF-022
def build_admin_detail(order: Order) -> AdminOrderDetailView:
    """管理者向け注文詳細表現（IF-022 の唯一の実装。IF-023〜IF-025 の応答でも用いる）。"""

    with read_snapshot():
        history = [
            AdminStatusHistoryView(row.from_status, row.to_status, row.changed_at, row.actor_role, row.actor_id)
            for row in OrderStatusHistory.objects.filter(order_id=order.id).order_by("changed_at", "id")
        ]
        payments = [
            PaymentView(row.result, row.amount, row.transaction_ref, row.processed_at)
            for row in PaymentRecord.objects.filter(order_id=order.id).order_by("processed_at", "id")
        ]
        buyer = order.buyer
        return AdminOrderDetailView(
            status_history=history,
            buyer=BuyerView(buyer.id, buyer.email, buyer.name),
            payments=payments,
            can_ship=state_machine.can_ship(order.status),
            can_deliver=state_machine.can_deliver(order.status),
            **_common_parts(order),
        )


# trace: IF-015
def _text_field(errors: ErrorCollector, data: dict, name: str) -> str | None:
    value = norm_text(data.get(name))
    if value is None:
        errors.add(name, REASON_TYPE)
    return value


# trace: IF-015, SEQ-007, DES-008, EC-034, EC-035
def _validate_shipping(data: dict) -> dict:
    """配送先の全項目検証（FR-030 6.15.3・手順3）。不備の全項目を ValidationError で送出する。

    NUL（U+0000）：受取人氏名・住所1・住所2は型・未入力・文字数の判定の後に項目別の理由で入力エラー（EC-035）、
    郵便番号・都道府県コード・電話番号は既存の形式判定で不備（EC-034）。
    """

    errors = ErrorCollector()
    recipient = _text_field(errors, data, "recipient_name")
    if recipient is not None:
        if recipient == "":
            errors.add("recipient_name", REASON_RECIPIENT_REQUIRED)
        elif len(recipient) > 50:
            errors.add("recipient_name", REASON_RECIPIENT_LENGTH)
        elif has_nul(recipient):
            errors.add("recipient_name", REASON_RECIPIENT_INVALID_CHAR)
    postal = _text_field(errors, data, "postal_code")
    if postal is not None:
        if postal == "":
            errors.add("postal_code", REASON_POSTAL_REQUIRED)
        elif not POSTAL_PATTERN.fullmatch(postal):
            errors.add("postal_code", REASON_POSTAL_FORMAT)
    prefecture = _text_field(errors, data, "prefecture_code")
    if prefecture is not None and prefecture not in PREFECTURE_NAMES:
        errors.add("prefecture_code", REASON_PREFECTURE)
    address1 = _text_field(errors, data, "address1")
    if address1 is not None:
        if address1 == "":
            errors.add("address1", REASON_ADDRESS1_REQUIRED)
        elif len(address1) > 100:
            errors.add("address1", REASON_ADDRESS1_LENGTH)
        elif has_nul(address1):
            errors.add("address1", REASON_ADDRESS1_INVALID_CHAR)
    address2 = _text_field(errors, data, "address2")
    if address2 is not None:
        if len(address2) > 100:
            errors.add("address2", REASON_ADDRESS2_LENGTH)
        elif has_nul(address2):
            errors.add("address2", REASON_ADDRESS2_INVALID_CHAR)
    phone = _text_field(errors, data, "phone_number")
    if phone is not None:
        digits = phone.replace("-", "")
        if phone == "":
            errors.add("phone_number", REASON_PHONE_REQUIRED)
        elif not PHONE_PATTERN.fullmatch(phone) or not 10 <= len(digits) <= 11:
            errors.add("phone_number", REASON_PHONE_FORMAT)
    errors.raise_if_any()
    return {
        "recipient_name": recipient,
        "postal_code": postal.replace("-", ""),
        "prefecture_code": prefecture,
        "address1": address1,
        "address2": address2 or None,
        "phone_number": phone.replace("-", ""),
    }


# trace: IF-015
def _next_order_number() -> str:
    with connection.cursor() as cursor:
        cursor.execute("SELECT nextval('orders_order_number_seq')")
        (value,) = cursor.fetchone()
    return f"PO-{int(value):08d}"


# trace: IF-015
def place_order(actor: Actor, data: dict) -> OrderDetailView:
    """注文確定（FR-030）。判定順：カート空→非公開→数量→クーポン期間→最低購入金額→在庫（不足の全件）。"""

    shipping = _validate_shipping(data)
    with transaction.atomic():
        buyer = lock_actor(actor)
        now = clock.now()
        cart = Cart.objects.select_for_update().filter(buyer_id=buyer.id, status=Cart.STATUS_ACTIVE).first()
        items = list(CartItem.objects.filter(cart_id=cart.id).order_by("added_at", "id")) if cart else []
        if not items:
            raise BusinessError("CART_EMPTY")
        skus = {
            sku.id: sku
            for sku in Sku.objects.select_for_update(of=("self",))
            .select_related("product")
            .filter(id__in=[item.sku_id for item in items])
            .order_by("id")
        }
        unavailable = [item.sku_id for item in items if not skus[item.sku_id].product.is_published]
        if unavailable:
            raise BusinessError("PRODUCT_NOT_AVAILABLE", {"sku_ids": unavailable})
        for item in items:
            if item.quantity > QUANTITY_LIMIT:
                raise BusinessError(
                    "QUANTITY_LIMIT_EXCEEDED",
                    {"sku_id": item.sku_id, "limit": QUANTITY_LIMIT, "current_quantity": item.quantity,
                     "requested_quantity": item.quantity},
                )
        lines = [Line(skus[item.sku_id].price, item.quantity) for item in items]
        coupon = Coupon.objects.filter(pk=cart.coupon_id).first() if cart.coupon_id else None
        terms = coupon_terms(coupon) if coupon else None
        if terms is not None:
            reason = period_status(terms, now)
            if reason is not None:
                code = "COUPON_NOT_STARTED" if reason == "not_started" else "COUPON_EXPIRED"
                raise BusinessError(code, {"valid_from": coupon.valid_from, "valid_to": coupon.valid_to})
            subtotal = subtotal_of(lines)
            if subtotal < terms.minimum_amount:
                raise BusinessError(
                    "COUPON_MINIMUM_NOT_MET", {"minimum_amount": terms.minimum_amount, "subtotal": subtotal}
                )
        shortages = [
            {
                "sku_id": item.sku_id,
                "sku": skus[item.sku_id].sku,
                "requested_quantity": item.quantity,
                "stock_quantity": skus[item.sku_id].stock_quantity,
            }
            for item in items
            if item.quantity > skus[item.sku_id].stock_quantity
        ]
        if shortages:
            raise BusinessError("OUT_OF_STOCK", {"items": shortages})

        quantities = {item.sku_id: item.quantity for item in items}
        for sku_id in sorted(skus):
            sku = skus[sku_id]
            sku.stock_quantity -= quantities[sku_id]
            sku.updated_at = now
            sku.save(update_fields=["stock_quantity", "updated_at"])
        testhooks.fail_point(FAIL_POINT_AFTER_STOCK)

        amounts = calculate(lines, terms, now).amounts
        order = Order.objects.create(
            order_number=_next_order_number(),
            buyer_id=buyer.id,
            status=state_machine.CREATED,
            coupon_id=coupon.id if coupon else None,
            coupon_code=coupon.code if coupon else None,
            discount_type=coupon.discount_type if coupon else None,
            discount_value=coupon.discount_value if coupon else None,
            subtotal=amounts.subtotal,
            discount_amount=amounts.discount_amount,
            discounted_subtotal=amounts.discounted_subtotal,
            shipping_fee=amounts.shipping_fee,
            tax_amount=amounts.tax_amount,
            total=amounts.total,
            ordered_at=now,
        )
        OrderItem.objects.bulk_create(
            [
                OrderItem(
                    order_id=order.id,
                    sku_id=item.sku_id,
                    line_no=index,
                    sku_code=skus[item.sku_id].sku,
                    product_name=skus[item.sku_id].product.name,
                    spec_name=skus[item.sku_id].spec_name,
                    unit_price=skus[item.sku_id].price,
                    quantity=item.quantity,
                    line_amount=skus[item.sku_id].price * item.quantity,
                )
                for index, item in enumerate(items, start=1)
            ]
        )
        ShippingAddress.objects.create(order_id=order.id, **shipping)
        OrderStatusHistory.objects.create(
            order_id=order.id, from_status=None, to_status=state_machine.CREATED, changed_at=now,
            actor_id=buyer.id, actor_role=ROLE_BUYER,
        )
        cart.status = Cart.STATUS_ORDERED
        cart.ordered_at = now
        cart.updated_at = now
        cart.save(update_fields=["status", "ordered_at", "updated_at"])
        detail = build_buyer_detail(order)
    applog.application("place_order", "success")
    return detail


# trace: IF-017, SEQ-009, DES-008, EC-034
def list_my_orders(actor: Actor, query: dict) -> Page[OrderSummaryView]:
    """注文履歴一覧照会（FR-032）。本人の全状態の注文を注文日時降順・注文番号降順で20件ずつ返す。

    NUL（U+0000）を含む page は既存のページ番号の判定で不備（EC-034）。
    """

    with read_snapshot():
        ensure_actor(actor)
        errors = ErrorCollector()
        page, reason = parse_page(query.get("page"))
        if reason:
            errors.add("page", reason)
        errors.raise_if_any()
        orders = (
            Order.objects.filter(buyer_id=actor.user_id)
            .annotate(total_quantity=Sum("items__quantity"))
            .order_by("-ordered_at", "-order_number")
        )
        total = orders.count()
        start, end = bounds(page, ORDER_PAGE_SIZE, total)
        rows = list(orders[start:end])
    results = [
        OrderSummaryView(row.id, row.order_number, row.ordered_at, row.status, row.total, row.total_quantity or 0)
        for row in rows
    ]
    return Page(results, page, ORDER_PAGE_SIZE, total, total_pages(total, ORDER_PAGE_SIZE))


# trace: IF-018
def get_my_order(actor: Actor, order_id) -> OrderDetailView:
    """注文詳細照会（購入者、FR-033）。他の購入者の注文・解釈不能な値は存在しない場合と同じ対象なし。"""

    with read_snapshot():
        ensure_actor(actor)
        identifier = parse_identifier(order_id)
        order = Order.objects.filter(pk=identifier, buyer_id=actor.user_id).first() if identifier else None
        if order is None:
            raise NotFound("order")
        return build_buyer_detail(order)


# trace: IF-019
def _cancel(actor: Actor, order_id, *, own_only: bool) -> Order:
    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        identifier = parse_identifier(order_id)
        orders = Order.objects.select_for_update().filter(pk=identifier) if identifier else Order.objects.none()
        if own_only:
            orders = orders.filter(buyer_id=actor.user_id)
        order = orders.first()
        if order is None:
            raise NotFound("order")
        if not state_machine.can_cancel(order.status):
            raise BusinessError("INVALID_ORDER_STATUS", {"current_status": order.status})
        items = list(OrderItem.objects.filter(order_id=order.id))
        quantities = {item.sku_id: item.quantity for item in items}
        for sku in Sku.objects.select_for_update().filter(id__in=list(quantities)).order_by("id"):
            sku.stock_quantity += quantities[sku.id]
            sku.updated_at = now
            sku.save(update_fields=["stock_quantity", "updated_at"])
        previous = order.status
        order.status = state_machine.CANCELLED
        order.cancelled_at = now
        order.save(update_fields=["status", "cancelled_at"])
        OrderStatusHistory.objects.create(
            order_id=order.id, from_status=previous, to_status=state_machine.CANCELLED, changed_at=now,
            actor_id=actor.user_id, actor_role=ROLE_BUYER if own_only else ROLE_ADMIN,
        )
        return order


# trace: IF-019
def cancel_my_order(actor: Actor, order_id) -> OrderDetailView:
    """注文キャンセル（購入者、FR-034）。在庫を1回だけ戻し、決済記録は変更しない。"""

    with transaction.atomic():
        order = _cancel(actor, order_id, own_only=True)
        detail = build_buyer_detail(order)
    applog.application("cancel_order", "success")
    return detail


# trace: IF-025
def cancel_order_admin(actor: Actor, order_id) -> AdminOrderDetailView:
    """注文キャンセル（管理者、FR-045）。商品の公開状態にかかわらず在庫を戻す。"""

    with transaction.atomic():
        order = _cancel(actor, order_id, own_only=False)
        detail = build_admin_detail(order)
    applog.application("cancel_order_admin", "success")
    return detail


# trace: IF-021
def _parse_date(value, field_name: str, errors: ErrorCollector) -> date | None:
    text = norm_text(value)
    if text is None:
        errors.add(field_name, REASON_DATE)
        return None
    if text == "":
        return None
    if not DATE_PATTERN.fullmatch(text):
        errors.add(field_name, REASON_DATE)
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        errors.add(field_name, REASON_DATE)
        return None


# trace: IF-021
def _statuses(value, errors: ErrorCollector) -> list[str]:
    values = value if isinstance(value, list | tuple) else ([] if value is None else [value])
    result: list[str] = []
    for item in values:
        text = norm_text(item)
        if text is None:
            errors.add("status", REASON_STATUS)
            continue
        if text == "":
            continue
        if text not in state_machine.STATUSES:
            errors.add("status", REASON_STATUS)
            continue
        if text not in result:
            result.append(text)
    return result


# trace: IF-021, SEQ-012, DES-008, EC-033, EC-034
def search_orders_admin(actor: Actor, query: dict) -> Page[AdminOrderSummaryView]:
    """注文一覧検索（管理者、FR-041）。条件は「かつ」、状態の複数指定は「または」。

    NUL（U+0000）：注文番号・注文状態・注文日・ページは既存の形式判定で不備（EC-034）。購入者のメールアドレスは
    要求者の確認と入力判定の後に注文を照会せず0件のページを返す（EC-033）。
    """

    with read_snapshot():
        ensure_actor(actor)
        errors = ErrorCollector()
        order_number = norm_text(query.get("order_number"))
        if order_number is None or order_number and not ORDER_NUMBER_PATTERN.fullmatch(order_number):
            errors.add("order_number", REASON_ORDER_NUMBER)
        statuses = _statuses(query.get("status"), errors)
        date_from = _parse_date(query.get("ordered_from"), "ordered_from", errors)
        date_to = _parse_date(query.get("ordered_to"), "ordered_to", errors)
        if date_from and date_to and date_from > date_to:
            errors.add("ordered_from", REASON_DATE_RANGE)
        email = norm_text(query.get("buyer_email"))
        if email is None:
            errors.add("buyer_email", REASON_TYPE)
        elif len(email) > 254:
            errors.add("buyer_email", REASON_EMAIL_LENGTH)
        page, page_reason = parse_page(query.get("page"))
        if page_reason:
            errors.add("page", page_reason)
        errors.raise_if_any()
        if has_nul(email):
            # NUL を含む検索条件は照合結果が必ず該当なしのため、照会せず0件とする（EC-033）。
            return Page([], page, ORDER_PAGE_SIZE, 0, 0)

        orders = Order.objects.select_related("buyer").annotate(total_quantity=Sum("items__quantity"))
        if order_number:
            orders = orders.filter(order_number=order_number)
        if statuses:
            orders = orders.filter(status__in=statuses)
        if date_from:
            orders = orders.filter(ordered_at__gte=datetime.combine(date_from, time.min, tzinfo=clock.JST))
        if date_to and date_to < date.max:
            upper = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=clock.JST)
            orders = orders.filter(ordered_at__lt=upper)
        if email:
            orders = orders.filter(buyer__email__icontains=email)
        orders = orders.order_by("-ordered_at", "-order_number")
        total = orders.count()
        start, end = bounds(page, ORDER_PAGE_SIZE, total)
        rows = list(orders[start:end])
    results = [
        AdminOrderSummaryView(
            row.id, row.order_number, row.ordered_at, row.buyer.email, row.buyer.name, row.status, row.total,
            row.total_quantity or 0,
        )
        for row in rows
    ]
    return Page(results, page, ORDER_PAGE_SIZE, total, total_pages(total, ORDER_PAGE_SIZE))


# trace: IF-022
def get_order_admin(actor: Actor, order_id) -> AdminOrderDetailView:
    """注文詳細照会（管理者、FR-042）。購入者を問わず取得し、購入者情報・決済記録・操作可否を付ける。"""

    with read_snapshot():
        ensure_actor(actor)
        identifier = parse_identifier(order_id)
        order = Order.objects.select_related("buyer").filter(pk=identifier).first() if identifier else None
        if order is None:
            raise NotFound("order")
        return build_admin_detail(order)


# trace: IF-023, SEQ-012, DES-008, EC-034
def _tracking_number(data: dict) -> str | None:
    """配送伝票番号の検証。NUL（U+0000）を含む値は既存の形式判定で不備（EC-034）。"""

    value = data.get("tracking_number")
    errors = ErrorCollector()
    text = norm_text(value)
    if text is None or text and (len(text) > 30 or not TRACKING_PATTERN.fullmatch(text)):
        errors.add("tracking_number", REASON_TRACKING)
    errors.raise_if_any()
    return text or None


# trace: IF-023
def _locked_order_for_admin(order_id) -> Order:
    identifier = parse_identifier(order_id)
    order = Order.objects.select_for_update().filter(pk=identifier).first() if identifier else None
    if order is None:
        raise NotFound("order")
    return order


# trace: IF-023
def ship_order(actor: Actor, order_id, data: dict) -> AdminOrderDetailView:
    """出荷登録（FR-043）。支払済の注文を出荷済にし、出荷日時・配送伝票番号を記録する。"""

    tracking = _tracking_number(data)
    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        order = _locked_order_for_admin(order_id)
        if not state_machine.can_ship(order.status):
            raise BusinessError("INVALID_ORDER_STATUS", {"current_status": order.status})
        order.status = state_machine.SHIPPED
        order.shipped_at = now
        order.tracking_number = tracking
        order.save(update_fields=["status", "shipped_at", "tracking_number"])
        OrderStatusHistory.objects.create(
            order_id=order.id, from_status=state_machine.PAID, to_status=state_machine.SHIPPED, changed_at=now,
            actor_id=actor.user_id, actor_role=ROLE_ADMIN,
        )
        detail = build_admin_detail(order)
    applog.application("ship_order", "success")
    return detail


# trace: IF-024
def deliver_order(actor: Actor, order_id) -> AdminOrderDetailView:
    """配達完了登録（FR-044）。出荷済の注文を配達完了にし、配達完了日時を記録する。"""

    with transaction.atomic():
        lock_actor(actor)
        now = clock.now()
        order = _locked_order_for_admin(order_id)
        if not state_machine.can_deliver(order.status):
            raise BusinessError("INVALID_ORDER_STATUS", {"current_status": order.status})
        order.status = state_machine.DELIVERED
        order.delivered_at = now
        order.save(update_fields=["status", "delivered_at"])
        OrderStatusHistory.objects.create(
            order_id=order.id, from_status=state_machine.SHIPPED, to_status=state_machine.DELIVERED,
            changed_at=now, actor_id=actor.user_id, actor_role=ROLE_ADMIN,
        )
        detail = build_admin_detail(order)
    applog.application("deliver_order", "success")
    return detail
