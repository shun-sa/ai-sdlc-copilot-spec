# trace: FR-001, FR-002, FR-003, FR-004, NFR-SC-01, NFR-SC-08, NFR-SC-16, NFR-SC-18, NFR-SC-19, NFR-SC-22, NFR-SC-23
# trace: CMP-003, CMP-012, IF-002, IF-003, IF-004, IF-005, IF-028
"""CMP-003 会員・認証サービス（FR-001〜FR-004）と CMP-012 監査ログの単体試験（使い捨て試験用DB）。"""

from __future__ import annotations

from datetime import timedelta
from unittest import mock

import pytest
from _helpers import DEFAULT_PASSWORD, actor_of, api_token, at, make_user
from django.db import DatabaseError, IntegrityError

from accounts import services, tokens, validators
from accounts.models import ApiToken, AuditLog, User
from core.access import Actor
from core.errors import AuthenticationRequired, BusinessError, InvalidCredentials, ValidationError

VALID = {
    "email": "  New.User@Example.COM ",
    "password": "abc12345",
    "password_confirmation": "abc12345",
    "name": "\u3000新規 会員\t",
}


# trace: FR-001, CMP-003, IF-002
def _fields(error: ValidationError) -> dict:
    return {item.field: item.reason for item in error.details}


# trace: FR-001, NFR-SC-01, CMP-003, IF-002
@pytest.mark.django_db
def test_register_normalizes_and_creates_buyer_without_login(clock):
    """FR-001 手順1・4・5：メールアドレスは前後空白除去・英
    小文字化、氏名は前後空白除去、区分は購入者、登録日時は処理時刻。"""

    view = services.register(Actor.anonymous(), dict(VALID))
    user = User.objects.get(pk=view.user_id)
    assert (view.email, view.name, view.role) == ("new.user@example.com", "新規 会員", "buyer")
    assert user.registered_at == clock.now() and view.registered_at == clock.now()
    assert user.password != "abc12345" and user.check_password("abc12345")
    assert user.last_login is None
    assert ApiToken.objects.count() == 0 and AuditLog.objects.count() == 0


# trace: FR-001, NFR-SC-01, CMP-003, IF-002
@pytest.mark.django_db
def test_same_password_users_have_different_stored_values(clock):
    """NFR-SC-01：同じパスワードの利用者2名の保存値は平文と一致せず互いに異なる。"""

    first = services.register(Actor.anonymous(), dict(VALID, email="a1@example.com"))
    second = services.register(Actor.anonymous(), dict(VALID, email="a2@example.com"))
    stored = [User.objects.get(pk=v.user_id).password for v in (first, second)]
    assert stored[0] != stored[1] and "abc12345" not in stored[0] and "abc12345" not in stored[1]


# trace: FR-001, CMP-003, IF-002
@pytest.mark.django_db
def test_register_reports_every_invalid_field_at_once(clock):
    """E-001-01：条件を満たさない全項目をまとめて通知し、登録しない（CMN-16）。"""

    with pytest.raises(ValidationError) as caught:
        services.register(Actor.anonymous(), {"email": "", "password": "", "password_confirmation": "", "name": " "})
    assert _fields(caught.value) == {
        "email": validators.REASON_EMAIL_REQUIRED,
        "password": validators.REASON_PASSWORD_REQUIRED,
        "password_confirmation": validators.REASON_CONFIRM_REQUIRED,
        "name": validators.REASON_NAME_REQUIRED,
    }
    assert User.objects.count() == 0


# trace: FR-001, NFR-SC-16, CMP-003, IF-002
@pytest.mark.parametrize(
    ("password", "reason"),
    [
        ("abc1234", validators.REASON_PASSWORD_LENGTH),
        ("a" * 63 + "1", None),
        ("a" * 64 + "1", validators.REASON_PASSWORD_LENGTH),
        ("abcdefgh", validators.REASON_PASSWORD_CHARS),
        ("12345678", validators.REASON_PASSWORD_CHARS),
        ("abc12345", None),
        (" abc1234", None),
        ("user1@example.com", validators.REASON_PASSWORD_SAME_AS_EMAIL),
        ("USER1@EXAMPLE.COM", validators.REASON_PASSWORD_SAME_AS_EMAIL),
        (12345678, validators.REASON_TYPE),
    ],
)
def test_password_rules_boundaries(password, reason):
    """6.1.3・NFR-SC-16：8〜64文字、英字・数字を各1以上、英小文字化した値≠正規化後のメールアドレス、前後空白は除去しない
    （NFR-SC-16 の検証方法：7文字・65文字・英字のみ・数字のみ・メールアドレスと同一・英大文字にしたメールアドレスは
    拒否）。"""

    assert validators.password_reason(password, "user1@example.com") == reason


