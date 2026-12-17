# trace: NFR-SC-05, FR-022, FR-023, FR-030, FR-031, FR-034, FR-043, FR-044, FR-045
# trace: DES-010, IF-028, CMP-001, CMP-015, SEQ-015, EC-027
"""GAP_FILL（結合試験 visit 4 / round 13 で追加）：状態を変える画面の更新POSTの CSRF・送信トークンの負例。

追加理由：独立 Security Review（INTEGRATION_TEST scope）の推奨 SR-IT-001。既存ケース（IT-093・IT-094・IT-276）の
CSRF の負例はカート追加・クーポン適用／解除・ログアウト・会員登録・ログインの6操作だけで、数量変更・明細削除・
注文確定・支払・購入者のキャンセル・管理者の出荷登録／配達完了登録／キャンセルの8操作を確かめていなかった。
DES-010 の動的診断ではトークン中継が正規の形式の両トークンを最新値へ置き換えるため、トークン自体の欠落・誤りの
拒否は機能試験で確かめる（DES-010「トークン検証そのものの確認と残余」）。

期待値は要件・確定設計から導く。NFR-SC-05：他のサイトから送信させた更新要求は拒否される。EC-027・IF-028：
CSRF トークンまたは送信トークンが無い・一致しない更新POSTは 403 の SCR-901（権限なし：見出し「この画面・操作を
利用する権限がありません」。ui_report_requirements SCR-901-V02）で、データを変更しない。SEQ-015・CMP-015：
送信トークンはセッションに束縛され、他のセッションのトークンは無効。正の対照として、同じセッションで描画した
両トークンでは各操作が要件どおりに成功する（FR-022 数量変更、FR-023 明細削除、FR-030 注文確定、FR-031 支払、
FR-034 購入者のキャンセル、FR-043 出荷登録、FR-044 配達完了登録、FR-045 管理者のキャンセル）。
製品の現在の挙動を正解と仮定しない。
"""

from __future__ import annotations

import pytest
from _helpers import (
    SHIPPING,
    api_for,
    csrf_of,
    new_client,
    place_order,
    screen_client_for,
    set_status,
    text_of,
)

PERMISSION_HEADING = "この画面・操作を利用する権限がありません"
VARIANTS = ("csrf-missing", "csrf-other-session", "submission-missing", "submission-other-session")


# trace: NFR-SC-05, DES-010
def _world():
    """更新POSTが変更しうる業務データ全体（注文・カート・在庫・決済記録・注文状態履歴）の写し。"""

    from cart.models import Cart, CartItem
    from catalog.models import Sku
    from orders.models import Order, OrderStatusHistory, PaymentRecord

    return (
        list(Order.objects.order_by("id").values_list("id", "status", "tracking_number", "paid_at", "shipped_at",
                                                      "delivered_at", "cancelled_at")),
        list(Cart.objects.order_by("id").values_list("id", "status", "coupon_id")),
        list(CartItem.objects.order_by("id").values_list("id", "cart_id", "sku_id", "quantity")),
        list(Sku.objects.order_by("id").values_list("id", "stock_quantity")),
        PaymentRecord.objects.count(),
        OrderStatusHistory.objects.count(),
    )


# trace: NFR-SC-05, IF-028, CMP-015, SEQ-015, EC-027
def _forged(client, attacker, form_url, data, variant):
    """利用者のセッションに、欠落または他のセッションの CSRF トークン／送信トークンを組み合わせた本文を作る。"""

    csrf, token = csrf_of(client, form_url)
    other_csrf, other_token = csrf_of(attacker, "/register/")
    payload = dict(data)
    if variant == "csrf-missing":
        payload["submission_token"] = token
    elif variant == "csrf-other-session":
        payload.update(csrfmiddlewaretoken=other_csrf, submission_token=token)
    elif variant == "submission-missing":
        payload["csrfmiddlewaretoken"] = csrf
    else:
        payload.update(csrfmiddlewaretoken=csrf, submission_token=other_token)
    return payload


# trace: NFR-SC-05, IF-028, CMP-015, EC-027
def _valid(client, form_url, action, data):
    csrf, token = csrf_of(client, form_url)
    return client.post(action, dict(data, csrfmiddlewaretoken=csrf, submission_token=token))


