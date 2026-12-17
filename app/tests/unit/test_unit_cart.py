# trace: FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, CMP-006, IF-009, IF-010, IF-011, IF-012, IF-013, IF-014
"""CMP-006 カートサービス（FR-020〜FR-025、金額は FR-026）の単体試験（使い捨て試験用DB）。"""

from __future__ import annotations

import pytest
from _helpers import actor_of, at, make_coupon, make_sku, put_in_cart

from cart import services
from cart.models import Cart, CartItem
from catalog.models import Sku
from core.access import Actor
from core.errors import AuthenticationRequired, BusinessError, NotFound, ValidationError


# trace: FR-021, FR-022, FR-024, CMP-006
def _fields(error):
    return {item.field: item.reason for item in error.details}


# trace: FR-020, FR-021, CMP-006
def _active(user):
    return Cart.objects.filter(buyer=user, status=Cart.STATUS_ACTIVE)


# trace: FR-020, FR-026, CMP-006, IF-009
@pytest.mark.django_db
def test_get_cart_creates_empty_active_cart_once(clock, buyer):
    """FR-020：利用中カートが無い場合は明細0件・クーポンなしで作成し、金額はすべて0円。"""

    view = services.get_cart(actor_of(buyer))
    again = services.get_cart(actor_of(buyer))
    assert view.items == [] and view.total_quantity == 0 and view.coupon is None
    assert view.amounts.total == 0 and again.amounts.subtotal == 0
    assert _active(buyer).count() == 1


# trace: FR-020, FR-026, CMP-006, IF-009
@pytest.mark.django_db
def test_get_cart_lists_items_in_added_order_with_current_price(clock, buyer, catalog_data):
    """FR-020：明細はカートへ追加した順。金額は現在の税抜価格で FR-026 により算出する。"""

    put_in_cart(buyer, catalog_data["board_l"], 1, added_at=at(2027, 4, 2))
    put_in_cart(buyer, catalog_data["mug_blue"], 2, added_at=at(2027, 4, 1))
    Sku.objects.filter(pk=catalog_data["mug_blue"].pk).update(price=1600)
    view = services.get_cart(actor_of(buyer))
    assert [(i.sku, i.unit_price, i.quantity, i.line_amount) for i in view.items] == [
        ("MUG-BL", 1600, 2, 3200), ("BRD-L", 3200, 1, 3200)]
    assert view.total_quantity == 3
    assert (view.amounts.subtotal, view.amounts.shipping_fee, view.amounts.tax_amount, view.amounts.total) == (
        6400, 0, 640, 7040)
    first = view.items[0]
    assert (first.product_name, first.spec_name, first.stock_quantity) == ("Stone Mug", "ブルー", 20)


# trace: FR-021, CMP-006, IF-010
@pytest.mark.django_db
def test_add_item_creates_line_and_merges_same_sku(clock, buyer, catalog_data):
    """FR-021 手順6・9：同一在庫単位は1行で合算。在庫単位の在庫数量は変更しない。"""

    actor = actor_of(buyer)
    sku = catalog_data["mug_blue"]
    services.add_item(actor, {"sku_id": sku.id, "quantity": 8})
    view = services.add_item(actor, {"sku_id": sku.id, "quantity": 2})
    assert [(i.sku_id, i.quantity) for i in view.items] == [(sku.id, 10)]
    assert CartItem.objects.filter(cart__buyer=buyer).count() == 1
    assert Sku.objects.get(pk=sku.pk).stock_quantity == 20
    assert _active(buyer).get().updated_at == clock.now()


