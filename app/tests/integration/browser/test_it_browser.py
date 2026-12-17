# trace: FR-001, FR-002, FR-003, FR-011, FR-021, FR-022, FR-023, FR-024, FR-025, FR-030, FR-031, FR-034, FR-041
# trace: FR-043, FR-044, FR-045, NFR-LG-02, NFR-LG-08, NFR-SC-19, NFR-US-01, NFR-US-02, NFR-US-03, NFR-US-04
# trace: NFR-US-05, NFR-US-06, NFR-US-07, NFR-US-08, NFR-US-09, NFR-US-10, AC-UC-002-021, AC-UC-006-026, AC-UC-006-027
# trace: AC-UC-009-004, AC-UC-011-011, AC-UC-012-003, DES-010, CMP-001, CMP-015, IF-028, EC-028
"""実ブラウザ（Chrome・Edge、Windows 11）による結合試験。

全画面の表示・操作・キーボード操作・確認ダイアログ・アクセシビリティを検証する。
"""

from __future__ import annotations

import re
import sys

import pytest
from _helpers import DEFAULT_PASSWORD, api_for, make_coupon, make_user, place_order, stock_of

LAYOUT_JS = """() => {
  const de = document.documentElement;
  const visible = [...document.querySelectorAll('a,button,input,select,textarea,label')].filter(e => {
    const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
  });
  const rects = visible.map(e => [e, e.getBoundingClientRect()]);
  const outside = rects.filter(([e, r]) => r.left < -0.5 || r.right > de.clientWidth + 0.5)
    .map(([e]) => e.outerHTML.slice(0, 80));
  const overlaps = [];
  for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
    const [a, ra] = rects[i], [b, rb] = rects[j];
    if (a.contains(b) || b.contains(a)) continue;
    const w = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left);
    const h = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
    if (w > 1 && h > 1) overlaps.push(a.outerHTML.slice(0, 60) + ' / ' + b.outerHTML.slice(0, 60));
  }
  return {scrollWidth: de.scrollWidth, clientWidth: de.clientWidth, outside, overlaps};
}"""

A11Y_JS = """() => {
  const problems = [];
  if (document.documentElement.getAttribute('lang') !== 'ja') problems.push('lang');
  if (!document.title || !document.title.endsWith('｜MiniCommerce')) problems.push('title');
  if (document.querySelectorAll('h1').length !== 1) problems.push('h1');
  for (const e of document.querySelectorAll('input:not([type=hidden]),select,textarea')) {
    const labelled = (e.labels && e.labels.length > 0) || e.getAttribute('aria-label')
      || e.getAttribute('aria-labelledby');
    if (!labelled) problems.push('label:' + (e.name || e.id));
    for (const id of (e.getAttribute('aria-describedby') || '').split(/\\s+/).filter(Boolean))
      if (!document.getElementById(id)) problems.push('describedby:' + id);
  }
  for (const e of document.querySelectorAll('.field-error')) {
    if (!document.querySelector('[aria-describedby~="' + e.id + '"]')) problems.push('error-link:' + e.id);
  }
  for (const e of document.querySelectorAll('img')) if (!e.hasAttribute('alt')) problems.push('alt');
  for (const e of document.querySelectorAll('a,button'))
    if (!(e.textContent || '').trim() && !e.getAttribute('aria-label')) problems.push('name');
  return problems;
}"""

SCREENS = {
    "SCR-001": "商品一覧", "SCR-002": "商品詳細", "SCR-003": "会員登録", "SCR-004": "ログイン", "SCR-005": "カート",
    "SCR-006": "注文手続き（配送先入力・確認）", "SCR-007": "注文完了", "SCR-008": "支払（模擬決済）",
    "SCR-009": "注文履歴", "SCR-010": "注文詳細", "SCR-101": "在庫単位一覧（管理）", "SCR-102": "注文一覧（管理）",
    "SCR-103": "注文詳細（管理）", "SCR-901": "エラー",
}


# trace: NFR-US-01, DES-010
def _login(page, email, password=DEFAULT_PASSWORD):
    page.goto(page.mc_base + "/login/")
    page.fill("#login-email", email)
    page.fill("#login-password", password)
    page.click("button:has-text('ログイン')")
    page.wait_for_load_state()


