# trace: NFR-SC-05, NFR-SC-19, NFR-US-10, IF-028, CMP-001, CMP-015, SEQ-015, EC-027, EC-029
"""GAP_FILL（結合試験 round 7 で追加）：送信トークンのセッション束縛と、
ログイン状態の喪失時に発行する Cookie の保護属性。

追加理由：独立 Security Review（ARCHITECTURE scope）の SR-ARC-DAST-002 と OBS-ARC-11。
動的診断はトークン中継が正規の形式の値を最新値へ置き換えるため、他のセッションの送信トークン・
形式不正の送信トークンの拒否は機能試験で確認する（DES-010 動的診断の実施方式「トークン検証そのものの確認と残余」）。
期待値は要件・設計から導く。NFR-SC-05・EC-027：他サイトから送信させた更新要求は 403 の SCR-901 で、
データ変更・ログイン状態の開始なし。IF-028：更新 POST は CSRF トークンと送信トークンを必須とする。
SEQ-015：送信トークンはセッションに紐づけ、他のセッションのトークンは無効。
NFR-SC-19：ログイン状態を示す情報をスクリプトから参照できない。
EC-029：喪失時は未ログインの新しいセッションを発行し、ログインを要する画面は SCR-004 へ302。
製品の現在の挙動を正解と仮定しない。
"""

from __future__ import annotations

import pytest
from _helpers import DEFAULT_PASSWORD, csrf_of, new_client, screen_client_for, text_of


# trace: NFR-SC-05, NFR-US-10, IF-028, CMP-015, SEQ-015, EC-027
@pytest.mark.django_db
def test_submission_tokens_of_other_sessions_or_malformed_are_rejected(clock, buyer, other_buyer, catalog_data):
    # 検証する受入条件・関連設計: GAP_FILL（SR-ARC-DAST-002）, IF-028, CMP-015, SEQ-015, EC-027
    from accounts.models import User
    from cart.models import CartItem

    victim = screen_client_for(buyer)
    attacker = screen_client_for(other_buyer)
    detail = f"/products/{catalog_data['mug'].id}/"
    action = detail + "cart-items"
    data = {"sku_id": str(catalog_data["mug_blue"].id), "quantity": "1"}
    csrf, _own = csrf_of(victim, detail)
    _attacker_csrf, foreign = csrf_of(attacker, detail)
    rejected = (("other-session", foreign), ("short", "0" * 31), ("upper-case", "A" * 32), ("non-hex", "g" * 32),
                ("missing", None))
    for label, token in rejected:
        payload = dict(data, csrfmiddlewaretoken=csrf)
        if token is not None:
            payload["submission_token"] = token
        response = victim.post(action, payload)
        assert response.status_code == 403 and "権限" in text_of(response), label
        assert CartItem.objects.count() == 0, label
    # 正の対照：同じセッションで描画した送信トークン（CSRF も同じ）は受け付け、1回だけ反映する
    csrf, own = csrf_of(victim, detail)
    response = victim.post(action, dict(data, csrfmiddlewaretoken=csrf, submission_token=own))
    assert response.status_code == 302 and response["Location"] == detail
    assert CartItem.objects.filter(cart__buyer=buyer).count() == 1
    assert CartItem.objects.filter(cart__buyer=other_buyer).count() == 0
    # ログイン前の会員登録・ログイン（来訪者のセッション）も、他のセッションの送信トークンでは
    # 利用者の作成・ログイン状態の開始をしない
    visitor, other_visitor = new_client(), new_client()
    visitor_csrf, _ = csrf_of(visitor, "/register/")
    _, foreign_register = csrf_of(other_visitor, "/register/")
    response = visitor.post("/register/", {"email": "gap.token@example.com", "password": "Abcdefg1",
                                           "password_confirmation": "Abcdefg1", "name": "トークン 確認",
                                           "csrfmiddlewaretoken": visitor_csrf, "submission_token": foreign_register})
    assert response.status_code == 403 and "権限" in text_of(response)
    assert not User.objects.filter(email="gap.token@example.com").exists()
    visitor_csrf, _ = csrf_of(visitor, "/login/")
    _, foreign_login = csrf_of(other_visitor, "/login/")
    response = visitor.post("/login/", {"email": "buyer1@example.com", "password": DEFAULT_PASSWORD, "next": "",
                                        "csrfmiddlewaretoken": visitor_csrf, "submission_token": foreign_login})
    assert response.status_code == 403 and "権限" in text_of(response)
    assert visitor.get("/cart/").status_code == 302


# trace: NFR-SC-19, IF-028, CMP-001, EC-029
@pytest.mark.django_db
def test_cookie_issued_after_login_state_loss_keeps_protection_attributes(clock, buyer, admin, monkeypatch):
    # 検証する受入条件・関連設計: GAP_FILL（OBS-ARC-11）, IF-028（ログイン状態の喪失）, EC-029, DES-009
    from django.conf import settings
    from django.contrib.sessions.backends.db import SessionStore
    from django.contrib.sessions.models import Session

    original = SessionStore.save
    state = {"armed": False}

    def save_after_parallel_logout(self, must_create=False):
        if state["armed"] and not must_create:
            # 同じセッションの別要求によるログアウトの直後に応答時の保存が行われた状態（EC-029）
            state["armed"] = False
            Session.objects.filter(session_key=self.session_key).delete()
        return original(self, must_create)

    monkeypatch.setattr(SessionStore, "save", save_after_parallel_logout)
    for user, path in ((buyer, "/cart/"), (admin, "/admin/orders/")):
        client = screen_client_for(user)
        old_key = client.cookies["sessionid"].value
        state["armed"] = True
        response = client.get(path)
        assert state["armed"] is False, path
        assert response.status_code == 302 and response["Location"] == "/login/?next=" + path.replace("/", "%2F")
        issued = response.cookies["sessionid"]
        assert issued.value and issued.value != old_key, path
        assert issued["httponly"] is True and issued["samesite"] == "Lax" and issued["path"] == "/", path
        assert bool(issued["secure"]) == bool(settings.SESSION_COOKIE_SECURE), path
        follow = client.get(response["Location"])
        assert follow.status_code == 200 and "ログインが必要です" in text_of(follow), path
        assert client.get(path).status_code == 302, path