# trace: FR-001, CMP-003
def test_email_rules_boundaries():
    """6.1.3：正規化後254文字以下でメールアドレスの形式（ローカル部64文字以下）。"""

    local = "a" * 64
    domain_254 = "b" * 61 + "." + "c" * 61 + "." + "d" * 61 + "." + "e" * (254 - 64 - 1 - 61 * 3 - 3)
    email_254 = f"{local}@{domain_254}"
    assert len(email_254) == 254 and validators.email_reason(email_254) is None
    assert validators.email_reason(email_254 + "x") == validators.REASON_EMAIL_LENGTH
    assert validators.email_reason("a" * 65 + "@example.com") == validators.REASON_EMAIL_FORMAT
    for bad in ("plainaddress", "a@b", "a@@b.com", "a b@example.com", ".a@example.com", "a@-b.com"):
        assert validators.email_reason(validators.normalize_email(bad)) == validators.REASON_EMAIL_FORMAT, bad
    assert validators.normalize_email(" A@B.CO ") == "a@b.co"
    assert validators.normalize_email(5) is None
    assert validators.email_reason(None) == validators.REASON_TYPE


# trace: FR-001, CMP-003
def test_name_and_confirmation_boundaries():
    assert validators.name_reason("あ" * 50) is None
    assert validators.name_reason("あ" * 51) == validators.REASON_NAME_LENGTH
    assert validators.name_reason(None) == validators.REASON_TYPE


# trace: FR-001, CMP-003, IF-002
@pytest.mark.django_db
def test_register_confirmation_mismatch_and_types(clock):
    with pytest.raises(ValidationError) as caught:
        services.register(Actor.anonymous(), dict(VALID, password_confirmation="abc12345 "))
    assert _fields(caught.value) == {"password_confirmation": validators.REASON_CONFIRM_MISMATCH}
    with pytest.raises(ValidationError) as typed:
        services.register(Actor.anonymous(), {"email": 1, "password": "abc12345", "password_confirmation": 1,
                                              "name": 2})
    assert _fields(typed.value) == {"email": validators.REASON_TYPE, "password_confirmation": validators.REASON_TYPE,
                                    "name": validators.REASON_TYPE}


# trace: FR-001, CMP-003, IF-002
@pytest.mark.django_db
def test_register_duplicate_email_including_admin_is_business_error(clock):
    """E-001-02：正規化後のメールアドレスが登録済み（購入者・管理者を問わない）は業務エラーで登録しない。"""

    make_user("new.user@example.com", role="admin")
    with pytest.raises(BusinessError) as caught:
        services.register(Actor.anonymous(), dict(VALID))
    assert caught.value.code == "EMAIL_ALREADY_REGISTERED" and caught.value.http_status == 409
    assert User.objects.count() == 1


# trace: FR-001, CMP-003, IF-002
@pytest.mark.django_db
def test_register_system_failure_propagates_without_partial_data(clock):
    """E-001-03：登録中のシステム障害は例外を伝播し、利用者を登録しない。"""

    with mock.patch.object(User.objects, "create", side_effect=DatabaseError("db down")), \
            pytest.raises(DatabaseError):
        services.register(Actor.anonymous(), dict(VALID))
    assert User.objects.count() == 0


# trace: FR-002, NFR-SC-08, NFR-SC-18, NFR-SC-22, CMP-003, CMP-012, IF-003
@pytest.mark.django_db
def test_api_login_issues_new_token_keeps_existing_and_audits(clock, buyer):
    """FR-002 手順7〜9：新しいログイン状態（24時間）を開始し、既存のログイン状態は有効のまま。成功を監査記録する。"""

    first = services.login_api({"email": " BUYER1@EXAMPLE.COM ", "password": DEFAULT_PASSWORD})
    second = services.login_api({"email": "buyer1@example.com", "password": DEFAULT_PASSWORD})
    assert first.token and second.token and first.token != second.token
    assert tokens.is_well_formed(first.token)
    assert first.expires_at == clock.now() + timedelta(hours=24)
    assert first.user.user_id == buyer.id and first.user.role == "buyer"
    assert tokens.find_valid(first.token, clock.now()) is not None
    assert tokens.find_valid(second.token, clock.now()) is not None
    stored = list(ApiToken.objects.values_list("token_digest", flat=True))
    assert first.token not in stored and tokens.digest(first.token) in stored
    logs = list(AuditLog.objects.order_by("id").values_list("event_type", "result", "user_id", "occurred_at"))
    assert logs == [("login_success", "success", buyer.id, clock.now())] * 2


