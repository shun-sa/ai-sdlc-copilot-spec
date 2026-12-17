# trace: NFR-SC-03, NFR-SC-12, FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023
# trace: FR-024, FR-025, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045
# trace: CMP-004, CMP-008
"""CMP-004 許可区分表（機能要件 5.1 権限表・CMN-02・CMN-03）と CMP-008 注文状態遷移表（機能要件 8.1）の単体試験。"""

from __future__ import annotations

import pytest

from core.access import Actor, authorize, requires_login
from core.errors import AuthenticationRequired, PermissionDenied
from orders import state_machine

VISITOR = Actor.anonymous()
BUYER = Actor(1, "buyer")
ADMIN = Actor(2, "admin")

# 機能要件 5.1：○＝許可、AUTH＝来訪者は認証エラー、PERM＝ログイン中の区分違いは権限エラー
TABLE = {
    "FR-001": ("ok", "ok", "ok"),
    "FR-002": ("ok", "ok", "ok"),
    "FR-003": ("auth", "ok", "ok"),
    "FR-004": ("auth", "ok", "ok"),
    "FR-010": ("ok", "ok", "ok"),
    "FR-011": ("ok", "ok", "ok"),
    "FR-012": ("ok", "ok", "ok"),
    "FR-020": ("auth", "ok", "perm"),
    "FR-021": ("auth", "ok", "perm"),
    "FR-022": ("auth", "ok", "perm"),
    "FR-023": ("auth", "ok", "perm"),
    "FR-024": ("auth", "ok", "perm"),
    "FR-025": ("auth", "ok", "perm"),
    "FR-030": ("auth", "ok", "perm"),
    "FR-031": ("auth", "ok", "perm"),
    "FR-032": ("auth", "ok", "perm"),
    "FR-033": ("auth", "ok", "perm"),
    "FR-034": ("auth", "ok", "perm"),
    "FR-040": ("auth", "perm", "ok"),
    "FR-041": ("auth", "perm", "ok"),
    "FR-042": ("auth", "perm", "ok"),
    "FR-043": ("auth", "perm", "ok"),
    "FR-044": ("auth", "perm", "ok"),
    "FR-045": ("auth", "perm", "ok"),
}


# trace: NFR-SC-03, CMP-004
def _outcome(operation, actor):
    try:
        authorize(operation, actor)
    except AuthenticationRequired:
        return "auth"
    except PermissionDenied:
        return "perm"
    return "ok"


# trace: NFR-SC-03, CMP-004
def _check(operation):
    expected = TABLE[operation]
    assert (_outcome(operation, VISITOR), _outcome(operation, BUYER), _outcome(operation, ADMIN)) == expected
    assert requires_login(operation) is (expected[0] == "auth")


# trace: FR-001, FR-002, FR-010, FR-011, FR-012, NFR-SC-03, CMP-004
@pytest.mark.parametrize("operation", ["FR-001", "FR-002", "FR-010", "FR-011", "FR-012"])
def test_permission_table_operations_for_everyone(operation):
    """5.1 権限表：会員登録・ログイン・商品分類一覧照会・商品一覧検索・商品詳細照会は来訪者・購入者・管理者の
    いずれも利用でき、ログインを要しない。"""

    _check(operation)


# trace: FR-003, FR-004, NFR-SC-03, CMP-004
@pytest.mark.parametrize("operation", ["FR-003", "FR-004"])
def test_permission_table_operations_for_logged_in_users(operation):
    """5.1 権限表：ログアウト・ログイン利用者情報照会は購入者・管理者が利用でき、来訪者（未ログイン）は
    認証エラー（CMN-02）。"""

    _check(operation)


# trace: FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-030, FR-031, FR-032, FR-033, FR-034, CMP-004
@pytest.mark.parametrize("operation", ["FR-020", "FR-021", "FR-022", "FR-023", "FR-024", "FR-025", "FR-030",
                                       "FR-031", "FR-032", "FR-033", "FR-034"])
def test_permission_table_buyer_operations(operation):
    """5.1 権限表：カート・注文確定・支払・注文履歴・注文詳細・注文キャンセル（購入者）は購入者だけが利用でき、
    来訪者は認証エラー、管理者は権限エラー（CMN-02・CMN-03）。"""

    _check(operation)


# trace: FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, NFR-SC-03, CMP-004
@pytest.mark.parametrize("operation", ["FR-040", "FR-041", "FR-042", "FR-043", "FR-044", "FR-045"])
def test_permission_table_admin_operations(operation):
    """5.1 権限表：在庫単位一覧照会・注文一覧検索・注文詳細照会・出荷登録・配達完了登録・注文キャンセル（管理者）は
    管理者だけが利用でき、来訪者は認証エラー、購入者は権限エラー（CMN-02・CMN-03）。"""

    _check(operation)


# trace: NFR-SC-03, CMP-004
def test_unknown_operation_and_unknown_role_are_denied():
    """表に無い操作は拒否し（ログイン要）、区分が購入者・管理者でない利用者は許可しない。"""

    assert requires_login("FR-999") is True
    with pytest.raises(AuthenticationRequired):
        authorize("FR-999", VISITOR)
    with pytest.raises(PermissionDenied):
        authorize("FR-999", BUYER)
    with pytest.raises(PermissionDenied):
        authorize("FR-004", Actor(3, "operator"))


# trace: NFR-SC-12, CMP-004
def test_actor_authentication_state():
    assert VISITOR.is_authenticated is False and VISITOR.role is None
    assert BUYER.is_authenticated is True


# trace: FR-031, FR-034, FR-043, FR-044, FR-045, CMP-008
@pytest.mark.parametrize(
    ("status", "pay", "cancel", "ship", "deliver"),
    [
        ("created", True, True, False, False),
        ("paid", False, True, True, False),
        ("shipped", False, False, False, True),
        ("delivered", False, False, False, False),
        ("cancelled", False, False, False, False),
    ],
)
def test_order_state_transition_table(status, pay, cancel, ship, deliver):
    """機能要件 8.1 遷移表：支払は注文受付のみ、キャンセルは注文受付・支払済、出荷は支払済、配達完了は出荷済のみ。"""

    assert state_machine.can_pay(status) is pay
    assert state_machine.can_cancel(status) is cancel
    assert state_machine.can_ship(status) is ship
    assert state_machine.can_deliver(status) is deliver


# trace: FR-030, CMP-008
def test_initial_transition_and_labels():
    """注文確定（なし→注文受付）だけが初期遷移。状態の表示名は MSG-06 の5種。"""

    assert state_machine.can_transition(None, "created") is True
    assert state_machine.can_transition(None, "paid") is False
    assert state_machine.can_transition("delivered", "cancelled") is False
    assert state_machine.STATUS_LABELS == {
        "created": "注文受付", "paid": "支払済", "shipped": "出荷済", "delivered": "配達完了",
        "cancelled": "キャンセル済",
    }
