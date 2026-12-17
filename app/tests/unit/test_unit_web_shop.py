# trace: FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032
# trace: FR-033, FR-034, NFR-LG-02, SCR-001, SCR-002, SCR-005, SCR-006, SCR-007, SCR-008, SCR-009, SCR-010, SCR-901
# trace: CMP-001, IF-028, SEQ-004, SEQ-005, SEQ-006, SEQ-007, SEQ-008, SEQ-009, SEQ-010
"""CMP-001 購入者向け画面（SCR-001〜SCR-010）の振る舞
い・表示文言・表示先の単体試験（試験クライアント・使い捨て試験用DB）。"""

from __future__ import annotations

from urllib.parse import quote

import pytest
from _helpers import (
    allow_cart_quantity_over_limit,
    at,
    form_token,
    make_coupon,
    make_product,
    make_sku,
    messages_of,
    place_order_for,
    put_in_cart,
    set_status,
    web_login,
)

from cart.models import Cart, CartItem
from core import testhooks
from orders.models import Order


# trace: FR-020, SCR-005, CMP-001
@pytest.fixture
def shopper(client, clock, buyer):
    return web_login(client, buyer, clock.now())


# trace: FR-011, FR-010, NFR-LG-02, SCR-001, CMP-001, IF-028, SEQ-004
@pytest.mark.django_db
def test_product_list_shows_categories_prices_and_stock(client, catalog_data):
    """SCR-001：商品分類一覧と検索結果。価格は税込主・税抜併記（総額表示）、在庫有無を表示する。"""

    html = client.get("/").content.decode()
    assert "キッチン" in html and "マグ" in html
    assert "1,650円（税込）／1,500円（税抜）" in html
    assert "Glass Jar" in html and "在庫切れ" in html
    assert "Hidden Pot" not in html and "Skuless" not in html


# trace: FR-011, SCR-001, CMP-001, IF-028, SEQ-004
@pytest.mark.django_db
def test_product_list_search_errors_and_empty_result(client, catalog_data):
    """E-011-01：検索条件の誤りは画面で通知し、入力値を保持する。0件は「該当する商品はありません。」。"""

    bad = client.get("/?sort=popular&page=0&keyword=" + "あ" * 51).content.decode()
    assert "検索条件に誤りがあります。条件を指定し直してください。" in bad
    assert "キーワードは50文字以内で入力してください。" in bad
    empty = client.get("/?keyword=" + quote("存在しない語")).content.decode()
    assert "該当する商品はありません。" in empty
    filtered = client.get(f"/?category_id={catalog_data['kitchen'].id}&sort=price_desc").content.decode()
    assert filtered.index("Cutting Board") < filtered.index("Stone Mug") < filtered.index("Glass Jar")


# trace: FR-011, SCR-001, CMP-001, IF-028, SEQ-004
@pytest.mark.django_db
def test_product_list_pager_keeps_conditions(client, catalog_data):
    for index in range(21):
        product = make_product(f"PG-{index:02d}", f"Pager {index:02d}", registered_at=at(2026, 1, 1, 0, index))
        make_sku(product, catalog_data["sup_a"], f"PG-{index:02d}", price=100)
    html = client.get("/?keyword=Pager&sort=name").content.decode()
    assert "page=2" in html and "keyword=Pager" in html and "sort=name" in html
    second = client.get("/?keyword=Pager&sort=name&page=2").content.decode()
    assert "Pager 20" in second and "Pager 00" not in second


