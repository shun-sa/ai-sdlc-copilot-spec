# trace: FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, NFR-SC-24, SCR-101, SCR-102, SCR-103, CMP-001, IF-028
# trace: SEQ-010, SEQ-011, SEQ-012
"""CMP-001 管理者向け画面（SCR-101 在庫単位一覧・SCR-102
 注文一覧・SCR-103 注文詳細と出荷・配達完了・キャンセル）の単体試験。"""

from __future__ import annotations

import pytest
from _helpers import at, form_token, messages_of, place_order_for, set_status, web_login

from orders.models import Order, PaymentRecord


# trace: FR-040, SCR-101, CMP-001
@pytest.fixture
def operator(client, clock, admin):
    return web_login(client, admin, clock.now())


# trace: FR-040, SCR-101, CMP-001, IF-028, SEQ-011
@pytest.mark.django_db
def test_sku_list_screen(client, operator, catalog_data):
    """SCR-101：全在庫単位（非公開・在庫0を含む）を表示し、仕入先の選択肢・条件の保持・入力エラー・0件表示を行う。"""

    html = client.get("/admin/skus/").content.decode()
    assert "POT-WH" in html and "JAR-500" in html and "仕入エー" in html and "非公開" in html
    low = client.get(f"/admin/skus/?low_stock_only=true&supplier_id={catalog_data['sup_b'].id}").content.decode()
    assert "NOTE-DT" in low and "BRD-L" not in low
    bad = client.get("/admin/skus/?supplier_id=999999&page=0&sku=" + "A" * 33).content.decode()
    assert "検索条件に誤りがあります。条件を指定し直してください。" in bad
    assert "仕入先：登録されている仕入先を指定してください。" in bad and "SKUは32文字以内で入力してください。" in bad
    assert "該当する在庫単位はありません。" in client.get("/admin/skus/?sku=ZZZ").content.decode()


# trace: FR-041, SCR-102, CMP-001, IF-028, SEQ-012
@pytest.mark.django_db
def test_order_list_screen_and_restored_query(client, clock, operator, buyer, catalog_data):
    """SCR-102：注文一覧の検索と、注文詳細の「注文一覧へ戻る」で検索条件を復元する。"""

    assert "該当する注文はありません。" in client.get("/admin/orders/").content.decode()
    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    listing = client.get("/admin/orders/?status=created&buyer_email=buyer1").content.decode()
    assert order.order_number in listing and "注文受付" in listing and "buyer1@example.com" in listing
    detail = client.get(f"/admin/orders/{order.order_id}/").content.decode()
    assert "/admin/orders/?status=created&amp;buyer_email=buyer1" in detail
    invalid = client.get("/admin/orders/?ordered_from=2027-04-10&ordered_to=2027-04-09&page=0").content.decode()
    assert "注文日（開始）には注文日（終了）以前の日付を指定してください。" in invalid
    assert "ページ：" in invalid


# trace: FR-042, NFR-SC-24, SCR-103, CMP-001, IF-028, SEQ-012
@pytest.mark.django_db
def test_order_detail_screen_shows_buyer_and_payments(client, clock, operator, buyer, catalog_data):
    """SCR-103：購入者情報・決済記録（結果の表示名）・操作可否。存在しない注文は SCR-901（404）。"""

    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    detail = client.get(f"/admin/orders/{order.order_id}/").content.decode()
    assert "決済記録はありません。" in detail and "購入 一郎" in detail
    PaymentRecord.objects.create(order_id=order.order_id, result="declined", amount=order.amounts.total,
                                 processed_at=at(2027, 4, 15, 11))
    with_payment = client.get(f"/admin/orders/{order.order_id}/").content.decode()
    assert "否認" in with_payment and "2027/04/15 11:00" in with_payment
    assert client.get("/admin/orders/99999999/").status_code == 404


# trace: FR-043, FR-044, SCR-103, CMP-001, IF-028, SEQ-012
@pytest.mark.django_db
def test_ship_and_deliver_screens(client, clock, operator, buyer, catalog_data):
    """SCR-103：出荷登録（伝票番号の入力エラー・状態不正の文言）と配達完了登録。"""

    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    url = f"/admin/orders/{order.order_id}/"

    def post(action, data=None):
        return client.post(url + action, {"submission_token": form_token(client, url), **(data or {})}, follow=True)

    not_paid = post("shipment", {"tracking_number": ""})
    assert "この注文は出荷登録できません（現在の状態：注文受付）。" in messages_of(not_paid)
    set_status(order.order_id, "paid")
    invalid = post("shipment", {"tracking_number": "番号!"})
    assert "配送伝票番号は英数字とハイフンの30文字以内で入力してください。" in invalid.content.decode()
    assert 'value="番号!"' in invalid.content.decode()
    shipped = post("shipment", {"tracking_number": "TRK-001"})
    assert "出荷登録しました。" in messages_of(shipped) and "TRK-001" in shipped.content.decode()
    delivered = post("delivery")
    assert "配達完了を登録しました。" in messages_of(delivered)
    again = post("delivery")
    assert "この注文は配達完了登録できません（現在の状態：配達完了）。" in messages_of(again)
    assert Order.objects.get(pk=order.order_id).status == "delivered"


# trace: FR-045, SCR-103, CMP-001, IF-028, SEQ-010
@pytest.mark.django_db
def test_admin_cancel_screen(client, clock, operator, buyer, catalog_data):
    order = place_order_for(buyer, catalog_data["mug_blue"], 2)
    set_status(order.order_id, "paid")
    url = f"/admin/orders/{order.order_id}/"
    page = client.get(url).content.decode()
    expected = f"注文 {order.order_number} をキャンセルし、在庫を戻します。よろしいですか？"
    assert expected + "返金は本システム外で5営業日以内に行ってください。" in page
    done = client.post(url + "cancel", {"submission_token": form_token(client, url)}, follow=True)
    assert "注文をキャンセルしました。在庫を戻しました。" in messages_of(done)
    again = client.post(url + "cancel", {"submission_token": form_token(client, url)}, follow=True)
    assert "この注文はキャンセルできません（現在の状態：キャンセル済）。" in messages_of(again)


# trace: FR-040, FR-041, SCR-101, SCR-102, CMP-001, IF-028
@pytest.mark.django_db
def test_admin_screens_reject_buyers_and_visitors(client, clock, buyer):
    for path in ("/admin/skus/", "/admin/orders/", "/admin/orders/1/"):
        assert client.get(path)["Location"].startswith("/login/?next=")
    web_login(client, buyer, clock.now())
    for path in ("/admin/skus/", "/admin/orders/"):
        assert client.get(path).status_code == 403