# trace: FR-002, NFR-SC-22, CMP-003, CMP-012, IF-003
@pytest.mark.django_db
def test_login_failure_is_indistinguishable_and_audited(clock, buyer):
    """E-002-02：利用者不存在・パスワード不一致を区別せず認証失敗とし、監査ログにログイン失敗を記録する。"""

    with pytest.raises(InvalidCredentials) as wrong_password:
        services.login_api({"email": "buyer1@example.com", "password": "Wrong0pass"})
    with pytest.raises(InvalidCredentials) as unknown_user:
        services.login_api({"email": "nobody@example.com", "password": "Wrong0pass"})
    assert wrong_password.value.message == unknown_user.value.message
    assert wrong_password.value.http_status == 401
    logs = list(AuditLog.objects.order_by("id").values_list("event_type", "result", "user_id", "detail"))
    assert logs == [("login_failure", "failure", buyer.id, None), ("login_failure", "failure", None, None)]
    assert ApiToken.objects.count() == 0


# trace: FR-002, CMP-003, IF-003
@pytest.mark.django_db
def test_login_missing_fields_are_input_errors_without_audit(clock):
    """E-002-01：未入力の全項目を通知し、監査ログは記録しない。形式の判定は行わない。"""

    with pytest.raises(ValidationError) as caught:
        services.login_api({"email": " \u3000", "password": ""})
    assert _fields(caught.value) == {"email": validators.REASON_EMAIL_REQUIRED,
                                     "password": validators.REASON_PASSWORD_REQUIRED}
    with pytest.raises(ValidationError) as typed:
        services.login_api({"email": 3, "password": 4})
    assert _fields(typed.value) == {"email": validators.REASON_TYPE, "password": validators.REASON_TYPE}
    with pytest.raises(InvalidCredentials):
        services.login_api({"email": "not-an-email", "password": "x"})
    assert AuditLog.objects.filter(event_type="login_failure").count() == 1


# trace: FR-003, NFR-SC-08, NFR-SC-22, CMP-003, CMP-012, IF-004
@pytest.mark.django_db
def test_api_logout_revokes_only_requesting_token(clock, buyer):
    """FR-003・CMN-12：要求したログイン状態だけを解除し、同じ利用者の他のログイン状態は有効のまま。"""

    used = api_token(buyer, issued_at=clock.now())
    other = api_token(buyer, issued_at=clock.now())
    services.logout_api(actor_of(buyer), tokens.digest(used))
    assert tokens.find_valid(used, clock.now()) is None
    assert tokens.find_valid(other, clock.now()) is not None
    assert list(AuditLog.objects.values_list("event_type", "result", "user_id")) == [("logout", "success", buyer.id)]
    with pytest.raises(AuthenticationRequired):
        services.logout_api(actor_of(buyer), tokens.digest(used))


# trace: FR-003, FR-004, CMP-003, IF-004, IF-005
@pytest.mark.django_db
def test_deleted_or_anonymous_actor_is_authentication_error(clock):
    """ログイン状態の利用者が存在しない（--reset で削除済み）・未ログインは認証エラー。"""

    ghost = Actor(999999, "buyer")
    for call in (lambda: services.get_me(ghost), lambda: services.logout_api(ghost, "x" * 64),
                 lambda: services.get_me(Actor.anonymous()), lambda: services.lock_actor(Actor.anonymous())):
        with pytest.raises(AuthenticationRequired):
            call()


# trace: FR-004, CMP-003, IF-005
@pytest.mark.django_db
def test_get_me_returns_own_profile(clock, admin):
    view = services.get_me(actor_of(admin))
    assert (view.user_id, view.email, view.name, view.role) == (admin.id, "admin1@example.com", "管理 一郎", "admin")