# trace: FR-012, SCR-002, SCR-901, CMP-001, IF-028, SEQ-004
@pytest.mark.django_db
def test_product_detail_and_not_found(client, clock, admin, catalog_data):
    """SCR-002：商品詳細（規格・税込／税抜価格・在庫）。非公開・存在しない商品は SCR-901（対象なし 404）。"""

    page = client.get(f"/products/{catalog_data['mug'].id}/").content.decode()
    assert "Stone Mug" in page and "MUG-BL" in page and "1,650円（税込）／1,500円（税抜）" in page
    assert 'name="submission_token"' in page
    for target in (catalog_data["hidden"].id, "abc", "0"):
        missing = client.get(f"/products/{target}/")
        assert missing.status_code == 404 and "お探しのページ・データが見つかりません" in missing.content.decode()
    soldout = client.get(f"/products/{catalog_data['jar'].id}/").content.decode()
    assert "すべての規格が在庫切れ" in soldout
    web_login(client, admin, clock.now())
    admin_view = client.get(f"/products/{catalog_data['mug'].id}/").content.decode()
    assert "cart-form" not in admin_view


# trace: FR-012, SCR-901, CMP-001, IF-028
@pytest.mark.django_db
def test_product_detail_with_more_than_4300_digit_id_is_not_found(client):
    """CMN-18：解釈できない（桁数過多の）商品IDは SCR-901（対象なし 404）とし、500 にしない。"""

    response = client.get("/products/" + "9" * 4301 + "/")
    assert response.status_code == 404


# trace: FR-021, SCR-002, CMP-001, IF-028, SEQ-005
@pytest.mark.django_db
def test_add_to_cart_messages(client, clock, shopper, catalog_data):
    """SCR-002 カートに入れる：成功・数量の入力エラー・上限超過・在庫不足の文言（UI要件）と、商品詳細に留まること。"""

    url = f"/products/{catalog_data['mug'].id}/"

    def post(sku, quantity):
        token = form_token(client, url)
        return client.post(url + "cart-items", {"submission_token": token, "sku_id": sku, "quantity": quantity},
                           follow=True)

    ok = post(catalog_data["mug_blue"].id, "2")
    assert ok.redirect_chain[0][0] == url and "カートに追加しました（ブルー、2個）。" in messages_of(ok)
    assert "カート（2点）" in ok.content.decode()
    invalid = post(catalog_data["mug_blue"].id, "abc")
    assert "数量は1以上の整数で入力してください。" in invalid.content.decode()
    over = post(catalog_data["mug_blue"].id, "9")
    assert "同じ規格は1注文につき10個までです（現在のカート内数量：2個）。" in messages_of(over)
    stock = post(catalog_data["mug_white"].id, "4")
    assert "在庫が不足しています（現在の在庫数量：3個）。" in messages_of(stock)
    missing_sku = post("", "1")
    assert "在庫単位IDを指定してください。" in missing_sku.content.decode()
    hidden = post(catalog_data["pot"].id, "1")
    assert hidden.status_code == 404
    assert CartItem.objects.get(cart__buyer__email="buyer1@example.com").quantity == 2


# trace: FR-021, SCR-002, CMP-001, IF-028, SEQ-005
@pytest.mark.django_db
def test_add_to_cart_with_huge_quantity_is_limit_error_not_system_error(client, clock, shopper, catalog_data):
    """FR-021 手順7（QR-IMP-003）：4301桁の整数の数量は
    合算数量が10を超えるため上限超過の業務エラーとし、500 にしない。"""

    url = f"/products/{catalog_data['mug'].id}/"
    token = form_token(client, url)
    response = client.post(url + "cart-items", {"submission_token": token, "sku_id": catalog_data["mug_blue"].id,
                                                "quantity": "9" * 4301})
    assert response.status_code == 200
    assert "同じ規格は1注文につき10個までです（現在のカート内数量：0個）。" in messages_of(response)


# trace: FR-021, SCR-901, CMP-001, IF-028, SEQ-005
@pytest.mark.django_db
def test_add_to_cart_with_huge_sku_id_is_not_found_not_system_error(client, clock, shopper, catalog_data):
    """FR-021 手順4（QR-IMP-003）：4301桁の在庫単位IDは該当する在庫単位がなく対象なし（SCR-901 404）とする。"""

    url = f"/products/{catalog_data['mug'].id}/"
    token = form_token(client, url)
    response = client.post(url + "cart-items", {"submission_token": token, "sku_id": "9" * 4301, "quantity": "1"})
    assert response.status_code == 404


