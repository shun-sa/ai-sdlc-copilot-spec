# trace: FR-030, NFR-SC-10
# trace: DES-008, DES-010, IF-001, IF-015, IF-028, CMP-001, CMP-008, CMP-013, EC-018
"""GAP_FILL（結合試験 visit 4 / round 13 で追加）：注文確定の途中のシステムエラーの通知内容（AC-UC-006-022）。

追加理由：独立 Quality Review（INTEGRATION_TEST scope）の推奨 QR-IT-002。既存ケース（IT-042）は AC-UC-006-022 の
「何も変更しない」と API の 500 INTERNAL_ERROR・内部情報なしを確かめるが、Then の「システムエラーとして時間をおいて
再実行するよう通知される」の通知の文言（画面 SCR-901 のシステムエラー表示、API の利用者向け文言）を確かめていなかった。

期待値は要件・確定設計から導く。AC-UC-006-022 の Given（確定時刻 2027-04-10 10:00、在庫単位 MUG-001-BL 1,500円・在庫10、
CLO-002-WH 400円・在庫5、利用中カート MUG-001-BL 数量2・CLO-002-WH 数量3、クーポン未適用、注文0件）と Then（注文確定が
行われず、システムエラーとして時間をおいて再実行するよう通知される。通知に内部情報を含めない。在庫 10・5 のまま、注文・
注文明細・配送先・注文状態履歴は0件、カートは利用中で2件の明細が残る）。画面の文言は ui_report_requirements の
SCR-901-V03（見出し「システムエラーが発生しました」、メッセージ「時間をおいて再度操作してください。解消しない場合は
当社までお問い合わせください。」）、API の文言は DES-008 のシステムエラー（500 INTERNAL_ERROR「システムエラーが
発生しました。時間をおいて再実行し、解消しない場合はお問い合わせください。」、details 空・context {}）。障害は
NFR-OM-06 (3) の試験フック（DES-010：注文確定の途中の障害注入）で起こす。製品の現在の挙動を正解と仮定しない。
"""

from __future__ import annotations

import json

import pytest
from _helpers import (
    SHIPPING,
    advance,
    api_for,
    at,
    make_product,
    make_sku,
    make_supplier,
    screen_login,
    screen_post,
    stock_of,
    text_of,
)

SCREEN_HEADING = "システムエラーが発生しました"
SCREEN_MESSAGE = "時間をおいて再度操作してください。解消しない場合は当社までお問い合わせください。"
API_MESSAGE = "システムエラーが発生しました。時間をおいて再実行し、解消しない場合はお問い合わせください。"
LEAKS = ("Traceback", 'File "', "InjectedFault", "order_place_after_stock", "orders/services", "psycopg", "SELECT ")


# trace: FR-030, NFR-SC-10, DES-010
def _given(buyer):
    """AC-UC-006-022 の Given の在庫単位と購入者Aの利用中カート（MUG-001-BL 数量2、CLO-002-WH 数量3）。"""

    supplier = make_supplier("SUP-22")
    mug = make_product("MUG-001", "ステンレスマグ")
    cloth = make_product("CLO-002", "綿ふきん")
    mug_blue = make_sku(mug, supplier, "MUG-001-BL", price=1500, stock=10, spec="ブルー")
    cloth_white = make_sku(cloth, supplier, "CLO-002-WH", price=400, stock=5, spec="ホワイト")
    api = api_for(buyer)
    for sku, quantity in ((mug_blue, 2), (cloth_white, 3)):
        status, body = api.post("/api/cart/items", {"sku_id": sku.pk, "quantity": quantity})
        assert status == 200, body
    return api, mug_blue, cloth_white


# trace: FR-030, NFR-SC-10, DES-010
def _nothing_changed(buyer, mug_blue, cloth_white):
    from cart.models import Cart
    from orders.models import Order, OrderItem, OrderStatusHistory, ShippingAddress

    assert stock_of(mug_blue) == 10 and stock_of(cloth_white) == 5
    assert Order.objects.count() == 0 and OrderItem.objects.count() == 0
    assert ShippingAddress.objects.count() == 0 and OrderStatusHistory.objects.count() == 0
    cart = Cart.objects.get(buyer=buyer)
    assert cart.status == "active" and cart.coupon_id is None
    assert sorted(cart.items.values_list("sku__sku", "quantity")) == [("CLO-002-WH", 3), ("MUG-001-BL", 2)]


# trace: FR-030, NFR-SC-10, IF-015, IF-028, CMP-001, CMP-008, CMP-013, EC-018
@pytest.mark.django_db
def test_system_error_during_order_notifies_retry_later_without_internal_details(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-006-022, GAP_FILL（QR-IT-002）, DES-008, SCR-901-V03
    from django.test import Client

    from core import testhooks
    from orders.models import Order

    clock.set(at(2027, 4, 10, 10))
    api, mug_blue, cloth_white = _given(buyer)
    # 画面（SCR-006 の注文確定）：システムエラーは 500 の SCR-901（システムエラー）。試験クライアントは
    # 製品の handler500 の応答を受け取る（例外を試験側へ再送出させない）
    client = Client(enforce_csrf_checks=True, raise_request_exception=False)
    assert screen_login(client, buyer.email).status_code == 302
    testhooks.set_fail_point("order_place_after_stock")
    response = screen_post(client, "/checkout/", "/checkout/", SHIPPING)
    html = text_of(response)
    assert response.status_code == 500
    assert SCREEN_HEADING in html and SCREEN_MESSAGE in html
    for leak in LEAKS:
        assert leak not in html, leak
    _nothing_changed(buyer, mug_blue, cloth_white)
    # API（IF-015）：500 INTERNAL_ERROR と、時間をおいて再実行し解消しない場合は問い合わせる旨の利用者向け文言
    response = api.call("POST", "/api/orders", SHIPPING)
    text = response.content.decode("utf-8")
    body = json.loads(text)
    assert response.status_code == 500
    assert body["error"] == {"code": "INTERNAL_ERROR", "message": API_MESSAGE, "details": [], "context": {}}
    for leak in LEAKS:
        assert leak not in text, leak
    _nothing_changed(buyer, mug_blue, cloth_white)
    # 時間をおいた再実行：障害が解消していれば同じカートで注文確定できる（通知どおり再実行できる）
    testhooks.set_fail_point("order_place_after_stock", False)
    advance(clock, minutes=10)
    response = screen_post(client, "/checkout/", "/checkout/", SHIPPING)
    order = Order.objects.get(buyer=buyer)
    assert response.status_code == 302 and response["Location"] == f"/orders/{order.id}/complete/"
    assert stock_of(mug_blue) == 8 and stock_of(cloth_white) == 2
