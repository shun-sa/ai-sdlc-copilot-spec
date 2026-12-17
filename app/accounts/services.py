# trace: CMP-003, IF-002, IF-003, IF-004, IF-005, IF-028, IF-029, DES-008, EC-034, EC-035, EC-036, EC-032, SEQ-002
"""会員・認証サービス（IF-029）：会員登録・ログイン・ログアウト・本人照会と、要求者の確認関数。

要求者の確認：lock_actor は更新トランザクションの最初の文で要求者の利用者行を FOR KEY SHARE で取得し、
ensure_actor は read_snapshot 内の最初の問合せで存在を確認する。--reset で削除済みなら AuthenticationRequired。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from django.contrib.auth import login as django_login
from django.contrib.auth import logout as django_logout
from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction

from core import clock
from core import logging as applog
from core.access import Actor
from core.db import read_snapshot
from core.errors import AuthenticationRequired, BusinessError, ErrorCollector, InvalidCredentials
from core.text import has_nul, norm_text

from . import audit, tokens, validators
from .models import ApiToken, User

_LOCK_USER_BY_ID = (
    "SELECT id, password, last_login, email, name, role, registered_at "
    "FROM accounts_user WHERE id = %s FOR KEY SHARE"
)
_LOCK_USER_BY_EMAIL = (
    "SELECT id, password, last_login, email, name, role, registered_at "
    "FROM accounts_user WHERE email = %s FOR KEY SHARE"
)


# trace: IF-029
@dataclass(frozen=True)
class UserView:
    user_id: int
    email: str
    name: str
    role: str
    registered_at: datetime


# trace: IF-003
@dataclass(frozen=True)
class LoginResult:
    token: str
    expires_at: datetime
    user: UserView


# trace: IF-029
def to_view(user: User) -> UserView:
    return UserView(user.id, user.email, user.name, user.role, user.registered_at)


# trace: IF-029
def actor_of(user) -> Actor:
    """認証済みの利用者から Actor を作る（提示層が使う）。"""

    if user is None or not getattr(user, "is_authenticated", False):
        return Actor.anonymous()
    return Actor(user.pk, user.role)


# trace: IF-029
def lock_actor(actor: Actor) -> User:
    """更新トランザクションの最初の文として要求者の利用者行を FOR KEY SHARE で取得する。"""

    if actor.user_id is None:
        raise AuthenticationRequired()
    rows = list(User.objects.raw(_LOCK_USER_BY_ID, [actor.user_id]))
    if not rows:
        raise AuthenticationRequired()
    return rows[0]


# trace: IF-029
def ensure_actor(actor: Actor) -> User:
    """read_snapshot 内の最初の問合せとして要求者の利用者行の存在を確認する。"""

    if actor.user_id is None:
        raise AuthenticationRequired()
    user = User.objects.filter(pk=actor.user_id).first()
    if user is None:
        raise AuthenticationRequired()
    return user


# trace: IF-002, DES-008, EC-034, EC-035, EC-036
def register(actor: Actor, data: dict) -> UserView:
    """会員登録（FR-001）。利用者区分は常に購入者。ログイン状態は開始しない。

    NUL（U+0000）：メールアドレスは形式違反（EC-034）、氏名は要件の判定の後に入力エラー（EC-035）、
    パスワード・パスワード（確認）は判定しない（EC-036）。
    """

    errors = ErrorCollector()
    email = validators.normalize_email(data.get("email"))
    name = norm_text(data.get("name"))
    password = data.get("password")
    confirmation = data.get("password_confirmation")

    reason = validators.email_reason(email)
    if reason:
        errors.add("email", reason)
    reason = validators.password_reason(password, email)
    if reason:
        errors.add("password", reason)
    if confirmation is None or confirmation == "":
        errors.add("password_confirmation", validators.REASON_CONFIRM_REQUIRED)
    elif not isinstance(confirmation, str):
        errors.add("password_confirmation", validators.REASON_TYPE)
    elif confirmation != password:
        errors.add("password_confirmation", validators.REASON_CONFIRM_MISMATCH)
    reason = validators.name_reason(name)
    if reason:
        errors.add("name", reason)
    errors.raise_if_any()

    hashed = make_password(password)
    try:
        with transaction.atomic():
            user = User.objects.create(
                email=email, password=hashed, name=name, role=User.ROLE_BUYER, registered_at=clock.now()
            )
    except IntegrityError:
        raise BusinessError("EMAIL_ALREADY_REGISTERED") from None
    applog.application("register", "success")
    return to_view(user)


# trace: IF-003, DES-008, EC-032, EC-036
def _login_input(data: dict) -> tuple[str, str]:
    """未入力（型不正を含む）の判定だけを行う（形式判定はしない）。NUL（U+0000）は入力エラーにしない
    （メールアドレスは照合行を照会しない認証失敗 EC-032、パスワードは通常の照合 EC-036）。"""

    errors = ErrorCollector()
    email = validators.normalize_email(data.get("email"))
    password = data.get("password")
    if email is None:
        errors.add("email", validators.REASON_TYPE)
    elif email == "":
        errors.add("email", validators.REASON_EMAIL_REQUIRED)
    if password is None or password == "":
        errors.add("password", validators.REASON_PASSWORD_REQUIRED)
    elif not isinstance(password, str):
        errors.add("password", validators.REASON_TYPE)
    errors.raise_if_any()
    return email, password


# trace: IF-003, SEQ-002, DES-008, EC-032
def _lock_user_by_email(email: str) -> User | None:
    """照合行を FOR KEY SHARE で取得する。正規化後のメールアドレスが NUL（U+0000）を含む場合は DB の文字列型で
    一致し得ないため照会せず、利用者なし（None）とする（EC-032）。"""

    if has_nul(email):
        return None
    rows = list(User.objects.raw(_LOCK_USER_BY_EMAIL, [email]))
    return rows[0] if rows else None


# trace: IF-003
def _verify(user: User | None, password: str) -> bool:
    if user is None:
        make_password(password)  # 利用者不存在時もハッシュ計算を行い、応答時間の差を小さくする
        return False
    return user.check_password(password)


# trace: IF-003
def _login_failed(user: User | None) -> InvalidCredentials:
    audit.record_independent(audit.LOGIN_FAILURE, audit.FAILURE, user.id if user else None)
    applog.application("login", "failure", "INVALID_CREDENTIALS")
    return InvalidCredentials()


# trace: IF-003, SEQ-002, EC-032
def login_api(data: dict) -> LoginResult:
    """API のログイン（FR-002）。トークンを発行し、既存のトークンは無効にしない。"""

    email, password = _login_input(data)
    now = clock.now()
    with transaction.atomic():
        user = _lock_user_by_email(email)
        if _verify(user, password):
            token, token_digest = tokens.generate()
            expires = tokens.expires_at(now)
            ApiToken.objects.create(user=user, token_digest=token_digest, issued_at=now, expires_at=expires)
            audit.record(audit.LOGIN_SUCCESS, audit.SUCCESS, user.id, occurred_at=now)
            applog.application("login", "success")
            return LoginResult(token, expires, to_view(user))
    raise _login_failed(user)


# trace: IF-028, SEQ-002, EC-032
def login_web(request, data: dict) -> UserView:
    """画面のログイン（FR-002）。セッションキーを再生成し、最終操作時刻を設定する。"""

    email, password = _login_input(data)
    now = clock.now()
    with transaction.atomic():
        user = _lock_user_by_email(email)
        if _verify(user, password):
            django_login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            request.session["last_activity"] = int(now.timestamp())
            audit.record(audit.LOGIN_SUCCESS, audit.SUCCESS, user.id, occurred_at=now)
            applog.application("login", "success")
            return to_view(user)
    raise _login_failed(user)


# trace: IF-004
def logout_api(actor: Actor, token_digest: str) -> None:
    """API のログアウト（FR-003）。要求に使われたトークンだけを条件付き更新で失効させる。"""

    now = clock.now()
    with transaction.atomic():
        lock_actor(actor)
        updated = ApiToken.objects.filter(
            token_digest=token_digest, user_id=actor.user_id, revoked_at__isnull=True
        ).update(revoked_at=now)
        if updated == 0:
            raise AuthenticationRequired()
        audit.record(audit.LOGOUT, audit.SUCCESS, actor.user_id, occurred_at=now)
    applog.application("logout", "success")


# trace: IF-028
def logout_web(request, actor: Actor) -> None:
    """画面のログアウト（FR-003）。監査記録の確定後にセッションを終了する。"""

    now = clock.now()
    with transaction.atomic():
        lock_actor(actor)
        audit.record(audit.LOGOUT, audit.SUCCESS, actor.user_id, occurred_at=now)
    django_logout(request)
    applog.application("logout", "success")


# trace: IF-005
def get_me(actor: Actor) -> UserView:
    """ログイン利用者情報照会（FR-004）。"""

    with read_snapshot():
        return to_view(ensure_actor(actor))
