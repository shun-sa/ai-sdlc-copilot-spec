# trace: FR-001, FR-002, FR-003, FR-004, NFR-SC-01, NFR-SC-03, NFR-SC-08, NFR-SC-12, NFR-SC-15, NFR-SC-16, NFR-SC-18
# trace: NFR-SC-22, AC-UC-001-001, AC-UC-001-003, AC-UC-001-004, AC-UC-001-005, AC-UC-001-006, AC-UC-001-007
# trace: AC-UC-001-008, AC-UC-001-009, AC-UC-001-010, AC-UC-001-011, AC-UC-001-012, AC-UC-001-013, AC-UC-001-014
# trace: AC-UC-001-015, AC-UC-001-017, AC-UC-001-019, AC-UC-002-001, AC-UC-002-002, AC-UC-002-004, AC-UC-002-005
# trace: AC-UC-002-006, AC-UC-002-007, AC-UC-002-009, AC-UC-002-010, AC-UC-002-011, AC-UC-002-012, AC-UC-002-013
# trace: AC-UC-002-014, AC-UC-002-019, AC-UC-002-020, DES-010, CMP-003, CMP-004, CMP-012, CMP-014, IF-001, IF-002
# trace: IF-003, IF-004, IF-005, SEQ-001, SEQ-002, SEQ-003, EC-010, EC-011, EC-012
"""会員登録・ログイン・ログアウト・本人照会の Web API と DB（利用者・トークン・監査ログ）の結合試験。"""

from __future__ import annotations

import re
from datetime import timedelta

import pytest
from _helpers import DEFAULT_PASSWORD, anonymous_api, api_for, error_of, fields_of

REGISTER = "/api/auth/register"


# trace: FR-001, DES-010
def _register(api, **overrides):
    data = {"email": "new.user@example.com", "password": "Abcdefg1", "password_confirmation": "Abcdefg1",
            "name": "新規 太郎"}
    data.update(overrides)
    if "password" in overrides and "password_confirmation" not in overrides:
        data["password_confirmation"] = overrides["password"]
    return api.post(REGISTER, data)


# trace: FR-001, NFR-SC-15, IF-002, CMP-003, SEQ-001
@pytest.mark.django_db
def test_register_api_normalizes_and_creates_buyer_without_login(clock, admin):
    # 検証する受入条件・関連設計: AC-UC-001-001, AC-UC-001-003, AC-UC-001-014
    from accounts.models import ApiToken, User

    status, body = _register(anonymous_api(), email="  New.User@Example.COM ", name="  新規 太郎  ", role="admin")
    assert status == 201
    assert set(body) == {"user_id", "email", "name", "role", "registered_at"}
    assert body["email"] == "new.user@example.com" and body["name"] == "新規 太郎" and body["role"] == "buyer"
    assert body["registered_at"] == "2027-04-15T10:00:00+09:00"
    user = User.objects.get(pk=body["user_id"])
    assert (user.email, user.role) == ("new.user@example.com", "buyer")
    assert ApiToken.objects.filter(user=user).count() == 0 and "token" not in body
    # 購入者・管理者のログイン状態でも認証不要で登録できる（AC-UC-001-014）
    status, body = _register(api_for(admin), email="another@example.com")
    assert status == 201 and body["role"] == "buyer"


# trace: FR-001, IF-002, CMP-003, SEQ-001
@pytest.mark.django_db
def test_register_duplicate_normalized_email_and_validation_precedes_duplicate(clock):
    # 検証する受入条件・関連設計: AC-UC-001-004, AC-UC-001-013
    from accounts.models import User

    api = anonymous_api()
    assert _register(api, email="dup@example.com")[0] == 201
    status, body = _register(api, email=" DUP@example.com ")
    assert status == 409 and error_of(body) == "EMAIL_ALREADY_REGISTERED" and body["error"]["context"] == {}
    status, body = _register(api, email="DUP@example.com", password="short1")
    assert status == 400 and error_of(body) == "VALIDATION_ERROR" and fields_of(body) == ["password"]
    assert User.objects.filter(email="dup@example.com").count() == 1


# trace: FR-001, NFR-SC-16, IF-002
@pytest.mark.django_db
def test_register_password_rules_and_boundaries(clock):
    # 検証する受入条件・関連設計: AC-UC-001-005, AC-UC-001-006, AC-UC-001-007, AC-UC-001-008, AC-UC-001-009
    api = anonymous_api()
    email = "pw.rule@example.com"
    rejected = ["Abcdef1", "A1" * 32 + "b", "abcdefgh", "12345678", email, email.upper()]
    for index, password in enumerate(rejected):
        status, body = _register(api, email=email, password=password)
        assert status == 400 and fields_of(body) == ["password"], (index, body)
    status, body = _register(api, email="c@example.com", password="Abcdefg1", password_confirmation="Abcdefg2")
    assert status == 400 and fields_of(body) == ["password_confirmation"]
    assert _register(api, email="eight@example.com", password="Abcdefg1")[0] == 201
    assert _register(api, email="sixtyfour@example.com", password="A1" * 32)[0] == 201