# trace: NFR-SC-05, FR-022, FR-023, FR-030, FR-031, FR-034, FR-043, FR-044, FR-045, IF-028, CMP-015, EC-027
@pytest.mark.django_db
def test_state_changing_posts_without_or_with_foreign_tokens_are_rejected_and_change_nothing(
        clock, buyer, admin, catalog_data):
    # 検証する受入条件・関連設計: GAP_FILL（SR-IT-001）, IF-028, CMP-015, SEQ-015, EC-027, SCR-901-V02
    from cart.models import CartItem
    from orders.models import Order

    api = api_for(buyer)
    note = catalog_data["note_grid"]
    pay_id = place_order(api, note)["order_id"]
    cancel_id = place_order(api, note)["order_id"]
    ship_id = place_order(api, note)["order_id"]
    deliver_id = place_order(api, note)["order_id"]
    admin_cancel_id = place_order(api, note)["order_id"]
    set_status(ship_id, "paid")
    set_status(deliver_id, "shipped")
    for sku in (catalog_data["mug_blue"], catalog_data["board_l"]):
        status, body = api.post("/api/cart/items", {"sku_id": sku.pk, "quantity": 1})
        assert status == 200, body
    mug_item = CartItem.objects.get(cart__buyer=buyer, cart__status="active", sku=catalog_data["mug_blue"])
    board_item = CartItem.objects.get(cart__buyer=buyer, cart__status="active", sku=catalog_data["board_l"])
    shopper = screen_client_for(buyer)
    staff = screen_client_for(admin)
    attacker = new_client()
    operations = [
        ("FR-022 数量変更", shopper, "/cart/", f"/cart/items/{mug_item.id}/quantity", {"quantity": "2"},
         lambda: CartItem.objects.get(pk=mug_item.id).quantity == 2),
        ("FR-023 明細削除", shopper, "/cart/", f"/cart/items/{board_item.id}/delete", {},
         lambda: not CartItem.objects.filter(pk=board_item.id).exists()),
        ("FR-030 注文確定", shopper, "/checkout/", "/checkout/", SHIPPING,
         lambda: Order.objects.filter(buyer=buyer).count() == 6),
        ("FR-031 支払", shopper, f"/orders/{pay_id}/payment/", f"/orders/{pay_id}/payment/",
         {"mock_instruction": "approve"}, lambda: Order.objects.get(pk=pay_id).status == "paid"),
        ("FR-034 購入者のキャンセル", shopper, f"/orders/{cancel_id}/", f"/orders/{cancel_id}/cancel", {},
         lambda: Order.objects.get(pk=cancel_id).status == "cancelled"),
        ("FR-043 出荷登録", staff, f"/admin/orders/{ship_id}/", f"/admin/orders/{ship_id}/shipment",
         {"tracking_number": "TRK-GAP-1"},
         lambda: Order.objects.filter(pk=ship_id, status="shipped", tracking_number="TRK-GAP-1").exists()),
        ("FR-044 配達完了登録", staff, f"/admin/orders/{deliver_id}/", f"/admin/orders/{deliver_id}/delivery", {},
         lambda: Order.objects.get(pk=deliver_id).status == "delivered"),
        ("FR-045 管理者のキャンセル", staff, f"/admin/orders/{admin_cancel_id}/",
         f"/admin/orders/{admin_cancel_id}/cancel", {},
         lambda: Order.objects.get(pk=admin_cancel_id).status == "cancelled"),
    ]
    for label, client, form_url, action, data, succeeded in operations:
        for variant in VARIANTS:
            # フォーム画面の表示（トークンの取得）の後、更新POSTの直前の状態を基準にする
            payload = _forged(client, attacker, form_url, data, variant)
            before = _world()
            response = client.post(action, payload)
            assert response.status_code == 403, (label, variant, response.status_code)
            assert PERMISSION_HEADING in text_of(response), (label, variant)
            assert _world() == before, (label, variant)
        # 正の対照：同じセッションで描画した両トークンでは、同じ操作が要件どおりに成功する
        response = _valid(client, form_url, action, data)
        assert response.status_code == 302, (label, response.status_code)
        assert succeeded(), label