# trace: FR-002, NFR-SC-08, CMP-003
@pytest.mark.django_db
def test_token_validity_boundary_and_format(clock, buyer):
    """CMN-09・CMN-29：ログイン状態は 処理時刻（秒）＜有効期限 の間だけ有効。形式不正・失効は無効。"""

    issued = at(2027, 4, 15, 10)
    token = api_token(buyer, issued_at=issued)
    expires = issued + timedelta(hours=24)
    assert tokens.find_valid(token, expires - timedelta(seconds=1)) is not None
    assert tokens.find_valid(token, expires) is None
    assert tokens.find_valid(None, issued) is None
    assert tokens.find_valid("short", issued) is None
    assert tokens.find_valid(token[:-1] + "!", issued) is None
    ApiToken.objects.update(revoked_at=issued)
    assert tokens.find_valid(token, issued) is None
    assert tokens.expires_at(issued) == expires


# trace: FR-002, NFR-SC-08, CMP-003
def test_generated_tokens_are_unpredictable_256bit_values():
    """NFR-SC-08：ログイン状態を示す情報は推測困難な値（256ビット乱数、DBには SHA-256 だけ）。"""

    values = {tokens.generate() for _ in range(50)}
    assert len(values) == 50
    token, token_digest = next(iter(values))
    assert len(token) == 43 and tokens.is_well_formed(token)
    assert token_digest == tokens.digest(token) and len(token_digest) == 64


# trace: NFR-SC-23, NFR-SC-22, CMP-012
@pytest.mark.django_db
def test_audit_log_is_append_only(clock):
    """NFR-SC-23：監査ログは追記のみ（UPDATE はDBで拒否される）。詳細には件数だけを記録する。"""

    from accounts import audit

    record = audit.record(audit.INITIAL_DATA_LOAD, audit.SUCCESS, None, {"users": 2, "skus": 3})
    assert record.detail == '{"users":2,"skus":3}' and record.occurred_at == clock.now()
    with pytest.raises(DatabaseError):
        from django.db import transaction

        with transaction.atomic():
            AuditLog.objects.filter(pk=record.pk).update(result="failure")
    assert AuditLog.objects.get(pk=record.pk).result == "success"


# trace: FR-002, NFR-SC-19, CMP-003, IF-028
@pytest.mark.django_db
def test_web_login_regenerates_session_and_sets_last_activity(clock, buyer, rf):
    """画面のログイン（FR-002）・NFR-SC-19：セッションキーを再生成し（ログイン前の値は無効になり未ログインとして
    扱われる）、最終操作時刻を処理時刻にする。"""

    from django.contrib.sessions.backends.db import SessionStore

    request = rf.post("/login/")
    request.session = SessionStore()
    request.session["pre"] = 1
    request.session.save()
    before = request.session.session_key
    request.user = None
    view = services.login_web(request, {"email": "buyer1@example.com", "password": DEFAULT_PASSWORD})
    assert view.user_id == buyer.id
    assert request.session.session_key != before
    assert SessionStore().exists(before) is False
    assert request.session["last_activity"] == int(clock.now().timestamp())
    assert AuditLog.objects.filter(event_type="login_success", user_id=buyer.id).count() == 1
    with pytest.raises(InvalidCredentials):
        services.login_web(request, {"email": "buyer1@example.com", "password": "Wrong0pass"})


# trace: FR-003, NFR-SC-22, CMP-003, CMP-012, IF-028
@pytest.mark.django_db
def test_web_logout_audits_then_ends_session(clock, buyer, rf):
    from django.contrib.sessions.backends.db import SessionStore

    request = rf.post("/logout/")
    request.session = SessionStore()
    request.user = buyer
    services.logout_web(request, actor_of(buyer))
    assert AuditLog.objects.filter(event_type="logout", user_id=buyer.id, result="success").count() == 1
    assert not request.user.is_authenticated


# trace: FR-001, CMP-003
@pytest.mark.django_db
def test_concurrent_registration_unique_violation_maps_to_business_error(clock):
    """CMN-19：同一メールアドレスの同時登録の後着は、一意制約違反をメールアドレス登録済みの業務エラーとする。"""

    with mock.patch.object(User.objects, "create", side_effect=IntegrityError("duplicate")), \
            pytest.raises(BusinessError) as caught:
        services.register(Actor.anonymous(), dict(VALID))
    assert caught.value.code == "EMAIL_ALREADY_REGISTERED"
