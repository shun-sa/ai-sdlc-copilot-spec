# trace: FR-001, FR-002, FR-003, FR-004, FR-011, FR-020, FR-021, NFR-SC-03, NFR-SC-05, NFR-SC-09, NFR-SC-10, NFR-US-10
# trace: SCR-003, SCR-004, SCR-901, CMP-001, CMP-004, CMP-015, IF-028, SEQ-001, SEQ-002, SEQ-003, EC-029
"""CMP-001 画面（会員登録・ログイン・ログアウト）、画面のアクセ
ス判定・無操作30分切断・二重送信ガード・SCR-901 の単体試験。"""

from __future__ import annotations

from datetime import timedelta
from unittest import mock
from urllib.parse import quote

import pytest
from _helpers import DEFAULT_PASSWORD, form_token, messages_of, web_login

from accounts.models import AuditLog, User
from cart.models import CartItem
from web import submission_guard
from web.models import FormSubmission

AUTH_MESSAGE = "ログインが必要です。ログインしていないか、30分間操作がなかったためログインが切れています。"


# trace: FR-001, SCR-003, CMP-001, IF-028, SEQ-001
@pytest.mark.django_db
def test_register_screen_success_goes_to_login_without_auto_login(client, clock):
    """SCR-003-OP01：登録後は SCR-004 へ遷移し完了メッセージを表示する（自動ログインしない）。"""

    page = client.get("/register/")
    assert page.status_code == 200 and "会員登録" in page.content.decode()
    token = form_token(client, "/register/")
    response = client.post("/register/", {"submission_token": token, "email": "screen@example.com",
                                          "password": "abc12345", "password_confirmation": "abc12345",
                                          "name": "画面 会員"}, follow=True)
    assert response.redirect_chain[-1][0] == "/login/"
    assert "会員登録が完了しました。ログインしてください。" in messages_of(response)
    assert User.objects.filter(email="screen@example.com", role="buyer").exists()
    assert "_auth_user_id" not in client.session


# trace: FR-001, SCR-003, CMP-001, IF-028, SEQ-001
@pytest.mark.django_db
def test_register_screen_errors_keep_inputs_except_passwords(client, clock, buyer):
    """E-001-01／02：入力エラーは全項目を表示し、入力値（パスワードを除く）を保持して再表示する。"""

    token = form_token(client, "/register/")
    response = client.post("/register/", {"submission_token": token, "email": "x", "password": "secretpw",
                                          "password_confirmation": "other", "name": "保持 氏名"})
    html = response.content.decode()
    assert response.status_code == 200
    assert "メールアドレスの形式で入力してください。" in html
    assert "パスワード（確認）がパスワードと一致しません。" in html
    assert 'value="保持 氏名"' in html and "secretpw" not in html
    token = form_token(client, "/register/")
    taken = client.post("/register/", {"submission_token": token, "email": "BUYER1@example.com",
                                       "password": "abc12345", "password_confirmation": "abc12345", "name": "n"})
    assert "このメールアドレスは既に登録されています。" in taken.content.decode()


# trace: FR-002, SCR-004, CMP-001, IF-028, SEQ-002
@pytest.mark.django_db
def test_login_screen_redirects_by_role_and_honors_safe_next(client, clock, buyer, admin):
    """FR-002 手順9：戻り先があればその画面、なければ購入者は SCR-001、管理者は SCR-102 へ遷移する。"""

    token = form_token(client, "/login/")
    response = client.post("/login/", {"submission_token": token, "email": "buyer1@example.com",
                                       "password": DEFAULT_PASSWORD})
    assert response.status_code == 302 and response["Location"] == "/"
    client.logout()
    token = form_token(client, "/login/?next=/orders/")
    response = client.post("/login/", {"submission_token": token, "email": "admin1@example.com",
                                       "password": DEFAULT_PASSWORD, "next": "/admin/orders/?status=paid"})
    assert response["Location"] == "/admin/orders/?status=paid"
    client.logout()
    token = form_token(client, "/login/")
    response = client.post("/login/", {"submission_token": token, "email": "admin1@example.com",
                                       "password": DEFAULT_PASSWORD})
    assert response["Location"] == "/admin/orders/"