# trace: FR-020, FR-026, SCR-005, CMP-001, IF-028, SEQ-005
@pytest.mark.django_db
def test_cart_screen_amounts_and_empty_message(client, clock, shopper, buyer, catalog_data):
    """SCR-005：0件は「カートに商品がありません。」。金額内訳6項目と明細（税抜）を表示する。"""

    assert "カートに商品がありません。" in client.get("/cart/").content.decode()
    put_in_cart(buyer, catalog_data["board_l"], 1)
    html = client.get("/cart/").content.decode()
    for label in ("小計", "割引額", "割引後小計", "送料", "消費税額", "合計"):
        assert label in html
    assert "3,200円" in html and "500円" in html and "4,070円" in html


# trace: FR-022, SCR-005, CMP-001, IF-028, SEQ-005
@pytest.mark.django_db
def test_cart_quantity_change_screen(client, clock, shopper, buyer, catalog_data):
    """SCR-005 数量を変更（FR-022）：成功・入力エラー・在庫不足・上限超過の文言を表示し、カートに留まる。"""

    item = put_in_cart(buyer, catalog_data["mug_white"], 1).items.get()

    def post(data):
        return client.post(f"/cart/items/{item.id}/quantity",
                           {"submission_token": form_token(client, "/cart/"), **data}, follow=True)

    changed = post({"quantity": "3"})
    assert changed.status_code == 200 and "数量を変更しました。" in messages_of(changed)
    invalid = post({"quantity": "0"})
    assert "数量は1以上の整数で入力してください。" in invalid.content.decode()
    stock = post({"quantity": "4"})
    assert "在庫が不足しています（現在の在庫数量：3個）。" in messages_of(stock)
    limit = post({"quantity": "11"})
    assert "同じ規格は1注文につき10個までです（現在のカート内数量：3個）。" in messages_of(limit)
    assert CartItem.objects.get(pk=item.pk).quantity == 3


# trace: FR-022, SCR-005, CMP-001, IF-028, SEQ-005
@pytest.mark.django_db
def test_cart_quantity_change_to_huge_quantity_is_limit_error_not_system_error(client, clock, shopper, buyer,
                                                                                catalog_data):
    """FR-022 手順5・E-022-05／SCR-005-OP01（SR-IMPL-10）：4301桁の整数の数量への変更は、変更後の数量が10を
    超えるため上限超過の業務エラーの文言を表示してカートに留まり、明細の数量を変更しない（500 にしない）。"""

    item = put_in_cart(buyer, catalog_data["mug_white"], 1).items.get()
    response = client.post(f"/cart/items/{item.id}/quantity",
                           {"submission_token": form_token(client, "/cart/"), "quantity": "9" * 4301}, follow=True)
    assert response.status_code == 200
    assert "同じ規格は1注文につき10個までです（現在のカート内数量：1個）。" in messages_of(response)
    assert CartItem.objects.get(pk=item.pk).quantity == 1


# trace: FR-023, SCR-005, CMP-001, IF-028, SEQ-005
@pytest.mark.django_db
def test_cart_item_delete_screen(client, clock, shopper, buyer, catalog_data):
    """SCR-005 削除（FR-023）：削除してカートに留まり「カートから削除しました。」。削除済み明細は SCR-901（404）。"""

    item = put_in_cart(buyer, catalog_data["mug_white"], 1).items.get()
    deleted = client.post(f"/cart/items/{item.id}/delete", {"submission_token": form_token(client, "/cart/")},
                          follow=True)
    assert deleted.status_code == 200 and "カートから削除しました。" in messages_of(deleted)
    assert not CartItem.objects.filter(pk=item.pk).exists()
    gone = client.post(f"/cart/items/{item.id}/delete", {"submission_token": form_token(client, "/cart/")})
    assert gone.status_code == 404