# trace: NFR-US-02, DES-010
def _check_layout(page, where):
    result = page.evaluate(LAYOUT_JS)
    assert result["scrollWidth"] <= result["clientWidth"], (where, result["scrollWidth"], result["clientWidth"])
    assert result["outside"] == [], (where, result["outside"])
    assert result["overlaps"] == [], (where, result["overlaps"][:3])


# trace: NFR-US-01, DES-010
def _screen_paths(data):
    oid = data["order"]["order_id"]
    return {
        "anonymous": [("SCR-001", "/"), ("SCR-002", f"/products/{data['mug'].id}/"), ("SCR-003", "/register/"),
                      ("SCR-004", "/login/"), ("SCR-901", "/products/999999/")],
        "buyer": [("SCR-001", "/"), ("SCR-002", f"/products/{data['mug'].id}/"), ("SCR-005", "/cart/"),
                  ("SCR-006", "/checkout/"), ("SCR-007", f"/orders/{oid}/complete/"),
                  ("SCR-008", f"/orders/{oid}/payment/"), ("SCR-009", "/orders/"), ("SCR-010", f"/orders/{oid}/"),
                  ("SCR-901", "/admin/orders/")],
        "admin": [("SCR-101", "/admin/skus/"), ("SCR-102", "/admin/orders/"), ("SCR-103", f"/admin/orders/{oid}/"),
                  ("SCR-001", "/"), ("SCR-002", f"/products/{data['mug'].id}/"), ("SCR-901", "/cart/")],
    }


# trace: NFR-US-01, DES-010
@pytest.fixture
def shop(clock, catalog_data):
    buyer = make_user("browser.buyer@example.com", name="閲覧 購入者")
    admin = make_user("browser.admin@example.com", role="admin", name="閲覧 管理者")
    api = api_for(buyer)
    order = place_order(api, catalog_data["mug_blue"], 1)
    api.post("/api/cart/items", {"sku_id": catalog_data["board_l"].id, "quantity": 1})
    return {"buyer": buyer, "admin": admin, "order": order, "mug": catalog_data["mug"], "api": api,
            "catalog": catalog_data}


# trace: NFR-US-01, NFR-US-02, NFR-US-06, NFR-LG-02, NFR-SC-19, IF-028, CMP-001
@pytest.mark.django_db(transaction=True)
def test_all_screens_render_in_both_browsers_without_horizontal_scroll(browser, pages, shop):
    # 検証する受入条件・関連設計: AC-UC-002-021
    assert sys.platform == "win32" and sys.getwindowsversion().build >= 22000
    assert browser.mc_channel in ("chrome", "msedge") and browser.version
    seen = set()
    for role, paths in _screen_paths(shop).items():
        page = pages.new()
        if role != "anonymous":
            _login(page, shop[role].email)
        for screen_id, path in paths:
            response = page.goto(page.mc_base + path)
            assert response is not None and response.status in (200, 403, 404), (role, path, response.status)
            assert page.title() == SCREENS[screen_id] + "｜MiniCommerce", (role, path, page.title())
            assert "稼働確認用：決済・出荷は模擬です。" in page.inner_text(".verification-notice")
            _check_layout(page, (browser.mc_channel, role, path))
            if screen_id in ("SCR-001", "SCR-002", "SCR-005", "SCR-006", "SCR-010"):
                text = page.inner_text("main")
                assert re.search(r"[\d,]+円（税込）／[\d,]+円（税抜）", text), (role, path)
            if screen_id in ("SCR-005", "SCR-006", "SCR-007", "SCR-008", "SCR-010"):
                assert "消費税" in page.inner_text("main") or screen_id in ("SCR-007", "SCR-008")
            seen.add(screen_id)
        if role != "anonymous":
            cookies = page.evaluate("() => document.cookie")
            assert "sessionid" not in cookies and "csrftoken" not in cookies
            assert any(c["name"] == "sessionid" and c["httpOnly"] for c in page.context.cookies())
    assert seen == set(SCREENS) and pages.external == []


