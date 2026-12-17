# trace: FR-030, FR-032, FR-033, FR-034, FR-041, FR-042, FR-043, FR-044, FR-045, NFR-PF-07, NFR-OM-06, NFR-LG-09
# trace: NFR-SC-23, NFR-SC-24, CMP-008, IF-015, IF-017, IF-018, IF-019, IF-021, IF-022, IF-023, IF-024, IF-025
"""CMP-008 注文サービス（注文確定・履歴・詳細・キャンセル・管理者の検索・詳細・出荷・配達完了）の単体試験。"""

from __future__ import annotations

import dataclasses
from datetime import timedelta

import pytest
from _helpers import (
    actor_of,
    allow_cart_quantity_over_limit,
    at,
    make_coupon,
    make_user,
    place_order_for,
    put_in_cart,
    set_status,
    shipping,
)
from django.db import DatabaseError, transaction

from cart.models import Cart, CartItem
from catalog.models import Product, Sku
from core import testhooks
from core.access import Actor
from core.errors import AuthenticationRequired, BusinessError, NotFound, ValidationError
from orders import services
from orders.models import Order, OrderItem, OrderStatusHistory, PaymentRecord, ShippingAddress
from orders.prefectures import PREFECTURE_NAMES


# trace: FR-030, FR-041, FR-043, CMP-008
def _fields(error):
    return {item.field: item.reason for item in error.details}


# trace: FR-030, CMP-008
def _stock(sku):
    return Sku.objects.get(pk=sku.pk).stock_quantity


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_creates_order_items_address_history_and_reserves_stock(clock, buyer, catalog_data):
    """FR-030 手順10〜18：在庫引当、注文（注文受付）・明細（追加順）・配送先・履歴の登録、カートを注文済にする。"""

    coupon = make_coupon("SAVE1000", value=1000, minimum=5000)
    put_in_cart(buyer, catalog_data["board_l"], 2, added_at=at(2027, 4, 2))
    put_in_cart(buyer, catalog_data["mug_blue"], 1, added_at=at(2027, 4, 1), coupon=coupon)
    detail = services.place_order(actor_of(buyer), shipping())
    order = Order.objects.get(pk=detail.order_id)
    assert detail.status == "created" and detail.ordered_at == clock.now()
    assert order.order_number.startswith("PO-") and len(order.order_number) == 11
    assert [(i.sku, i.unit_price, i.quantity, i.line_amount) for i in detail.items] == [
        ("MUG-BL", 1500, 1, 1500), ("BRD-L", 3200, 2, 6400)]
    assert list(OrderItem.objects.filter(order=order).order_by("line_no").values_list("line_no", flat=True)) == [1, 2]
    amounts = detail.amounts
    assert (amounts.subtotal, amounts.discount_amount, amounts.discounted_subtotal, amounts.shipping_fee,
            amounts.tax_amount, amounts.total) == (7900, 1000, 6900, 0, 690, 7590)
    assert detail.coupon == services.OrderCouponView("SAVE1000", "fixed", 1000)
    assert (_stock(catalog_data["mug_blue"]), _stock(catalog_data["board_l"])) == (19, 8)
    address = ShippingAddress.objects.get(order=order)
    assert (address.postal_code, address.phone_number, address.address2) == ("1234567", "0312345678", "架空ビル101")
    assert detail.shipping_address.prefecture_name == "東京都"
    history = OrderStatusHistory.objects.get(order=order)
    assert (history.from_status, history.to_status, history.actor_id, history.actor_role, history.changed_at) == (
        None, "created", buyer.id, "buyer", clock.now())
    cart = Cart.objects.get(buyer=buyer)
    assert (cart.status, cart.ordered_at) == ("ordered", clock.now()) and cart.coupon_id == coupon.id
    assert (detail.can_pay, detail.can_cancel) == (True, True)


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_order_numbers_are_unique_and_increasing(clock, buyer, catalog_data):
    first = place_order_for(buyer, catalog_data["note_grid"], 1)
    second = place_order_for(buyer, catalog_data["note_grid"], 1)
    assert first.order_number < second.order_number


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_shipping_validation_reports_every_field(clock, buyer, catalog_data):
    """E-030-03：配送先の全項目を判定し、条件を満たさない全項目を通知する（データは変更しない）。"""

    put_in_cart(buyer, catalog_data["mug_blue"], 1)
    bad = {"recipient_name": " ", "postal_code": "1234-567", "prefecture_code": "48", "address1": "",
           "address2": "あ" * 101, "phone_number": "03-1234-567"}
    with pytest.raises(ValidationError) as caught:
        services.place_order(actor_of(buyer), bad)
    assert _fields(caught.value) == {
        "recipient_name": services.REASON_RECIPIENT_REQUIRED,
        "postal_code": services.REASON_POSTAL_FORMAT,
        "prefecture_code": services.REASON_PREFECTURE,
        "address1": services.REASON_ADDRESS1_REQUIRED,
        "address2": services.REASON_ADDRESS2_LENGTH,
        "phone_number": services.REASON_PHONE_FORMAT,
    }
    assert Order.objects.count() == 0 and _stock(catalog_data["mug_blue"]) == 20