# trace: FR-002, SCR-004, CMP-001, SEQ-002
@pytest.mark.parametrize(
    ("value", "safe"),
    [
        ("/cart/", True),
        ("/orders/12/", True),
        ("/?keyword=a", True),
        ("//evil.example.com/", False),
        ("/\\evil.example.com", False),
        ("https://evil.example.com/", False),
        ("/api/cart", False),
        ("/api", False),
        ("/logout/", False),
        ("/no/such/page/", False),
        ("/cart/\r\nX: y", False),
        (None, False),
    ],
    ids=["cart", "order-detail", "list-query", "scheme-relative", "backslash", "absolute-url", "api-path",
         "api-root", "logout", "unknown-path", "crlf", "none"],
)
def test_return_path_accepts_only_same_site_screens(value, safe):
    """戻り先（オープンリダイレクト防止）：同一サイト内の画面パスだけを採用する。"""

    from web.views.auth import safe_next

    assert safe_next(value) == (value if safe else None)


# trace: FR-002, SCR-004, CMP-001, IF-028, SEQ-002
@pytest.mark.django_db
def test_login_screen_errors(client, clock, buyer):
    token = form_token(client, "/login/")
    empty = client.post("/login/", {"submission_token": token, "email": " ", "password": ""})
    html = empty.content.decode()
    assert "メールアドレスを入力してください。" in html and "パスワードを入力してください。" in html
    token = form_token(client, "/login/")
    wrong = client.post("/login/", {"submission_token": token, "email": "buyer1@example.com", "password": "bad"})
    assert "メールアドレスまたはパスワードが正しくありません。" in wrong.content.decode()
    assert 'value="buyer1@example.com"' in wrong.content.decode()
    assert AuditLog.objects.filter(event_type="login_failure").count() == 1


# trace: FR-003, SCR-901, CMP-001, IF-028, SEQ-003
@pytest.mark.django_db
def test_logout_screen(client, clock, buyer):
    """UI-20：ログアウトすると SCR-001 へ遷移し「ログアウトしました。」を表示する。"""

    web_login(client, buyer, clock.now())
    token = form_token(client, "/")
    response = client.post("/logout/", {"submission_token": token}, follow=True)
    assert response.redirect_chain[0][0] == "/" and "ログアウトしました。" in messages_of(response)
    assert "_auth_user_id" not in client.session
    assert AuditLog.objects.filter(event_type="logout", user_id=buyer.id).count() == 1
    assert client.get("/logout/").status_code == 405
    anonymous = client.post("/logout/", {"submission_token": "0" * 32})
    assert anonymous.status_code == 302 and anonymous["Location"].startswith("/login/?next=")


# trace: FR-020, FR-004, NFR-SC-03, SCR-004, SCR-901, CMP-004, IF-028
@pytest.mark.django_db
def test_screen_access_control(client, clock, buyer, admin):
    """CMN-02／03：未ログインは SCR-004（戻り先付き）、区分違いは SCR-901（権限なし 403）。"""

    response = client.get("/cart/", follow=True)
    assert response.redirect_chain[0][0] == "/login/?next=" + quote("/cart/", safe="")
    assert AUTH_MESSAGE in messages_of(response)
    web_login(client, admin, clock.now())
    forbidden = client.get("/cart/")
    assert forbidden.status_code == 403 and "この画面・操作を利用する権限がありません" in forbidden.content.decode()
    client.logout()
    web_login(client, buyer, clock.now())
    assert client.get("/admin/skus/").status_code == 403
    page = client.get("/cart/")
    html = page.content.decode()
    assert page.status_code == 200 and "購入 一郎さん" in html and "カート（0点）" in html


# trace: NFR-SC-09, FR-020, SCR-004, CMP-001, IF-028
@pytest.mark.django_db
def test_idle_timeout_thirty_minutes_boundary(client, clock, buyer):
    """NFR-SC-09・CMN-10：最終操作から29分59秒は継続、30分経過で切断し SCR-004 へ（戻り先・切断メッセージ付き）。"""

    web_login(client, buyer, clock.now())
    clock.advance(minutes=29, seconds=59)
    assert client.get("/cart/").status_code == 200
    clock.advance(minutes=30)
    expired = client.get("/orders/", follow=True)
    assert expired.redirect_chain[0][0] == "/login/?next=" + quote("/orders/", safe="")
    assert AUTH_MESSAGE in messages_of(expired)
    assert "_auth_user_id" not in client.session
    public = client.get("/")
    assert public.status_code == 200


# trace: NFR-SC-09, FR-020, CMP-001, IF-028
@pytest.mark.django_db
def test_session_without_last_activity_is_disconnected(client, clock, buyer):
    client.force_login(buyer)
    assert client.get("/cart/").status_code == 302