# trace: NFR-US-01, NFR-US-03, NFR-US-04, FR-001, FR-002, FR-011, FR-021, FR-022, FR-024, FR-025, IF-028, CMP-001
@pytest.mark.django_db(transaction=True)
def test_all_operations_with_pointer_in_both_browsers(browser, pages, clock, catalog_data):
    # 関連要件: FR-030, FR-031, FR-034, FR-041, FR-043, FR-044, FR-045, FR-003
    from orders.models import Order

    admin = make_user("ops.admin@example.com", role="admin", name="操作 管理者")
    make_coupon("BROWSER", value=200)
    page = pages.new()
    page.goto(page.mc_base + "/register/")
    page.fill("#register-email", "bad")
    page.fill("#register-password", "short")
    page.fill("#register-password-confirmation", "x")
    page.click("button:has-text('登録する')")
    assert page.locator(".field-error").count() == 4
    for field in ("register-email", "register-password", "register-password-confirmation", "register-name"):
        assert page.locator(f"#{field}").get_attribute("aria-describedby").find(f"{field}-error") >= 0
    assert page.input_value("#register-email") == "bad" and page.input_value("#register-password") == ""
    page.fill("#register-email", "jis.user@example.com")
    page.fill("#register-password", "Jis1Password")
    page.fill("#register-password-confirmation", "Jis1Password")
    page.fill("#register-name", "髙橋 𠮷子")
    page.click("button:has-text('登録する')")
    assert "会員登録が完了しました" in page.inner_text(".messages")
    page.fill("#login-email", "jis.user@example.com")
    page.fill("#login-password", "Jis1Password")
    page.click("button:has-text('ログイン')")
    assert "髙橋 𠮷子さん" in page.inner_text(".nav-user")
    page.fill("#header-keyword", "mug")
    page.click("form.keyword-search button")
    page.select_option("#sort", "price_desc")
    page.click("button:has-text('並べ替え')")
    page.click("a:has-text('Stone Mug')")
    page.select_option("#cart-sku", str(catalog_data["mug_blue"].id))
    page.fill("#cart-quantity", "2")
    page.click("button:has-text('カートに入れる')")
    assert "カートに追加しました" in page.inner_text(".messages")
    page.click("a:has-text('カート（2点）')")
    page.fill("input[name=quantity]", "3")
    page.click("button:has-text('数量を変更')")
    page.fill("#coupon-code", "browser")
    page.click("button:has-text('適用する')")
    page.click("button:has-text('解除する')")
    page.fill("#coupon-code", "BROWSER")
    page.click("button:has-text('適用する')")
    page.click("a:has-text('注文手続きへ進む')")
    page.fill("#recipient-name", "")
    page.fill("#postal-code", "12")
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("button:has-text('注文を確定する')")
    assert page.locator(".field-error").count() == 5 and page.input_value("#postal-code") == "12"
    for field in ("recipient-name", "postal-code", "prefecture-code", "address1", "phone-number"):
        assert f"{field}-error" in (page.locator(f"#{field}").get_attribute("aria-describedby") or "")
    page.fill("#recipient-name", "𩸽野 髙子")
    page.fill("#postal-code", "123-4567")
    page.select_option("#prefecture-code", "14")
    page.fill("#address1", "横浜市𠀋町1-1")
    page.fill("#phone-number", "045-123-4567")
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("button:has-text('注文を確定する')")
    assert "ご注文を受け付けました。" in page.inner_text("main")
    page.click("a:has-text('支払へ進む')")
    page.check("#mock-decline")
    page.click("button:has-text('支払う')")
    assert "決済が承認されませんでした" in page.inner_text(".messages")
    page.check("#mock-approve")
    page.click("button:has-text('支払う')")
    assert "支払が完了しました。" in page.inner_text(".messages")
    detail = page.inner_text("main")
    assert "𩸽野 髙子" in detail and "横浜市𠀋町1-1" in detail
    order = Order.objects.get(buyer__email="jis.user@example.com")
    page.click("a:has-text('注文履歴へ戻る')")
    assert order.order_number in page.inner_text("main")
    page.click("button:has-text('ログアウト')")
    assert "ログアウトしました。" in page.inner_text(".messages")
    staff = pages.new()
    _login(staff, admin.email)
    staff.goto(staff.mc_base + "/admin/skus/")
    staff.fill("#sku-query", "mug")
    staff.click("button:has-text('検索')")
    assert "MUG-BL" in staff.inner_text("main") and "NOTE-GR" not in staff.inner_text("main")
    staff.goto(staff.mc_base + "/admin/orders/")
    staff.check("#status-paid")
    staff.click("button:has-text('検索')")
    staff.click(f"a:has-text('{order.order_number}')")
    staff.fill("#tracking-number", "TRK-1")
    staff.once("dialog", lambda dialog: dialog.accept())
    staff.click("button:has-text('出荷登録')")
    staff.once("dialog", lambda dialog: dialog.accept())
    staff.click("button:has-text('配達完了登録')")
    assert "配達完了" in staff.inner_text("main")
    order.refresh_from_db()
    assert order.status == "delivered" and order.tracking_number == "TRK-1"
    second = place_order(api_for(make_user("cancel.me@example.com")), catalog_data["note_grid"], 1)
    staff.goto(staff.mc_base + f"/admin/orders/{second['order_id']}/")
    staff.once("dialog", lambda dialog: dialog.accept())
    staff.click("button:has-text('キャンセル')")
    assert Order.objects.get(pk=second["order_id"]).status == "cancelled" and pages.external == []