# trace: FR-030, NFR-LG-09, CMP-008, IF-015
@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"recipient_name": "あ" * 50}, None),
        ({"recipient_name": "あ" * 51}, "recipient_name"),
        ({"postal_code": "1234567"}, None),
        ({"postal_code": "123456"}, "postal_code"),
        ({"postal_code": "１２３-４５６７"}, "postal_code"),
        ({"postal_code": ""}, "postal_code"),
        ({"prefecture_code": "01"}, None),
        ({"prefecture_code": "47"}, None),
        ({"prefecture_code": "00"}, "prefecture_code"),
        ({"prefecture_code": "1"}, "prefecture_code"),
        ({"address1": "あ" * 100}, None),
        ({"address1": "あ" * 101}, "address1"),
        ({"address2": "あ" * 100}, None),
        ({"address2": "  "}, None),
        ({"phone_number": "0312345678"}, None),
        ({"phone_number": "090-1234-5678"}, None),
        ({"phone_number": "031234567"}, "phone_number"),
        ({"phone_number": "031234567890"}, "phone_number"),
        ({"phone_number": "03(1234)5678"}, "phone_number"),
        ({"phone_number": ""}, "phone_number"),
        ({"recipient_name": 1}, "recipient_name"),
    ],
)
def test_shipping_field_boundaries(overrides, field):
    """6.15.3 境界：受取人50/51、郵便番号2形式、都道府県 01〜47（JIS X 0401）、住所1 100/101、電話10〜11桁。"""

    data = shipping(**overrides)
    if field is None:
        normalized = services._validate_shipping(data)
        if overrides.get("address2") == "  ":
            assert normalized["address2"] is None
        assert "-" not in normalized["postal_code"] and "-" not in normalized["phone_number"]
    else:
        with pytest.raises(ValidationError) as caught:
            services._validate_shipping(data)
        assert set(_fields(caught.value)) == {field}