# trace: FR-024, FR-025, SCR-005, CMP-001, IF-028, SEQ-006
@pytest.mark.django_db
def test_coupon_screen_messages(client, clock, shopper, buyer, catalog_data):
    """SCR-005-OP03：クーポンの業務エラー文言（存在しない・期間前・期間終了・最低購入金額・適用中）と適用・解除。"""

    make_coupon("SOON", valid_from=at(2027, 5, 1), valid_to=at(2027, 5, 31, 23, 59, 59))
    make_coupon("ENDED", valid_from=at(2027, 1, 1), valid_to=at(2027, 3, 31, 23, 59, 59))
    make_coupon("BIG", minimum=5000)
    make_coupon("OK100", value=100)

    def apply(code):
        return client.post("/cart/coupon", {"submission_token": form_token(client, "/cart/"), "coupon_code": code},
                           follow=True)

    assert "カートに商品がないため、クーポンを適用できません。" in messages_of(apply("OK100"))
    put_in_cart(buyer, catalog_data["mug_blue"], 1)
    assert "入力したクーポンコードは存在しません。" in messages_of(apply("NONE"))
    assert ("このクーポンは有効期間の開始前です（有効期間：2027/05/01 00:00〜2027/05/31 23:59）。"
            in messages_of(apply("SOON")))
    assert "このクーポンは有効期間が終了しています" in messages_of(apply("ENDED"))[0]
    assert ("小計が最低購入金額に達していません（最低購入金額：5,000円、現在の小計：1,500円）。"
            in messages_of(apply("BIG")))
    invalid = apply("bad code!")
    assert "クーポンコードは英字・数字・ハイフンの20文字以内で入力してください。" in invalid.content.decode()
    assert "クーポンを適用しました。" in messages_of(apply("ok100"))
    assert "適用中のクーポン：OK100" in messages_of(apply("BIG"))[0]
    removed = client.post("/cart/coupon/delete", {"submission_token": form_token(client, "/cart/")}, follow=True)
    assert "クーポンを解除しました。" in messages_of(removed)
    assert Cart.objects.get(buyer=buyer, status="active").coupon_id is None


# trace: FR-030, SCR-006, SCR-007, CMP-001, IF-028, SEQ-007
@pytest.mark.django_db
def test_checkout_flow(client, clock, shopper, buyer, catalog_data):
    """SCR-006：受取人氏名の初期値は氏名、確認文言に合計。確定後は SCR-007（注文番号・合計）へ遷移する。"""

    empty = client.get("/checkout/", follow=True)
    assert empty.redirect_chain[0][0] == "/cart/" and "カートに商品がありません。" in messages_of(empty)
    put_in_cart(buyer, catalog_data["board_l"], 2)
    page = client.get("/checkout/").content.decode()
    assert 'value="購入 一郎"' in page and "合計（税込）7,040円で注文を確定します。よろしいですか？" in page
    fields = {"recipient_name": "受取 花子", "postal_code": "1234567", "prefecture_code": "13",
              "address1": "架空1-1", "address2": "", "phone_number": "0312345678"}
    invalid = client.post("/checkout/", {"submission_token": form_token(client, "/checkout/"),
                                         **dict(fields, postal_code="12-34")})
    assert "郵便番号は「1234567」または「123-4567」の形式で入力してください。" in invalid.content.decode()
    assert 'value="受取 花子"' in invalid.content.decode()
    done = client.post("/checkout/", {"submission_token": form_token(client, "/checkout/"), **fields}, follow=True)
    order = Order.objects.get(buyer=buyer)
    assert done.redirect_chain[0][0] == f"/orders/{order.id}/complete/"
    assert order.order_number in done.content.decode() and "7,040円" in done.content.decode()
    assert "カート（0点）" in done.content.decode()
    after = client.post("/checkout/", {"submission_token": form_token(client, "/cart/"), **fields}, follow=True)
    assert after.redirect_chain[0][0] == "/cart/"