# trace: NFR-US-07, NFR-US-08, FR-001, FR-002, FR-021, FR-030, FR-031, FR-043, IF-028, CMP-001
@pytest.mark.django_db(transaction=True)
def test_keyboard_only_purchase_and_shipment_flows(browser, pages, clock, catalog_data):
    from orders.models import Order

    admin = make_user("kbd.admin@example.com", role="admin")
    page = pages.new()

    def tab_to(selector, limit=120, backwards=False):
        for _ in range(limit):
            if page.evaluate("s => document.activeElement && document.activeElement.matches(s)", selector):
                return
            page.keyboard.press("Shift+Tab" if backwards else "Tab")
        raise AssertionError("not reachable by keyboard: " + selector)

    def submit(key="Enter"):
        with page.expect_navigation():
            page.keyboard.press(key)

    def type_into(selector, text):
        tab_to(selector)
        page.keyboard.press("Control+A")
        page.keyboard.type(text)

    page.goto(page.mc_base + "/register/")
    type_into("#register-email", "kbd.user@example.com")
    type_into("#register-password", "Kbd1Password")
    type_into("#register-password-confirmation", "Kbd1Password")
    type_into("#register-name", "鍵盤 太郎")
    tab_to("form.form button[type=submit]")
    submit()
    page.wait_for_url("**/login/")
    type_into("#login-email", "kbd.user@example.com")
    type_into("#login-password", "Kbd1Password")
    tab_to("form.form button[type=submit]")
    submit()
    page.wait_for_url(page.mc_base + "/")
    screens = [page.title()]
    tab_to(f"a[href='/products/{catalog_data['mug'].id}/']")
    submit()
    page.wait_for_url("**/products/*/")
    screens.append(page.title())
    tab_to("#cart-quantity")
    page.keyboard.press("Control+A")
    page.keyboard.type("1")
    tab_to("form.cart-form button[type=submit]")
    submit()
    page.wait_for_url("**/products/*/")
    screens.append(page.title())
    tab_to("a[href='/cart/']", backwards=True)
    submit()
    page.wait_for_url("**/cart/")
    screens.append(page.title())
    tab_to("a[href='/checkout/']")
    submit()
    page.wait_for_url("**/checkout/")
    screens.append(page.title())
    type_into("#postal-code", "1234567")
    tab_to("#prefecture-code")
    for _ in range(13):
        page.keyboard.press("ArrowDown")
    type_into("#address1", "架空区1-1")
    type_into("#phone-number", "0312345678")
    page.once("dialog", lambda dialog: dialog.accept())
    tab_to("form.form button[type=submit]")
    submit()
    page.wait_for_url("**/complete/")
    screens.append(page.title())
    tab_to("a.button-link")
    submit()
    page.wait_for_url("**/payment/")
    screens.append(page.title())
    tab_to("#mock-approve")
    page.keyboard.press("Space")
    tab_to("form.form button[type=submit]")
    submit()
    page.wait_for_url(re.compile(r".*/orders/\d+/$"))
    screens.append(page.title())
    order = Order.objects.get(buyer__email="kbd.user@example.com")
    assert order.status == "paid" and order.shipping_address.prefecture_code == "13"
    distinct = [title for index, title in enumerate(screens) if index == 0 or screens[index - 1] != title]
    assert distinct == ["商品一覧｜MiniCommerce", "商品詳細｜MiniCommerce", "カート｜MiniCommerce",
                        "注文手続き（配送先入力・確認）｜MiniCommerce", "注文完了｜MiniCommerce",
                        "支払（模擬決済）｜MiniCommerce", "注文詳細｜MiniCommerce"]
    assert len(distinct) <= 7
    page = pages.new()
    page.goto(page.mc_base + "/login/")
    type_into("#login-email", admin.email)
    type_into("#login-password", DEFAULT_PASSWORD)
    tab_to("form.form button[type=submit]")
    submit()
    page.wait_for_url("**/admin/orders/")
    tab_to(f"a[href='/admin/orders/{order.id}/']")
    submit()
    page.wait_for_url(f"**/admin/orders/{order.id}/")
    type_into("#tracking-number", "KEY-1")
    page.once("dialog", lambda dialog: dialog.accept())
    tab_to("#tracking-number")
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.textContent.trim()") == "出荷登録"
    submit()
    order.refresh_from_db()
    assert order.status == "shipped" and order.tracking_number == "KEY-1" and pages.external == []