# trace: NFR-LG-09, CMP-008
def test_prefecture_codes_follow_jis_x_0401():
    assert len(PREFECTURE_NAMES) == 47
    assert PREFECTURE_NAMES["01"] == "北海道" and PREFECTURE_NAMES["13"] == "東京都"
    assert PREFECTURE_NAMES["47"] == "沖縄県"
    assert sorted(PREFECTURE_NAMES) == [f"{n:02d}" for n in range(1, 48)]


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_empty_cart_does_not_create_cart(clock, buyer):
    """E-030-04：明細0件（利用中カートなしを含む）は業務エラー。利用中カートを作成しない。"""

    with pytest.raises(BusinessError) as caught:
        services.place_order(actor_of(buyer), shipping())
    assert caught.value.code == "CART_EMPTY"
    assert not Cart.objects.filter(buyer=buyer).exists()


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_rejects_unpublished_products_listing_all_in_added_order(clock, buyer, catalog_data):
    """E-030-05：非公開商品の明細の在庫単位IDを全件（追加順）通知し、在庫・カートを変更しない。"""

    put_in_cart(buyer, catalog_data["mug_blue"], 1, added_at=at(2027, 4, 3))
    put_in_cart(buyer, catalog_data["board_l"], 1, added_at=at(2027, 4, 1))
    put_in_cart(buyer, catalog_data["mug_white"], 1, added_at=at(2027, 4, 2))
    Product.objects.filter(pk=catalog_data["mug"].pk).update(is_published=False)
    Product.objects.filter(pk=catalog_data["board"].pk).update(is_published=False)
    with pytest.raises(BusinessError) as caught:
        services.place_order(actor_of(buyer), shipping())
    assert caught.value.code == "PRODUCT_NOT_AVAILABLE"
    assert caught.value.context == {"sku_ids": [catalog_data["board_l"].id, catalog_data["mug_white"].id,
                                                catalog_data["mug_blue"].id]}
    assert CartItem.objects.filter(cart__buyer=buyer).count() == 3 and Order.objects.count() == 0


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_coupon_period_boundaries_seconds(clock, buyer, catalog_data):
    """FR-030 手順7：有効終了日時ちょうどは確定でき、1秒後は有効期間終了（クーポンは外さない）。"""

    coupon = make_coupon("APRIL", value=100, valid_from=at(2027, 4, 1), valid_to=at(2027, 4, 30, 23, 59, 59))
    put_in_cart(buyer, catalog_data["note_grid"], 1, coupon=coupon)
    clock.set(at(2027, 5, 1, 0, 0, 0))
    with pytest.raises(BusinessError) as expired:
        services.place_order(actor_of(buyer), shipping())
    assert expired.value.code == "COUPON_EXPIRED"
    assert expired.value.context == {"valid_from": coupon.valid_from, "valid_to": coupon.valid_to}
    assert Cart.objects.get(buyer=buyer).coupon_id == coupon.id
    clock.set(at(2027, 3, 31, 23, 59, 59))
    with pytest.raises(BusinessError) as not_started:
        services.place_order(actor_of(buyer), shipping())
    assert not_started.value.code == "COUPON_NOT_STARTED"
    clock.set(at(2027, 4, 30, 23, 59, 59, 900000))
    detail = services.place_order(actor_of(buyer), shipping())
    assert detail.amounts.discount_amount == 100 and detail.ordered_at == at(2027, 4, 30, 23, 59, 59)


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_minimum_amount_rechecked(clock, buyer, catalog_data):
    """E-030-09：確定時刻の小計が最低購入金額未満は業務エラー（最低購入金額・現在の小計を通知）。"""

    coupon = make_coupon("MIN3000", value=300, minimum=3000)
    put_in_cart(buyer, catalog_data["mug_blue"], 2, coupon=coupon)
    Sku.objects.filter(pk=catalog_data["mug_blue"].pk).update(price=1499)
    with pytest.raises(BusinessError) as caught:
        services.place_order(actor_of(buyer), shipping())
    assert (caught.value.code, caught.value.context) == ("COUPON_MINIMUM_NOT_MET",
                                                         {"minimum_amount": 3000, "subtotal": 2998})


# trace: FR-030, NFR-PF-07, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_out_of_stock_lists_all_shortages_and_reserves_nothing(clock, buyer, catalog_data):
    """E-030-10 例：A 3個（在庫5）・B 2個（在庫1）・C 4個（在庫0）→ B と C を通知し、在庫は 5・1・0 のまま。"""

    a, b, c = catalog_data["mug_blue"], catalog_data["mug_white"], catalog_data["board_l"]
    Sku.objects.filter(pk=a.pk).update(stock_quantity=5)
    Sku.objects.filter(pk=b.pk).update(stock_quantity=1)
    Sku.objects.filter(pk=c.pk).update(stock_quantity=0)
    put_in_cart(buyer, a, 3, added_at=at(2027, 4, 1))
    put_in_cart(buyer, b, 2, added_at=at(2027, 4, 2))
    put_in_cart(buyer, c, 4, added_at=at(2027, 4, 3))
    with pytest.raises(BusinessError) as caught:
        services.place_order(actor_of(buyer), shipping())
    assert caught.value.code == "OUT_OF_STOCK"
    assert caught.value.context == {"items": [
        {"sku_id": b.id, "sku": "MUG-WH", "requested_quantity": 2, "stock_quantity": 1},
        {"sku_id": c.id, "sku": "BRD-L", "requested_quantity": 4, "stock_quantity": 0},
    ]}
    assert (_stock(a), _stock(b), _stock(c)) == (5, 1, 0)


# trace: FR-030, NFR-PF-07, CMP-008, IF-015
@pytest.mark.django_db
def test_sequential_orders_never_drive_stock_negative(clock, catalog_data):
    """NFR-PF-07（機能観点）：在庫5の在庫単位に1個ずつの注文を順に確定すると5件成功し、6件目以降は在庫不足。"""

    sku = catalog_data["mug_blue"]
    Sku.objects.filter(pk=sku.pk).update(stock_quantity=5)
    outcomes = []
    for index in range(7):
        user = make_user(f"seq{index}@example.com")
        put_in_cart(user, sku, 1)
        try:
            services.place_order(actor_of(user), shipping())
            outcomes.append("ok")
        except BusinessError as error:
            outcomes.append(error.code)
    assert outcomes == ["ok"] * 5 + ["OUT_OF_STOCK"] * 2
    assert _stock(sku) == 0
    assert sum(OrderItem.objects.filter(sku=sku).values_list("quantity", flat=True)) == 5