# trace: FR-021, CMP-006, IF-010
@pytest.mark.django_db
def test_add_item_quantity_limit_ten_per_sku(clock, buyer, catalog_data):
    """E-021-05：合算数量が10を超える（既存8＋3＝11、明細なしで11）は業務エラーで明細は変わらない。"""

    actor = actor_of(buyer)
    sku = catalog_data["mug_blue"]
    with pytest.raises(BusinessError) as fresh:
        services.add_item(actor, {"sku_id": sku.id, "quantity": 11})
    assert fresh.value.code == "QUANTITY_LIMIT_EXCEEDED"
    assert fresh.value.context == {"sku_id": sku.id, "limit": 10, "current_quantity": 0, "requested_quantity": 11}
    assert not _active(buyer).exists()  # 異常終了時は利用中カートも作成しない
    services.add_item(actor, {"sku_id": sku.id, "quantity": 8})
    with pytest.raises(BusinessError) as merged:
        services.add_item(actor, {"sku_id": sku.id, "quantity": 3})
    assert merged.value.context["current_quantity"] == 8 and merged.value.context["requested_quantity"] == 11
    assert CartItem.objects.get(cart__buyer=buyer).quantity == 8
    other = services.add_item(actor, {"sku_id": catalog_data["mug_white"].id, "quantity": 3})
    assert sorted(i.quantity for i in other.items) == [3, 8]  # 同一商品でも在庫単位が異なれば別に数える


# trace: FR-021, CMP-006, IF-010
@pytest.mark.django_db
def test_add_item_stock_boundary(clock, buyer, catalog_data):
    """E-021-06：合算数量が在庫数量を超える（在庫0を含む）は在庫不足。在庫数量ちょうどは追加できる。"""

    actor = actor_of(buyer)
    white = catalog_data["mug_white"]  # 在庫3
    services.add_item(actor, {"sku_id": white.id, "quantity": 3})
    with pytest.raises(BusinessError) as caught:
        services.add_item(actor, {"sku_id": white.id, "quantity": 1})
    assert caught.value.code == "OUT_OF_STOCK"
    assert caught.value.context == {"items": [{"sku_id": white.id, "sku": "MUG-WH", "requested_quantity": 4,
                                               "stock_quantity": 3}]}
    with pytest.raises(BusinessError) as zero:
        services.add_item(actor, {"sku_id": catalog_data["note_dot"].id, "quantity": 1})
    assert zero.value.code == "OUT_OF_STOCK"


# trace: FR-021, CMP-006, IF-010
@pytest.mark.django_db
@pytest.mark.parametrize(
    ("data", "fields"),
    [
        ({}, {"sku_id": services.REASON_SKU_REQUIRED, "quantity": services.REASON_QUANTITY}),
        ({"sku_id": "", "quantity": 0}, {"sku_id": services.REASON_SKU_REQUIRED, "quantity": services.REASON_QUANTITY}),
        ({"sku_id": "1", "quantity": "1"},
         {"sku_id": services.REASON_SKU_INTEGER, "quantity": services.REASON_QUANTITY}),
        ({"sku_id": 1.5, "quantity": -1},
         {"sku_id": services.REASON_SKU_INTEGER, "quantity": services.REASON_QUANTITY}),
        ({"sku_id": True, "quantity": True},
         {"sku_id": services.REASON_SKU_INTEGER, "quantity": services.REASON_QUANTITY}),
    ],
)
def test_add_item_input_errors_list_all_fields(clock, buyer, data, fields):
    """E-021-03：在庫単位IDの未入力・整数でない値、数量の未入力・整数でない・0以下を全項目通知する。"""

    with pytest.raises(ValidationError) as caught:
        services.add_item(actor_of(buyer), data)
    assert _fields(caught.value) == fields


# trace: FR-021, CMP-006, IF-010
@pytest.mark.django_db
def test_add_item_unknown_or_unpublished_sku_is_not_found(clock, buyer, catalog_data):
    """E-021-04：存在しない・非公開商品の在庫単位は区別せず対象なし。"""

    for sku_id in (99999999, catalog_data["pot"].id, 0):
        with pytest.raises(NotFound) as caught:
            services.add_item(actor_of(buyer), {"sku_id": sku_id, "quantity": 1})
        assert caught.value.message == "指定した商品の規格が見つかりません。"


# trace: FR-021, FR-020, CMP-006, IF-010
@pytest.mark.django_db
def test_cart_operations_require_existing_actor(clock):
    ghost = Actor(123456, "buyer")
    with pytest.raises(AuthenticationRequired):
        services.get_cart(ghost)
    with pytest.raises(AuthenticationRequired):
        services.add_item(ghost, {"sku_id": 1, "quantity": 1})