# trace: NFR-US-09, FR-023, FR-030, FR-034, FR-043, FR-044, FR-045, IF-028, CMP-001
@pytest.mark.django_db(transaction=True)
def test_irreversible_operations_require_confirmation(browser, pages, shop):
    # 検証する受入条件・関連設計: AC-UC-006-027, AC-UC-009-004, AC-UC-011-011, AC-UC-012-003
    from cart.models import CartItem
    from orders.models import Order, OrderStatusHistory

    catalog = shop["catalog"]
    buyer_page = pages.new()
    _login(buyer_page, shop["buyer"].email)
    posts = []
    buyer_page.on("request", lambda request: posts.append(request.url) if request.method == "POST" else None)

    def attempt(page, selector, expected, accept):
        messages = []

        def handle(dialog):
            messages.append((dialog.type, dialog.message))
            dialog.accept() if accept else dialog.dismiss()

        page.once("dialog", handle)
        before = len(posts)
        page.click(selector)
        page.wait_for_load_state()
        assert messages and messages[0][0] == "confirm" and all(part in messages[0][1] for part in expected), messages
        return len(posts) - before

    def state():
        return (list(Order.objects.order_by("id").values_list("status", flat=True)), OrderStatusHistory.objects.count(),
                CartItem.objects.count(), stock_of(catalog["mug_blue"]), stock_of(catalog["board_l"]))

    buyer_page.goto(buyer_page.mc_base + "/cart/")
    before = state()
    assert attempt(buyer_page, "button:has-text('削除')", ["Cutting Board", "削除"], False) == 0 and state() == before
    buyer_page.goto(buyer_page.mc_base + "/checkout/")
    buyer_page.fill("#postal-code", "1234567")
    buyer_page.select_option("#prefecture-code", "13")
    buyer_page.fill("#address1", "架空1")
    buyer_page.fill("#phone-number", "0312345678")
    assert attempt(buyer_page, "button:has-text('注文を確定する')", ["注文を確定"], False) == 0 and state() == before
    assert buyer_page.input_value("#postal-code") == "1234567"
    oid = shop["order"]["order_id"]
    number = shop["order"]["order_number"]
    buyer_page.goto(buyer_page.mc_base + f"/orders/{oid}/")
    assert attempt(buyer_page, "button:has-text('キャンセルする')", [number, "キャンセル"], False) == 0
    assert state() == before
    staff = pages.new()
    _login(staff, shop["admin"].email)
    posts_admin = []
    staff.on("request", lambda request: posts_admin.append(request.url) if request.method == "POST" else None)
    shop["api"].post(f"/api/orders/{oid}/payment")
    before = state()
    staff.goto(staff.mc_base + f"/admin/orders/{oid}/")
    for button, words in (("出荷登録", [number, "出荷"]), ("キャンセル", [number, "キャンセル"])):
        messages = []
        staff.once("dialog", lambda dialog, box=messages: (box.append(dialog.message), dialog.dismiss()))
        staff.click(f"button:has-text('{button}')")
        assert messages and all(word in messages[0] for word in words) and posts_admin == []
    assert state() == before
    staff.once("dialog", lambda dialog: dialog.accept())
    with staff.expect_navigation():
        staff.click("button:has-text('出荷登録')")
    messages = []
    staff.once("dialog", lambda dialog: (messages.append(dialog.message), dialog.dismiss()))
    staff.click("button:has-text('配達完了登録')")
    assert messages and number in messages[0] and Order.objects.get(pk=oid).status == "shipped"
    staff.once("dialog", lambda dialog: dialog.accept())
    with staff.expect_navigation():
        staff.click("button:has-text('配達完了登録')")
    assert Order.objects.get(pk=oid).status == "delivered"
    buyer_page.goto(buyer_page.mc_base + "/cart/")
    buyer_page.once("dialog", lambda dialog: dialog.accept())
    with buyer_page.expect_navigation():
        buyer_page.click("button:has-text('削除')")
    assert "カートから削除しました。" in buyer_page.inner_text("main")
    assert CartItem.objects.filter(cart__status="active").count() == 0 and pages.external == []