# trace: NFR-US-10, FR-021, CMP-015, IF-028
@pytest.mark.django_db(transaction=True)
def test_duplicate_submission_is_applied_once(client, clock, buyer, catalog_data):
    """NFR-US-10・CMN-22：同じ送信トークンの再送は1回分だけ反映し、先行要求の結果画面へ誘導する。"""

    web_login(client, buyer, clock.now())
    url = f"/products/{catalog_data['mug'].id}/"
    token = form_token(client, url)
    data = {"submission_token": token, "sku_id": catalog_data["mug_blue"].id, "quantity": "2"}
    first = client.post(url + "cart-items", data)
    second = client.post(url + "cart-items", data, follow=True)
    assert first.status_code == 302 and second.redirect_chain[0][0] == url
    assert CartItem.objects.get(cart__buyer=buyer).quantity == 2
    assert "カートに追加しました（ブルー、2個）。" in messages_of(second)


# trace: NFR-US-10, NFR-SC-05, FR-021, SCR-901, CMP-015, IF-028
@pytest.mark.django_db
def test_invalid_or_foreign_submission_token_is_rejected(client, clock, buyer, other_buyer, catalog_data):
    """他のセッションのトークン・形式不正のトークンは受け付けず SCR-901（403）。"""

    from django.test import Client

    other = web_login(Client(), other_buyer, clock.now())
    foreign_token = form_token(other, f"/products/{catalog_data['mug'].id}/")
    web_login(client, buyer, clock.now())
    url = f"/products/{catalog_data['mug'].id}/cart-items"
    for token in (foreign_token, "zz", ""):
        response = client.post(url, {"submission_token": token, "sku_id": catalog_data["mug_blue"].id,
                                     "quantity": "1"})
        assert response.status_code == 403
    assert not CartItem.objects.exists()


# trace: NFR-US-10, FR-021, SCR-901, CMP-015, IF-028
@pytest.mark.django_db(transaction=True)
def test_guard_wait_timeout_and_vanished_token(client, clock, buyer, catalog_data, settings):
    """処理中の重複要求が待機上限を超えたら SCR-901（500）。待
    機中にトークンが消えた（--reset）場合はログイン状態の喪失。"""

    web_login(client, buyer, clock.now())
    url = f"/products/{catalog_data['mug'].id}/cart-items"
    token = form_token(client, f"/products/{catalog_data['mug'].id}/")
    FormSubmission.objects.create(token=token, owner_key="x", status="PROCESSING", created_at=clock.now())
    settings.SUBMISSION_WAIT_SECONDS = 0
    timeout = client.post(url, {"submission_token": token, "sku_id": catalog_data["mug_blue"].id, "quantity": "1"})
    assert timeout.status_code == 500 and "システムエラーが発生しました" in timeout.content.decode()
    with mock.patch.object(submission_guard, "begin", side_effect=submission_guard.Vanished()):
        vanished = client.post(url, {"submission_token": token, "sku_id": 1, "quantity": "1"})
    assert vanished.status_code == 302 and vanished["Location"].startswith("/login/?next=")
    assert "_auth_user_id" not in client.session


# trace: NFR-US-10, CMP-015
@pytest.mark.django_db(transaction=True)
def test_guard_records_result_and_expires_old_tokens(client, clock, rf):
    from django.contrib.sessions.backends.db import SessionStore

    old = FormSubmission.objects.create(token="f" * 32, owner_key="o", status="DONE",
                                        created_at=clock.now() - timedelta(hours=24, seconds=1))
    request = rf.get("/")
    request.session = SessionStore()
    token = submission_guard.issue(request)
    assert not FormSubmission.objects.filter(pk=old.pk).exists()
    assert submission_guard.begin(request, token) is None
    submission_guard.complete(token, "/done/", "success", "完了")
    previous = submission_guard.begin(request, token)
    assert previous == submission_guard.Previous("/done/", "success", "完了")