# trace: FR-022, CMP-006, IF-011
@pytest.mark.django_db
def test_change_quantity_boundaries(clock, buyer, catalog_data):
    """FR-022：変更後の数量は1以上10以下かつ在庫数量以下（境界 10／11、在庫ちょうど／超過）。"""

    actor = actor_of(buyer)
    cart = put_in_cart(buyer, catalog_data["mug_blue"], 1)
    item = cart.items.get()
    view = services.change_quantity(actor, str(item.id), {"quantity": 10})
    assert view.items[0].quantity == 10
    with pytest.raises(BusinessError) as limit:
        services.change_quantity(actor, item.id, {"quantity": 11})
    assert limit.value.code == "QUANTITY_LIMIT_EXCEEDED"
    assert limit.value.context == {"sku_id": catalog_data["mug_blue"].id, "limit": 10, "current_quantity": 10,
                                   "requested_quantity": 11}
    white = put_in_cart(buyer, catalog_data["mug_white"], 1).items.get(sku=catalog_data["mug_white"])
    assert services.change_quantity(actor, white.id, {"quantity": 3}).total_quantity == 13
    with pytest.raises(BusinessError) as stock:
        services.change_quantity(actor, white.id, {"quantity": 4})
    assert stock.value.code == "OUT_OF_STOCK" and stock.value.context["items"][0]["requested_quantity"] == 4
    assert CartItem.objects.get(pk=white.pk).quantity == 3


# trace: FR-022, CMP-006, IF-011
@pytest.mark.django_db
def test_change_quantity_input_and_target_errors(clock, buyer, other_buyer, catalog_data):
    """E-022：数量の入力エラーは対象判定より先。他人・削除済み・解釈不能な明細IDは対象なし。"""

    actor = actor_of(buyer)
    foreign = put_in_cart(other_buyer, catalog_data["mug_blue"], 1).items.get()
    for bad in (0, "2", None, 2.0):
        with pytest.raises(ValidationError) as caught:
            services.change_quantity(actor, foreign.id, {"quantity": bad})
        assert _fields(caught.value) == {"quantity": services.REASON_QUANTITY}
    for target in (foreign.id, "abc", "99999999"):
        with pytest.raises(NotFound) as missing:
            services.change_quantity(actor, target, {"quantity": 1})
        assert missing.value.message == "指定したカート明細が見つかりません。"
    assert CartItem.objects.get(pk=foreign.pk).quantity == 1


# trace: FR-023, CMP-006, IF-012
@pytest.mark.django_db
def test_remove_item_keeps_coupon_and_second_delete_is_not_found(clock, buyer, catalog_data):
    """FR-023：明細を削除してもクーポンの適用は変更しない。削除済み明細の再削除は対象なし（CMN-19）。"""

    coupon = make_coupon("SAVE5", value=100)
    cart = put_in_cart(buyer, catalog_data["mug_blue"], 1, coupon=coupon)
    item = cart.items.get()
    view = services.remove_item(actor_of(buyer), item.id)
    assert view.items == [] and view.coupon is not None and view.coupon.coupon_code == "SAVE5"
    assert view.coupon.is_applicable is False and view.coupon.inapplicable_reason == "empty_cart"
    assert Cart.objects.get(pk=cart.pk).coupon_id == coupon.id
    with pytest.raises(NotFound):
        services.remove_item(actor_of(buyer), item.id)


# trace: FR-024, FR-026, CMP-006, IF-013
@pytest.mark.django_db
def test_apply_coupon_normalizes_code_and_discounts(clock, buyer, catalog_data):
    """FR-024 手順3・11・12：前後空白除去・英大文字化したコードで適用し、FR-026 の割引額を反映する。"""

    make_coupon("WELCOME10", discount_type="percent", value=10, minimum=3000)
    put_in_cart(buyer, catalog_data["mug_blue"], 2)  # 小計 3,000円（最低購入金額ちょうど）
    view = services.apply_coupon(actor_of(buyer), {"coupon_code": " welcome10\u3000"})
    assert view.coupon.coupon_code == "WELCOME10" and view.coupon.is_applicable is True
    assert (view.amounts.subtotal, view.amounts.discount_amount, view.amounts.discounted_subtotal) == (3000, 300, 2700)
    assert (view.amounts.shipping_fee, view.amounts.tax_amount, view.amounts.total) == (500, 320, 3520)