# trace: NFR-US-10, FR-030, FR-031, IF-028, CMP-015, EC-028
@pytest.mark.django_db(transaction=True)
def test_repeated_operation_until_completion_is_applied_once(browser, pages, clock, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-006-026
    from core import testhooks
    from orders.models import Order, PaymentRecord

    buyer = make_user("repeat@example.com")
    api_for(buyer).post("/api/cart/items", {"sku_id": catalog_data["mug_blue"].id, "quantity": 1})
    page = pages.new()
    _login(page, buyer.email)
    page.goto(page.mc_base + "/checkout/")
    page.fill("#postal-code", "1234567")
    page.select_option("#prefecture-code", "13")
    page.fill("#address1", "架空1")
    page.fill("#phone-number", "0312345678")
    page.on("dialog", lambda dialog: dialog.accept())
    page.focus("button:has-text('注文を確定する')")
    for _ in range(3):
        page.keyboard.press("Enter")
    page.wait_for_url("**/complete/")
    assert Order.objects.filter(buyer=buyer).count() == 1 and stock_of(catalog_data["mug_blue"]) == 19
    order = Order.objects.get(buyer=buyer)
    page.goto(page.mc_base + f"/orders/{order.id}/payment/")
    testhooks.set_payment_fault(None, delay_seconds=1.0)
    page.focus("button:has-text('支払う')")
    for _ in range(3):
        page.keyboard.press("Enter")
    page.wait_for_url(f"**/orders/{order.id}/")
    assert PaymentRecord.objects.filter(order=order).count() == 1
    order.refresh_from_db()
    assert order.status == "paid" and pages.external == []


# trace: NFR-US-05, NFR-LG-08, NFR-US-07, IF-028, CMP-001
@pytest.mark.django_db(transaction=True)
def test_accessibility_level_a_checks_on_all_screens(browser, pages, shop):
    for role, paths in _screen_paths(shop).items():
        page = pages.new()
        if role != "anonymous":
            _login(page, shop[role].email)
        for screen_id, path in paths:
            page.goto(page.mc_base + path)
            assert page.evaluate(A11Y_JS) == [], (role, path)
            snapshot = page.locator("main").aria_snapshot()
            assert "heading" in snapshot, (role, path)
            if screen_id != "SCR-901":
                assert SCREENS[screen_id].split("（")[0] in snapshot, (role, path)
            focusable = page.evaluate("() => document.querySelectorAll('a[href],button:not([disabled]),"
                                      "input:not([type=hidden]):not([disabled]),select,textarea').length")
            visited = set()
            for _ in range(focusable + 2):
                page.keyboard.press("Tab")
                info = page.evaluate("""() => { const e = document.activeElement; const s = getComputedStyle(e);
                  return [e.outerHTML.slice(0, 100), s.outlineStyle !== 'none' || s.boxShadow !== 'none' ||
                  s.outlineWidth !== '0px']; }""")
                visited.add(info[0])
                if info[0].startswith(("<a", "<button", "<input", "<select", "<textarea")):
                    assert info[1], (path, info[0])
            assert len(visited) >= min(focusable, 2), (role, path)
    page = pages.new()
    page.goto(page.mc_base + "/register/")
    page.click("button:has-text('登録する')")
    assert page.evaluate(A11Y_JS) == []
    assert page.locator("[aria-invalid=true]").count() == page.locator(".field-error").count() == 4
    state_text = page.inner_text("main")
    assert "（必須）" in state_text and pages.external == []