# trace: FR-030, SCR-006, CMP-001, IF-028, SEQ-007
@pytest.mark.django_db
def test_checkout_business_error_messages(client, clock, shopper, buyer, catalog_data):
    """SCR-006-OP01：在庫不足は不足する全在庫単位、非公開・クーポン期間・最低購入金額は理由と操作を表示する。"""

    from catalog.models import Product, Sku

    fields = {"recipient_name": "受取", "postal_code": "1234567", "prefecture_code": "13", "address1": "a",
              "phone_number": "0312345678"}
    put_in_cart(buyer, catalog_data["mug_white"], 3)
    Sku.objects.filter(pk=catalog_data["mug_white"].pk).update(stock_quantity=2)
    out = client.post("/checkout/", {"submission_token": form_token(client, "/checkout/"), **fields})
    html = out.content.decode()
    assert "在庫が不足している商品があります。カートで数量を変更してください。" in html
    assert "MUG-WH：現在の在庫数量 2個" in html and 'value="受取"' in html
    Product.objects.filter(pk=catalog_data["mug"].pk).update(is_published=False)
    hidden = client.post("/checkout/", {"submission_token": form_token(client, "/checkout/"), **fields})
    assert "販売を終了した商品がカートに含まれています。カートから削除してください。" in hidden.content.decode()
    assert "Stone Mug（ホワイト）" in hidden.content.decode()
    Product.objects.filter(pk=catalog_data["mug"].pk).update(is_published=True)
    Sku.objects.filter(pk=catalog_data["mug_white"].pk).update(stock_quantity=3)
    coupon = make_coupon("ENDS", valid_to=at(2027, 4, 15, 9, 59, 59), minimum=0)
    Cart.objects.filter(buyer=buyer, status="active").update(coupon=coupon)
    expired = client.post("/checkout/", {"submission_token": form_token(client, "/checkout/"), **fields})
    period = "（有効期間：2027/01/01 00:00〜2027/04/15 09:59）"
    assert f"適用中のクーポンは利用できません{period}。" in expired.content.decode()
    big = make_coupon("BIG2", minimum=9000)
    Cart.objects.filter(buyer=buyer, status="active").update(coupon=big)
    minimum = client.post("/checkout/", {"submission_token": form_token(client, "/checkout/"), **fields})
    assert "最低購入金額：9,000円、現在の小計：4,500円" in minimum.content.decode()


# trace: FR-031, SCR-008, SCR-010, CMP-001, IF-028, SEQ-008
@pytest.mark.django_db
def test_payment_screen(client, clock, shopper, buyer, catalog_data):
    """SCR-008：否認・連携エラーは本画面に理由、承認は SCR-010 へ遷移し「支払が完了しました。」。"""

    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    url = f"/orders/{order.order_id}/payment/"
    assert order.order_number in client.get(url).content.decode()

    def pay(instruction):
        return client.post(url, {"submission_token": form_token(client, url), "mock_instruction": instruction},
                           follow=True)

    declined = pay("decline")
    assert "決済が承認されませんでした。お支払いは完了していません。再度お支払いください。" in messages_of(declined)
    testhooks.set_payment_fault("connection_error")
    failed = pay("approve")
    assert "決済サービスとの通信でエラーが発生しました。お支払いは完了していません。" in messages_of(failed)[0]
    testhooks.reset()
    invalid = pay("other")
    assert "模擬決済の結果を選択してください。" in invalid.content.decode()
    done = pay("approve")
    assert done.redirect_chain[0][0] == f"/orders/{order.order_id}/" and "支払が完了しました。" in messages_of(done)
    again = client.get(url, follow=True)
    assert "この注文は支払できません（現在の状態：支払済）。" in messages_of(again)


# trace: FR-031, SCR-010, CMP-001, IF-028, SEQ-008
@pytest.mark.django_db
def test_payment_post_after_status_change_redirects_to_detail(client, clock, shopper, buyer, catalog_data):
    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    url = f"/orders/{order.order_id}/payment/"
    token = form_token(client, url)
    set_status(order.order_id, "cancelled")
    response = client.post(url, {"submission_token": token, "mock_instruction": "approve"}, follow=True)
    assert response.redirect_chain[0][0] == f"/orders/{order.order_id}/"
    assert "この注文は支払できません（現在の状態：キャンセル済）。" in messages_of(response)