# trace: FR-001, IF-002, CMP-003
@pytest.mark.django_db
def test_register_name_email_boundaries_and_all_fields_reported(clock):
    # 検証する受入条件・関連設計: AC-UC-001-010, AC-UC-001-011, AC-UC-001-012
    api = anonymous_api()
    assert _register(api, email="n50@example.com", name="名" * 50)[0] == 201
    status, body = _register(api, email="n51@example.com", name="名" * 51)
    assert status == 400 and fields_of(body) == ["name"]
    status, body = _register(api, email="n0@example.com", name="   ")
    assert status == 400 and fields_of(body) == ["name"]
    local = "a" * 64
    domain = ".".join(["b" * 63, "c" * 63, "d" * 58, "jp"])
    email254 = f"{local}@{domain}"
    assert len(email254) == 254
    assert _register(api, email=email254)[0] == 201
    status, body = _register(api, email="e" + email254)
    assert status == 400 and fields_of(body) == ["email"]
    status, body = _register(api, email="not-an-email")
    assert status == 400 and fields_of(body) == ["email"]
    status, body = api.post(REGISTER, {"email": "", "password": "", "password_confirmation": "x", "name": ""})
    assert status == 400 and set(fields_of(body)) == {"email", "password", "password_confirmation", "name"}


# trace: FR-001, FR-002, NFR-SC-01, IF-002, IF-003, CMP-003
@pytest.mark.django_db
def test_register_stores_salted_hash_and_keeps_password_whitespace(clock):
    # 検証する受入条件・関連設計: AC-UC-001-015, AC-UC-001-019
    from accounts.models import User

    api = anonymous_api()
    assert _register(api, email="hash1@example.com", password="Same1Password")[0] == 201
    assert _register(api, email="hash2@example.com", password="Same1Password")[0] == 201
    first, second = (User.objects.get(email=e).password for e in ("hash1@example.com", "hash2@example.com"))
    assert "Same1Password" not in first and "Same1Password" not in second and first != second
    assert _register(api, email="space@example.com", password=" Spaced1pw ")[0] == 201
    assert api.post("/api/auth/login", {"email": "space@example.com", "password": " Spaced1pw "})[0] == 200
    assert api.post("/api/auth/login", {"email": "space@example.com", "password": "Spaced1pw"})[0] == 401


# trace: FR-001, IF-002, EC-010, CMP-014
@pytest.mark.django_db(transaction=True)
def test_concurrent_registration_of_same_email_creates_one_user(clock, sdlc_test_support, close_connections):
    # 検証する受入条件・関連設計: AC-UC-001-017
    from accounts.models import User

    def attempt(email):
        return close_connections(lambda: _register(anonymous_api(), email=email)[0])

    emails = ["race@example.com", "RACE@example.com", " race@example.com", "Race@Example.com", "race@example.com"]
    results = [item["value"] for item in sdlc_test_support.parallel_start([attempt(e) for e in emails])]
    assert sorted(results) == [201, 409, 409, 409, 409]
    assert User.objects.filter(email="race@example.com").count() == 1


# trace: FR-002, FR-004, NFR-SC-08, NFR-SC-12, IF-003, IF-005, CMP-003, SEQ-002
@pytest.mark.django_db
def test_login_issues_token_and_me_returns_own_profile(clock, buyer, admin):
    # 検証する受入条件・関連設計: AC-UC-002-001, AC-UC-002-002, AC-UC-002-004, AC-UC-002-013
    from accounts.models import ApiToken

    api = anonymous_api()
    status, body = api.post("/api/auth/login", {"email": "  BUYER1@Example.com ", "password": DEFAULT_PASSWORD})
    assert status == 200
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", body["token"])
    assert body["expires_at"] == "2027-04-16T10:00:00+09:00"
    assert body["user"] == {"user_id": buyer.id, "email": "buyer1@example.com", "name": "購入 一郎", "role": "buyer"}
    assert ApiToken.objects.filter(user=buyer).count() == 1
    assert not ApiToken.objects.filter(token_digest=body["token"]).exists()
    api.token = body["token"]
    status, me = api.get("/api/auth/me")
    assert status == 200 and me == {"user_id": buyer.id, "email": "buyer1@example.com", "name": "購入 一郎",
                                     "role": "buyer", "registered_at": "2027-01-01T00:00:00+09:00"}
    status, body = api.post("/api/auth/login", {"email": "admin1@example.com", "password": DEFAULT_PASSWORD})
    assert status == 200 and body["user"]["role"] == "admin" and body["user"]["name"] == "管理 一郎"
    status, body = api.post("/api/auth/login", {"email": "buyer1@example.com", "password": DEFAULT_PASSWORD.upper()})
    assert status == 401 and error_of(body) == "INVALID_CREDENTIALS"