# trace: FR-024, CMP-006, IF-013
@pytest.mark.django_db
def test_apply_coupon_judgement_order(clock, buyer, catalog_data):
    """FR-024 判定順：入力→明細0件→適用中→存在→開始前→終了後→最低購入金額。各エラーで適用状態は変わらない。"""

    actor = actor_of(buyer)
    make_coupon("FUTURE", valid_from=at(2027, 4, 15, 10, 0, 1), valid_to=at(2027, 12, 31))
    make_coupon("PAST", valid_from=at(2027, 1, 1), valid_to=at(2027, 4, 15, 9, 59, 59))
    make_coupon("MIN", minimum=3001)
    edge = make_coupon("EDGE", valid_from=at(2027, 4, 15, 10), valid_to=at(2027, 4, 15, 10))
    for bad in ("", " ", "A" * 21, "AB_C", "クーポン", None, 5):
        with pytest.raises(ValidationError):
            services.apply_coupon(actor, {"coupon_code": bad})
    with pytest.raises(BusinessError) as empty:
        services.apply_coupon(actor, {"coupon_code": "NOPE"})
    assert empty.value.code == "CART_EMPTY"
    put_in_cart(buyer, catalog_data["mug_blue"], 2)
    expected = {"NOPE": "COUPON_NOT_FOUND", "FUTURE": "COUPON_NOT_STARTED", "PAST": "COUPON_EXPIRED",
                "MIN": "COUPON_MINIMUM_NOT_MET"}
    for code, error in expected.items():
        with pytest.raises(BusinessError) as caught:
            services.apply_coupon(actor, {"coupon_code": code})
        assert caught.value.code == error
    assert _active(buyer).get().coupon_id is None
    assert services.apply_coupon(actor, {"coupon_code": "edge"}).coupon.coupon_code == "EDGE"  # 開始＝終了＝処理時刻
    with pytest.raises(BusinessError) as applied:
        services.apply_coupon(actor, {"coupon_code": "EDGE"})
    assert applied.value.code == "COUPON_ALREADY_APPLIED" and applied.value.context == {"coupon_code": "EDGE"}
    assert _active(buyer).get().coupon_id == edge.id


# trace: FR-024, CMP-006, IF-013
@pytest.mark.django_db
def test_apply_coupon_error_contexts(clock, buyer, catalog_data):
    """E-024-07〜09：期間エラーは有効開始・終了日時、最低購入金額エラーは最低購入金額と現在の小計を通知する。"""

    actor = actor_of(buyer)
    future = make_coupon("FUTURE2", valid_from=at(2027, 5, 1), valid_to=at(2027, 5, 31))
    make_coupon("MIN5000", minimum=5000)
    put_in_cart(buyer, catalog_data["mug_blue"], 1)
    with pytest.raises(BusinessError) as period:
        services.apply_coupon(actor, {"coupon_code": "FUTURE2"})
    assert period.value.context == {"valid_from": future.valid_from, "valid_to": future.valid_to}
    with pytest.raises(BusinessError) as minimum:
        services.apply_coupon(actor, {"coupon_code": "MIN5000"})
    assert minimum.value.context == {"minimum_amount": 5000, "subtotal": 1500}


# trace: FR-025, CMP-006, IF-014
@pytest.mark.django_db
def test_remove_coupon_is_idempotent(clock, buyer, catalog_data):
    """FR-025：適用中のクーポンを解除する。未適用でも正常終了し、利用中カートが無ければ作成する。"""

    actor = actor_of(buyer)
    view = services.remove_coupon(actor)
    assert view.coupon is None and _active(buyer).count() == 1
    put_in_cart(buyer, catalog_data["mug_blue"], 1, coupon=make_coupon("X1"))
    cleared = services.remove_coupon(actor)
    assert cleared.coupon is None and cleared.amounts.discount_amount == 0
    assert _active(buyer).get().coupon_id is None