# trace: NFR-SC-10, SCR-901, CMP-001, IF-028
@pytest.mark.django_db
def test_error_pages_do_not_expose_internals(client, rf):
    """NFR-SC-10：SCR-901 は利用者向けの文言だけを表示する（404・403・500・CSRF 失敗）。/api は JSON。"""

    from django.contrib.auth.models import AnonymousUser
    from django.contrib.sessions.backends.db import SessionStore

    from web.views import csrf_failure, handler403, handler404, handler500

    missing = client.get("/no/such/page/")
    assert missing.status_code == 404 and "お探しのページ・データが見つかりません" in missing.content.decode()
    request = rf.get("/x/")
    request.session = SessionStore()
    request.user = AnonymousUser()
    assert handler403(request).status_code == 403
    assert csrf_failure(request, "CSRF token missing").status_code == 403
    assert "CSRF token missing" not in csrf_failure(request, "CSRF token missing").content.decode()
    error = handler500(request)
    assert error.status_code == 500 and "システムエラーが発生しました" in error.content.decode()
    api_request = rf.get("/api/x")
    assert handler404(api_request).status_code == 404 and handler403(api_request).status_code == 403
    assert handler500(api_request)["Content-Type"] == "application/json; charset=utf-8"


# trace: NFR-SC-05, SCR-004, CMP-001, IF-028
@pytest.mark.django_db
def test_csrf_is_enforced_for_screen_posts(clock):
    """NFR-SC-05：画面からの更新・ログインは他サイトから送信させた要求を受け付けない（CSRF 検証失敗は 403）。"""

    from django.test import Client

    strict = Client(enforce_csrf_checks=True)
    response = strict.post("/login/", {"email": "a@example.com", "password": "x"})
    assert response.status_code == 403


# trace: NFR-SC-05, FR-011, CMP-001, IF-028
@pytest.mark.django_db
def test_output_is_escaped(client, clock, catalog_data):
    """NFR-SC-05：画面に出力する値に含まれるスクリプトは実行されない（エスケープ）。"""

    response = client.get("/?keyword=" + quote("<script>alert(1)</script>"))
    html = response.content.decode()
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html


# trace: FR-003, NFR-SC-09, CMP-001, IF-028, EC-029
@pytest.mark.django_db
def test_lost_session_row_is_treated_as_logged_out(clock, buyer, rf):
    """EC-029：応答時の保存でセッション行が消えていた（--reset）場合は 400 にせず、ログイン要の操作は SCR-004 へ。"""

    from django.contrib.sessions.backends.db import SessionStore
    from django.contrib.sessions.models import Session
    from django.http import HttpResponse

    from web.middleware import LoginStateSessionMiddleware

    def prepared(path, operation, method="get"):
        store = SessionStore()
        store["_auth_user_id"] = str(buyer.pk)
        store.save()
        request = getattr(rf, method)(path)
        request.session = SessionStore(session_key=store.session_key)
        request.session["last_activity"] = 1
        request.mc_operation = operation
        request.mc_origin = "/cart/"
        Session.objects.filter(session_key=store.session_key).delete()
        return request

    middleware = LoginStateSessionMiddleware(lambda request: HttpResponse("ok"))
    secured = middleware.process_response(prepared("/orders/", "FR-032"), HttpResponse("view body"))
    assert secured.status_code == 302 and secured["Location"].startswith("/login/?next=%2Forders%2F")
    assert secured["Cache-Control"] == "no-store"
    posted = middleware.process_response(prepared("/cart/items/1/quantity", "FR-022", "post"), HttpResponse("x"))
    assert posted["Location"] == "/login/?next=%2Fcart%2F"
    public = middleware.process_response(prepared("/", "FR-011"), HttpResponse("list"))
    assert public.status_code == 200 and public.content == b"list"


# trace: FR-001, FR-002, SCR-003, CMP-001
@pytest.mark.django_db
def test_auth_screens_reject_other_methods(client):
    assert client.put("/login/").status_code == 405
    assert client.delete("/register/").status_code == 405


# trace: FR-002, SCR-004, CMP-001, IF-028
@pytest.mark.django_db
def test_deleted_user_session_is_logged_out_on_screen(client, clock, buyer):
    """--reset 等で利用者が削除された（ログイン状態の利用者が存在しない）後の画面要求は認証エラーとして扱い、
    ログイン状態を破棄して SCR-004（ログイン）へ遷移する（公開画面は来訪者として表示する）。"""

    from core.errors import AuthenticationRequired

    web_login(client, buyer, clock.now())
    with mock.patch("orders.services.ensure_actor", side_effect=AuthenticationRequired()):
        response = client.get("/orders/")
    assert response.status_code == 302 and response["Location"].startswith("/login/?next=")
    assert "_auth_user_id" not in client.session
    web_login(client, buyer, clock.now())
    User.objects.filter(pk=buyer.pk).delete()
    assert client.get("/orders/")["Location"].startswith("/login/?next=")
    assert client.get("/").status_code == 200
