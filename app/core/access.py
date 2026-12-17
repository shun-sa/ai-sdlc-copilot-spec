# trace: CMP-004
"""操作ID別の許可区分表と判定（唯一の判定源。表に無い操作は拒否する）。

API は権限クラス（api.permissions）、画面はビューデコレーター（web.decorators）がこの表で
未ログイン→認証エラー、区分違い→権限エラーを判定する。所有者の判定はサービスの検索条件で行う。
"""

from __future__ import annotations

from dataclasses import dataclass

from core.errors import AuthenticationRequired, PermissionDenied

ANYONE = "anyone"
AUTHENTICATED = "authenticated"
BUYER = "buyer"
ADMIN = "admin"

ROLE_BUYER = "buyer"
ROLE_ADMIN = "admin"

POLICY: dict[str, str] = {
    "FR-001": ANYONE,
    "FR-002": ANYONE,
    "FR-003": AUTHENTICATED,
    "FR-004": AUTHENTICATED,
    "FR-010": ANYONE,
    "FR-011": ANYONE,
    "FR-012": ANYONE,
    "FR-020": BUYER,
    "FR-021": BUYER,
    "FR-022": BUYER,
    "FR-023": BUYER,
    "FR-024": BUYER,
    "FR-025": BUYER,
    "FR-030": BUYER,
    "FR-031": BUYER,
    "FR-032": BUYER,
    "FR-033": BUYER,
    "FR-034": BUYER,
    "FR-040": ADMIN,
    "FR-041": ADMIN,
    "FR-042": ADMIN,
    "FR-043": ADMIN,
    "FR-044": ADMIN,
    "FR-045": ADMIN,
    "SCR-901": ANYONE,
}


@dataclass(frozen=True)
class Actor:
    """要求の利用者（IF-029）。未ログインは user_id・role とも None。"""

    user_id: int | None
    role: str | None

    @property
    def is_authenticated(self) -> bool:
        return self.user_id is not None

    @classmethod
    def anonymous(cls) -> Actor:
        return cls(None, None)


def requires_login(operation: str) -> bool:
    """操作がログインを要するか（表に無い操作はログインを要するものとして扱う）。"""

    return POLICY.get(operation) != ANYONE


def authorize(operation: str, actor: Actor) -> None:
    """許可区分表で判定する。未ログインは AuthenticationRequired、区分違い・未登録の操作は PermissionDenied。"""

    rule = POLICY.get(operation)
    if rule == ANYONE:
        return
    if not actor.is_authenticated:
        raise AuthenticationRequired()
    if rule == AUTHENTICATED and actor.role in (ROLE_BUYER, ROLE_ADMIN):
        return
    if rule == BUYER and actor.role == ROLE_BUYER:
        return
    if rule == ADMIN and actor.role == ROLE_ADMIN:
        return
    raise PermissionDenied()