# trace: FR-020, FR-026, CMP-006, IF-009
@pytest.mark.django_db
def test_cart_shows_inapplicable_coupon_without_removing_it(clock, buyer, catalog_data):
    """FR-026 手順3：条件を満たさなくなったクーポンは自動で外さず、適用不可と理由を返す。"""

    coupon = make_coupon("SHORT", valid_from=at(2027, 1, 1), valid_to=at(2027, 4, 15, 10))
    put_in_cart(buyer, catalog_data["mug_blue"], 1, coupon=coupon)
    clock.set(at(2027, 4, 15, 10, 0, 1))
    view = services.get_cart(actor_of(buyer))
    assert view.coupon.is_applicable is False and view.coupon.inapplicable_reason == "expired"
    assert view.amounts.discount_amount == 0
    assert _active(buyer).get().coupon_id == coupon.id


# trace: FR-020, CMP-006, IF-009
@pytest.mark.django_db
def test_concurrent_cart_creation_falls_back_to_existing_cart(clock, buyer):
    """同時作成で一意制約違反となった場合は、先に作成された利用中カートを使う（CMN-19）。"""

    from unittest import mock

    from django.db import IntegrityError

    existing = Cart.objects.create(buyer=buyer, status=Cart.STATUS_ACTIVE, created_at=clock.now(),
                                   updated_at=clock.now())
    with mock.patch.object(services, "_active_cart_locked", return_value=None), \
            mock.patch.object(Cart.objects, "create", side_effect=IntegrityError("dup")):
        cart = services._get_or_create_active_cart(buyer.id, clock.now())
    assert cart.pk == existing.pk


# trace: FR-021, CMP-006, IF-010
@pytest.mark.django_db
def test_add_item_for_unpublished_check_uses_product_state(clock, buyer, catalog_data):
    other = make_sku(catalog_data["hidden"], catalog_data["sup_a"], "POT-BK", stock=5)
    with pytest.raises(NotFound):
        services.add_item(actor_of(buyer), {"sku_id": other.id, "quantity": 1})
    assert not CartItem.objects.exists()


# trace: FR-022, CMP-006, IF-011
@pytest.mark.django_db
def test_change_quantity_decrease_still_over_stock_and_same_quantity(clock, buyer, catalog_data):
    """FR-022 手順6・7・E-022-06 の例（QR-UT-002）：明細8個・在庫数量5で6個に変更（数量を減らす変更）は在庫不足で
    明細は8個のまま、5個に変更すると成功する。変更後の数量が現在の数量と同じ場合も正常終了し、カートの更新日時を処理時刻に
    する。在庫数量は変更しない。"""

    actor = actor_of(buyer)
    sku = catalog_data["mug_blue"]
    item = put_in_cart(buyer, sku, 8).items.get()
    Sku.objects.filter(pk=sku.pk).update(stock_quantity=5)
    with pytest.raises(BusinessError) as stock:
        services.change_quantity(actor, item.id, {"quantity": 6})
    assert stock.value.code == "OUT_OF_STOCK"
    assert stock.value.context == {"items": [
        {"sku_id": sku.id, "sku": "MUG-BL", "requested_quantity": 6, "stock_quantity": 5}]}
    assert CartItem.objects.get(pk=item.pk).quantity == 8
    clock.advance(minutes=1)
    changed = services.change_quantity(actor, item.id, {"quantity": 5})
    assert changed.items[0].quantity == 5 and CartItem.objects.get(pk=item.pk).quantity == 5
    assert Cart.objects.get(pk=item.cart_id).updated_at == clock.now()
    clock.advance(minutes=1)
    same = services.change_quantity(actor, item.id, {"quantity": 5})
    assert same.items[0].quantity == 5 and same.total_quantity == 5
    assert Cart.objects.get(pk=item.cart_id).updated_at == clock.now()
    assert Sku.objects.get(pk=sku.pk).stock_quantity == 5