# trace: FR-030, NFR-OM-06, CMP-008, IF-015
@pytest.mark.django_db
def test_failure_after_stock_reservation_rolls_back_everything(clock, buyer, catalog_data):
    """E-030-11・NFR-OM-06(3)：在庫減算後の障害では在庫・注文・カートのいずれも処理前の状態から変化しない。"""

    put_in_cart(buyer, catalog_data["mug_blue"], 2)
    testhooks.set_fail_point(services.FAIL_POINT_AFTER_STOCK)
    with pytest.raises(testhooks.InjectedFault), transaction.atomic():
        services.place_order(actor_of(buyer), shipping())
    assert _stock(catalog_data["mug_blue"]) == 20
    assert Order.objects.count() == 0 and OrderStatusHistory.objects.count() == 0
    assert Cart.objects.get(buyer=buyer).status == "active"


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_requires_existing_actor(clock):
    with pytest.raises(AuthenticationRequired):
        services.place_order(Actor(555555, "buyer"), shipping())


# trace: FR-032, CMP-008, IF-017
@pytest.mark.django_db
def test_order_history_is_own_orders_newest_first_with_paging(clock, buyer, other_buyer, catalog_data):
    """FR-032：本人の全状態の注文を注文日時降順（同値は注文番号降順）で20件ずつ。合計点数を返す。"""

    for index in range(21):
        clock.set(at(2027, 4, 1, 9) + timedelta(minutes=index // 2))
        place_order_for(buyer, catalog_data["note_grid"], 1 + index % 3)
    place_order_for(other_buyer, catalog_data["note_grid"], 1)
    first = services.list_my_orders(actor_of(buyer), {})
    second = services.list_my_orders(actor_of(buyer), {"page": "2"})
    assert (first.total_count, first.total_pages, len(first.results), len(second.results)) == (21, 2, 20, 1)
    keys = [(row.ordered_at, row.order_number) for row in first.results + second.results]
    assert keys == sorted(keys, reverse=True)
    assert first.results[0].total_quantity == 1 + 20 % 3
    assert services.list_my_orders(actor_of(buyer), {"page": "3"}).results == []
    with pytest.raises(ValidationError):
        services.list_my_orders(actor_of(buyer), {"page": "0"})


# trace: FR-033, NFR-SC-24, CMP-008, IF-018
@pytest.mark.django_db
def test_buyer_detail_hides_other_buyers_and_payment_records(clock, buyer, other_buyer, catalog_data):
    """FR-033・CMN-04：他人の注文・解釈不能な値は対象なし。購入者向け詳細は決済記録・実行者IDを含めない。"""

    mine = place_order_for(buyer, catalog_data["note_grid"], 1)
    theirs = place_order_for(other_buyer, catalog_data["note_grid"], 1)
    detail = services.get_my_order(actor_of(buyer), str(mine.order_id))
    fields = {f.name for f in dataclasses.fields(detail)}
    assert "payments" not in fields and "buyer" not in fields
    assert {f.name for f in dataclasses.fields(detail.status_history[0])} == {
        "from_status", "to_status", "changed_at", "actor_role"}
    for target in (theirs.order_id, "abc", "0", "99999999"):
        with pytest.raises(NotFound) as caught:
            services.get_my_order(actor_of(buyer), target)
        assert caught.value.message == "指定した注文が見つかりません。"


# trace: FR-034, CMP-008, IF-019
@pytest.mark.django_db
@pytest.mark.parametrize("status", ["created", "paid"])
def test_buyer_cancel_returns_stock_once_and_records_history(clock, buyer, catalog_data, status):
    """FR-034：注文受付・支払済の注文をキャンセルし、在庫を1回だけ戻す。決済記録は変更しない。"""

    sku = catalog_data["mug_blue"]
    order = place_order_for(buyer, sku, 3)
    set_status(order.order_id, status)
    if status == "paid":
        PaymentRecord.objects.create(order_id=order.order_id, result="approved", amount=order.amounts.total,
                                     transaction_ref="MOCK-ABCDEFGHIJKLMNOP", processed_at=clock.now())
    clock.advance(minutes=5)
    detail = services.cancel_my_order(actor_of(buyer), order.order_id)
    assert detail.status == "cancelled" and detail.cancelled_at == clock.now()
    assert _stock(sku) == 20
    last = OrderStatusHistory.objects.filter(order_id=order.order_id).order_by("-id").first()
    assert (last.from_status, last.to_status, last.actor_role, last.actor_id) == (status, "cancelled", "buyer",
                                                                                  buyer.id)
    assert PaymentRecord.objects.filter(order_id=order.order_id).count() == (1 if status == "paid" else 0)
    with pytest.raises(BusinessError) as again:
        services.cancel_my_order(actor_of(buyer), order.order_id)
    assert again.value.code == "INVALID_ORDER_STATUS" and again.value.context == {"current_status": "cancelled"}
    assert _stock(sku) == 20


# trace: FR-034, CMP-008, IF-019
@pytest.mark.django_db
@pytest.mark.parametrize("status", ["shipped", "delivered"])
def test_buyer_cannot_cancel_shipped_or_delivered(clock, buyer, catalog_data, status):
    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    set_status(order.order_id, status)
    with pytest.raises(BusinessError) as caught:
        services.cancel_my_order(actor_of(buyer), order.order_id)
    assert caught.value.context == {"current_status": status}
    assert _stock(catalog_data["mug_blue"]) == 19


# trace: FR-034, CMP-008, IF-019
@pytest.mark.django_db
def test_buyer_cannot_cancel_other_buyers_order(clock, buyer, other_buyer, catalog_data):
    order = place_order_for(other_buyer, catalog_data["mug_blue"], 1)
    with pytest.raises(NotFound):
        services.cancel_my_order(actor_of(buyer), order.order_id)
    with pytest.raises(NotFound):
        services.cancel_my_order(actor_of(buyer), "x")
    assert Order.objects.get(pk=order.order_id).status == "created"


# trace: FR-045, CMP-008, IF-025
@pytest.mark.django_db
def test_admin_cancel_returns_stock_even_if_product_unpublished(clock, buyer, admin, catalog_data):
    """FR-045：商品の公開状態にかかわらず在庫を戻し、実行者は管理者として履歴に記録する。"""

    order = place_order_for(buyer, catalog_data["mug_blue"], 4)
    Product.objects.filter(pk=catalog_data["mug"].pk).update(is_published=False)
    detail = services.cancel_order_admin(actor_of(admin), str(order.order_id))
    assert detail.status == "cancelled" and detail.buyer.user_id == buyer.id
    assert _stock(catalog_data["mug_blue"]) == 20
    last = detail.status_history[-1]
    assert (last.from_status, last.to_status, last.actor_role, last.actor_user_id) == (
        "created", "cancelled", "admin", admin.id)
    with pytest.raises(NotFound):
        services.cancel_order_admin(actor_of(admin), "99999999")


# trace: FR-043, FR-044, NFR-SC-23, CMP-008, IF-023, IF-024
@pytest.mark.django_db
def test_ship_then_deliver(clock, buyer, admin, catalog_data):
    """FR-043：支払済だけを出荷済にし、出荷日時・配送伝票番号（
    大小文字は変換しない）を記録。FR-044：出荷済だけ配達完了。"""

    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    set_status(order.order_id, "paid")
    clock.advance(hours=1)
    shipped = services.ship_order(actor_of(admin), order.order_id, {"tracking_number": "  Ab-12 "})
    assert (shipped.status, shipped.tracking_number, shipped.shipped_at) == ("shipped", "Ab-12", clock.now())
    assert (shipped.can_ship, shipped.can_deliver, shipped.can_cancel) == (False, True, False)
    clock.advance(days=1)
    delivered = services.deliver_order(actor_of(admin), order.order_id)
    assert (delivered.status, delivered.delivered_at) == ("delivered", clock.now())
    history = list(OrderStatusHistory.objects.filter(order_id=order.order_id).order_by("id").values_list(
        "from_status", "to_status", "actor_role"))
    assert history[-2:] == [("paid", "shipped", "admin"), ("shipped", "delivered", "admin")]
    assert _stock(catalog_data["mug_blue"]) == 19
    with pytest.raises(DatabaseError), transaction.atomic():
        OrderStatusHistory.objects.filter(order_id=order.order_id).update(actor_role="buyer")


# trace: FR-043, CMP-008, IF-023
@pytest.mark.django_db
def test_ship_without_tracking_number_and_state_errors(clock, buyer, admin, catalog_data):
    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    with pytest.raises(BusinessError) as created:
        services.ship_order(actor_of(admin), order.order_id, {})
    assert created.value.code == "INVALID_ORDER_STATUS" and created.value.context == {"current_status": "created"}
    set_status(order.order_id, "paid")
    shipped = services.ship_order(actor_of(admin), order.order_id, {"tracking_number": "   "})
    assert shipped.tracking_number is None
    with pytest.raises(BusinessError):
        services.ship_order(actor_of(admin), order.order_id, {})
    with pytest.raises(NotFound):
        services.ship_order(actor_of(admin), "abc", {})


# trace: FR-043, CMP-008, IF-023
@pytest.mark.parametrize(
    ("value", "ok"),
    [("A" * 30, True), ("A" * 31, False), ("AB 12", False), ("番号", False), ("ab-CD-09", True), (5, False),
     (None, True), ("", True)],
)
def test_tracking_number_rules(value, ok):
    """E-043-03：配送伝票番号は30文字以下・半角英字・数字・ハイフンのみ（0文字は指定なし）。"""

    if ok:
        services._tracking_number({"tracking_number": value})
    else:
        with pytest.raises(ValidationError) as caught:
            services._tracking_number({"tracking_number": value})
        assert _fields(caught.value) == {"tracking_number": services.REASON_TRACKING}


# trace: FR-044, CMP-008, IF-024
@pytest.mark.django_db
@pytest.mark.parametrize("status", ["created", "paid", "delivered", "cancelled"])
def test_deliver_requires_shipped(clock, buyer, admin, catalog_data, status):
    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    set_status(order.order_id, status)
    with pytest.raises(BusinessError) as caught:
        services.deliver_order(actor_of(admin), order.order_id)
    assert caught.value.context == {"current_status": status}


# trace: FR-042, NFR-SC-24, CMP-008, IF-022
@pytest.mark.django_db
def test_admin_detail_includes_buyer_payments_and_operations(clock, buyer, admin, catalog_data):
    """FR-042：購入者を問わず取得し、購入者情報・決済記録（処理日時順）・操作可否を返す。"""

    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    PaymentRecord.objects.create(order_id=order.order_id, result="declined", amount=1, processed_at=at(2027, 4, 15, 11))
    PaymentRecord.objects.create(order_id=order.order_id, result="error", amount=1,
                                 processed_at=at(2027, 4, 15, 10, 30))
    detail = services.get_order_admin(actor_of(admin), order.order_id)
    assert detail.buyer == services.BuyerView(buyer.id, "buyer1@example.com", "購入 一郎")
    assert [p.result for p in detail.payments] == ["error", "declined"]
    assert (detail.can_pay, detail.can_cancel, detail.can_ship, detail.can_deliver) == (True, True, False, False)
    assert detail.status_history[0].actor_user_id == buyer.id
    for target in ("abc", "99999999"):
        with pytest.raises(NotFound):
            services.get_order_admin(actor_of(admin), target)
    with pytest.raises(AuthenticationRequired):
        services.get_order_admin(Actor(999999, "admin"), order.order_id)


# trace: FR-041, CMP-008, IF-021
@pytest.mark.django_db
def test_admin_order_search_conditions(clock, buyer, other_buyer, admin, catalog_data):
    """FR-041：注文番号完全一致・状態（複数は「または」）・注文日の両端（JST）・メール部分一致を「かつ」で絞り込む。"""

    clock.set(at(2027, 4, 9, 23, 59, 59))
    early = place_order_for(buyer, catalog_data["note_grid"], 1)
    clock.set(at(2027, 4, 10, 0, 0, 0))
    start = place_order_for(other_buyer, catalog_data["note_grid"], 2)
    clock.set(at(2027, 4, 10, 23, 59, 59))
    end = place_order_for(buyer, catalog_data["note_grid"], 1)
    clock.set(at(2027, 4, 11, 0, 0, 0))
    late = place_order_for(other_buyer, catalog_data["note_grid"], 1)
    set_status(start.order_id, "paid")
    actor = actor_of(admin)

    def numbers(query):
        return [row.order_number for row in services.search_orders_admin(actor, query).results]

    assert numbers({}) == [late.order_number, end.order_number, start.order_number, early.order_number]
    assert numbers({"ordered_from": "2027-04-10", "ordered_to": "2027-04-10"}) == [end.order_number,
                                                                                    start.order_number]
    assert numbers({"order_number": f" {early.order_number} "}) == [early.order_number]
    assert numbers({"status": ["paid", "", "paid"]}) == [start.order_number]
    assert numbers({"status": ["paid", "created"], "buyer_email": "BUYER2"}) == [late.order_number,
                                                                                  start.order_number]
    assert numbers({"status": "paid"}) == [start.order_number]
    page = services.search_orders_admin(actor, {"buyer_email": "buyer1"})
    assert page.total_count == 2 and page.results[0].buyer_email == "buyer1@example.com"
    assert page.results[0].total_quantity == 1 and page.page_size == 20
    assert services.search_orders_admin(actor, {"page": "2"}).results == []


# trace: FR-041, CMP-008, IF-021
@pytest.mark.django_db
def test_admin_order_search_input_errors(clock, admin):
    """E-041-03：注文番号形式・状態の値・実在しない日付・開始＞終了・メール255文字以上・ページ不正を全項目通知する。"""

    actor = actor_of(admin)
    with pytest.raises(ValidationError) as caught:
        services.search_orders_admin(actor, {"order_number": "PO-1234567", "status": ["paid", "unknown"],
                                             "ordered_from": "2027-02-30", "ordered_to": "2027/04/01",
                                             "buyer_email": "a" * 255, "page": "-1"})
    assert set(_fields(caught.value)) == {"order_number", "status", "ordered_from", "ordered_to", "buyer_email",
                                          "page"}
    with pytest.raises(ValidationError) as order:
        services.search_orders_admin(actor, {"ordered_from": "2027-04-10", "ordered_to": "2027-04-09"})
    assert _fields(order.value) == {"ordered_from": services.REASON_DATE_RANGE}
    with pytest.raises(ValidationError) as typed:
        services.search_orders_admin(actor, {"order_number": 1, "status": [3], "ordered_from": 4, "buyer_email": 5})
    assert set(_fields(typed.value)) == {"order_number", "status", "ordered_from", "buyer_email"}
    assert services.search_orders_admin(actor, {"buyer_email": "a" * 254, "ordered_to": "9999-12-31"}).results == []


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_rejects_quantity_over_ten_notifying_first_line_in_added_order(clock, buyer, catalog_data):
    """FR-030 手順6・E-030-06（QR-UT-001）：数量が10を超える明細があれば、明細をカートへ追加した順で最初に該当した明細の
    在庫単位ID・上限数量10・カート内の現在の数量・要求後の数量（現在の数量と同じ値）を通知し、在庫数量・カートを変更せず
    注文を作成しない。数量10の明細は該当しない。数量11以上の明細は DB の検査制約が作成を拒むため、試験トランザクション
    内でだけ制約を外して準備する。"""

    allow_cart_quantity_over_limit()
    ten, eleven, twelve = catalog_data["note_grid"], catalog_data["mug_blue"], catalog_data["board_l"]
    put_in_cart(buyer, twelve, 12, added_at=at(2027, 4, 3))
    put_in_cart(buyer, ten, 10, added_at=at(2027, 4, 1))
    put_in_cart(buyer, eleven, 11, added_at=at(2027, 4, 2))
    with pytest.raises(BusinessError) as caught:
        services.place_order(actor_of(buyer), shipping())
    assert caught.value.code == "QUANTITY_LIMIT_EXCEEDED"
    assert caught.value.context == {"sku_id": eleven.id, "limit": 10, "current_quantity": 11,
                                    "requested_quantity": 11}
    cart = Cart.objects.get(buyer=buyer)
    assert (cart.status, cart.ordered_at) == ("active", None)
    assert sorted(CartItem.objects.filter(cart=cart).values_list("sku_id", "quantity")) == sorted(
        [(ten.id, 10), (eleven.id, 11), (twelve.id, 12)])
    assert (_stock(ten), _stock(eleven), _stock(twelve)) == (100, 20, 10)
    assert Order.objects.count() == 0 and OrderStatusHistory.objects.count() == 0


# trace: FR-030, CMP-008, IF-015
@pytest.mark.django_db
def test_place_order_quantity_limit_is_judged_after_unpublished_and_before_coupon_and_stock(
        clock, buyer, catalog_data):
    """FR-030 判定順（手順5→6→7→9、QR-UT-001）：非公開商品の明細（E-030-05）は数量上限超過（E-030-06）より先に、
    数量上限超過はクーポンの有効期間終了（E-030-08）・在庫不足（E-030-10）より先に通知する。数量を10以下にすると次の
    判定（クーポン）、クーポンを外すと在庫の判定へ進む。いずれもクーポンを外さず、在庫数量・カートを変更しない。"""

    allow_cart_quantity_over_limit()
    ended = make_coupon("ENDED", valid_from=at(2027, 1, 1), valid_to=at(2027, 3, 31, 23, 59, 59))
    over, empty = catalog_data["mug_blue"], catalog_data["note_dot"]
    Sku.objects.filter(pk=over.pk).update(stock_quantity=5)
    put_in_cart(buyer, over, 11, added_at=at(2027, 4, 1), coupon=ended)
    put_in_cart(buyer, empty, 1, added_at=at(2027, 4, 2))
    Product.objects.filter(pk=catalog_data["mug"].pk).update(is_published=False)
    with pytest.raises(BusinessError) as unpublished:
        services.place_order(actor_of(buyer), shipping())
    assert (unpublished.value.code, unpublished.value.context) == ("PRODUCT_NOT_AVAILABLE", {"sku_ids": [over.id]})
    Product.objects.filter(pk=catalog_data["mug"].pk).update(is_published=True)
    with pytest.raises(BusinessError) as limit:
        services.place_order(actor_of(buyer), shipping())
    assert limit.value.code == "QUANTITY_LIMIT_EXCEEDED"
    assert limit.value.context == {"sku_id": over.id, "limit": 10, "current_quantity": 11, "requested_quantity": 11}
    cart = Cart.objects.get(buyer=buyer, status="active")
    assert cart.coupon_id == ended.id
    assert sorted(CartItem.objects.filter(cart=cart).values_list("sku_id", "quantity")) == sorted(
        [(over.id, 11), (empty.id, 1)])
    assert (_stock(over), _stock(empty)) == (5, 0) and Order.objects.count() == 0
    CartItem.objects.filter(cart=cart, sku=over).update(quantity=5)
    with pytest.raises(BusinessError) as expired:
        services.place_order(actor_of(buyer), shipping())
    assert expired.value.code == "COUPON_EXPIRED"
    Cart.objects.filter(pk=cart.pk).update(coupon=None)
    with pytest.raises(BusinessError) as stock:
        services.place_order(actor_of(buyer), shipping())
    assert stock.value.code == "OUT_OF_STOCK"
    assert stock.value.context == {"items": [
        {"sku_id": empty.id, "sku": "NOTE-DT", "requested_quantity": 1, "stock_quantity": 0}]}


# trace: FR-034, CMP-008, IF-019
@pytest.mark.django_db
def test_buyer_cancel_returns_stock_of_every_order_line(clock, buyer, catalog_data):
    """FR-034 手順6 の例（QR-UT-002）：明細A 3個（在庫数量2）・明細B 1個（在庫数量0）の注文をキャンセルすると在庫数量は
    A 5・B 1（全注文明細を1回だけ戻す）。各在庫単位の更新日時は処理時刻。"""

    a, b = catalog_data["mug_blue"], catalog_data["board_l"]
    put_in_cart(buyer, a, 3, added_at=at(2027, 4, 1))
    put_in_cart(buyer, b, 1, added_at=at(2027, 4, 2))
    order = services.place_order(actor_of(buyer), shipping())
    Sku.objects.filter(pk=a.pk).update(stock_quantity=2)
    Sku.objects.filter(pk=b.pk).update(stock_quantity=0)
    clock.advance(minutes=5)
    detail = services.cancel_my_order(actor_of(buyer), order.order_id)
    assert detail.status == "cancelled" and detail.cancelled_at == clock.now()
    assert (_stock(a), _stock(b)) == (5, 1)
    assert set(Sku.objects.filter(pk__in=[a.pk, b.pk]).values_list("updated_at", flat=True)) == {clock.now()}
    assert OrderStatusHistory.objects.filter(order_id=order.order_id, to_status="cancelled").count() == 1


# trace: FR-045, CMP-008, IF-025
@pytest.mark.django_db
def test_admin_cancel_returns_stock_of_every_order_line(clock, buyer, admin, catalog_data):
    """FR-045 手順6 の例（QR-UT-002）：明細が在庫単位A 3個・在庫単位B 2個で、処理前の在庫数量が A 5・B 0 の場合、
    管理者のキャンセル後は A 8・B 2（全明細の数量を各在庫単位へ1回だけ加算する）。"""

    a, b = catalog_data["mug_blue"], catalog_data["board_l"]
    put_in_cart(buyer, a, 3, added_at=at(2027, 4, 1))
    put_in_cart(buyer, b, 2, added_at=at(2027, 4, 2))
    order = services.place_order(actor_of(buyer), shipping())
    Sku.objects.filter(pk=a.pk).update(stock_quantity=5)
    Sku.objects.filter(pk=b.pk).update(stock_quantity=0)
    clock.advance(minutes=5)
    detail = services.cancel_order_admin(actor_of(admin), str(order.order_id))
    assert detail.status == "cancelled"
    assert (_stock(a), _stock(b)) == (8, 2)
    assert set(Sku.objects.filter(pk__in=[a.pk, b.pk]).values_list("updated_at", flat=True)) == {clock.now()}
    last = detail.status_history[-1]
    assert (last.from_status, last.to_status, last.actor_role, last.actor_user_id) == (
        "created", "cancelled", "admin", admin.id)