# trace: FR-032, FR-033, FR-034, SCR-009, SCR-010, CMP-001, IF-028, SEQ-009, SEQ-010
@pytest.mark.django_db
def test_order_history_detail_and_cancel(client, clock, shopper, buyer, other_buyer, catalog_data):
    """SCR-009／SCR-010：履歴一覧・詳細（決済記録は表示しない）とキャンセル（支払済は返金の案内を併記）。"""

    assert "注文履歴はありません。" in client.get("/orders/").content.decode()
    order = place_order_for(buyer, catalog_data["mug_blue"], 1)
    paid = place_order_for(buyer, catalog_data["mug_white"], 1)
    set_status(paid.order_id, "paid")
    listing = client.get("/orders/").content.decode()
    assert order.order_number in listing and paid.order_number in listing and "支払済" in listing
    assert "ページ：" in client.get("/orders/?page=x").content.decode()
    detail = client.get(f"/orders/{paid.order_id}/").content.decode()
    assert f"注文 {paid.order_number} をキャンセルします。よろしいですか？返金は当社が5営業日以内に行います。" in detail
    assert "123-4567" in detail and "決済記録" not in detail
    url = f"/orders/{paid.order_id}/"
    cancelled = client.post(url + "cancel", {"submission_token": form_token(client, url)}, follow=True)
    assert "注文をキャンセルしました。返金は当社が5営業日以内に行います。" in messages_of(cancelled)
    again = client.post(url + "cancel", {"submission_token": form_token(client, url)}, follow=True)
    assert "この注文はキャンセルできません（現在の状態：キャンセル済）。" in messages_of(again)
    created_url = f"/orders/{order.order_id}/"
    plain = client.post(created_url + "cancel", {"submission_token": form_token(client, created_url)}, follow=True)
    assert "注文をキャンセルしました。" in messages_of(plain)
    theirs = place_order_for(other_buyer, catalog_data["note_grid"], 1)
    assert client.get(f"/orders/{theirs.order_id}/").status_code == 404
    assert client.get(f"/orders/{theirs.order_id}/complete/").status_code == 404


# trace: FR-030, SCR-006, CMP-001, IF-028, SEQ-007
@pytest.mark.django_db
def test_checkout_quantity_limit_message_keeps_inputs(client, clock, shopper, buyer, catalog_data):
    """SCR-006-OP01 数量上限超過・FR-030 E-030-06（QR-UT-001）：「同じ規格は1注文につき10個までです（対象：
    商品名（規格名）、カート内数量：n個）。カートで数量を変更してください。」を表示して本画面に留まり、入力した配送先を
    保持する。注文は作成されず在庫・カートは変更されない。数量11の明細は試験トランザクション内でだけ数量の検査制約を
    外して準備する。"""

    from catalog.models import Sku

    allow_cart_quantity_over_limit()
    put_in_cart(buyer, catalog_data["note_grid"], 2, added_at=at(2027, 4, 1))
    put_in_cart(buyer, catalog_data["mug_blue"], 11, added_at=at(2027, 4, 2))
    fields = {"recipient_name": "受取 花子", "postal_code": "1234567", "prefecture_code": "13",
              "address1": "架空1-1", "address2": "", "phone_number": "0312345678"}
    response = client.post("/checkout/", {"submission_token": form_token(client, "/checkout/"), **fields})
    html = response.content.decode()
    assert response.status_code == 200
    assert ("同じ規格は1注文につき10個までです（対象：Stone Mug（ブルー）、カート内数量：11個）。"
            "カートで数量を変更してください。") in html
    assert 'value="受取 花子"' in html and 'value="架空1-1"' in html and 'value="0312345678"' in html
    assert not Order.objects.exists()
    quantities = CartItem.objects.filter(cart__buyer=buyer, cart__status="active").values_list("quantity", flat=True)
    assert sorted(quantities) == [2, 11]
    assert Sku.objects.get(pk=catalog_data["mug_blue"].pk).stock_quantity == 20