# trace: FR-002, NFR-SC-12, NFR-SC-22, IF-003, IF-004, CMP-012, SEQ-002, SEQ-003
@pytest.mark.django_db
def test_login_failures_are_indistinguishable_audited_and_never_lock(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-002-005, AC-UC-002-006, AC-UC-002-007, AC-UC-002-019
    from accounts.models import AuditLog

    api = anonymous_api()
    wrong = api.post("/api/auth/login", {"email": "buyer1@example.com", "password": "Wrong1Password"})
    unknown = api.post("/api/auth/login", {"email": "nobody@example.com", "password": "Wrong1Password"})
    assert wrong == unknown and wrong[0] == 401 and error_of(wrong[1]) == "INVALID_CREDENTIALS"
    assert wrong[1]["error"]["context"] == {} and wrong[1]["error"]["details"] == []
    status, body = api.post("/api/auth/login", {"email": "  ", "password": ""})
    assert status == 400 and set(fields_of(body)) == {"email", "password"}
    for _ in range(10):
        assert api.post("/api/auth/login", {"email": "buyer1@example.com", "password": "Wrong1Password"})[0] == 401
    body = api.login("buyer1@example.com")
    assert api.post("/api/auth/logout")[0] == 204
    rows = list(AuditLog.objects.order_by("id").values_list("event_type", "result", "user_id"))
    failures = [row for row in rows if row[0] == "login_failure"]
    assert len(failures) == 12 and all(row[1] == "failure" for row in failures)
    assert ("login_success", "success", buyer.id) in rows and ("logout", "success", buyer.id) in rows
    assert len(rows) == 14 and body["user"]["user_id"] == buyer.id
    details = " ".join(str(value) for value in AuditLog.objects.values_list("detail", flat=True))
    assert "buyer1@example.com" not in details and "Wrong1Password" not in details


# trace: FR-003, FR-004, NFR-SC-08, NFR-SC-18, IF-004, EC-011
@pytest.mark.django_db
def test_logout_revokes_only_used_token_and_multiple_logins_are_independent(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-002-009, AC-UC-002-010, AC-UC-002-020
    from accounts.models import AuditLog

    first = api_for(buyer)
    second = api_for(buyer)
    assert first.token != second.token
    assert first.get("/api/auth/me")[0] == 200 and second.get("/api/auth/me")[0] == 200
    assert first.call("POST", "/api/auth/logout", raw='{"ignored": true}').status_code == 204
    status, body = first.get("/api/auth/me")
    assert status == 401 and error_of(body) == "AUTHENTICATION_REQUIRED"
    assert first.post("/api/auth/logout")[0] == 401
    assert second.get("/api/auth/me")[0] == 200
    assert AuditLog.objects.filter(event_type="logout").count() == 1


# trace: FR-004, NFR-SC-08, IF-001, IF-005, EC-012
@pytest.mark.django_db
def test_token_expiry_boundary_and_invalid_tokens(clock, buyer):
    # 検証する受入条件・関連設計: AC-UC-002-011, AC-UC-002-012
    api = api_for(buyer)
    clock.set(clock.now() + timedelta(hours=24, seconds=-1))
    assert api.get("/api/auth/me")[0] == 200
    clock.set(clock.now() + timedelta(seconds=1))
    status, body = api.get("/api/auth/me")
    assert status == 401 and error_of(body) == "AUTHENTICATION_REQUIRED"
    clock.set(clock.now() + timedelta(seconds=1))
    assert api.get("/api/auth/me")[0] == 401
    for header in (None, "Bearer", "Bearer " + "x" * 43, "Token abc", "Bearer  " + "y" * 43):
        response = api.call("GET", "/api/auth/me", token=None, headers={"Authorization": header} if header else None)
        assert response.status_code == 401, header


# trace: FR-004, NFR-SC-03, IF-001, CMP-004
@pytest.mark.django_db
def test_role_based_permissions_after_login(clock, buyer, admin, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-002-014
    buyer_api, admin_api = api_for(buyer), api_for(admin)
    status, body = buyer_api.get("/api/admin/orders")
    assert status == 403 and error_of(body) == "PERMISSION_DENIED"
    status, body = admin_api.get("/api/cart")
    assert status == 403 and error_of(body) == "PERMISSION_DENIED"
    assert admin_api.get("/api/admin/orders")[0] == 200 and buyer_api.get("/api/cart")[0] == 200
    assert admin_api.get("/api/auth/me")[1]["role"] == "admin"
