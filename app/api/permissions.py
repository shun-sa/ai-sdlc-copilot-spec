# trace: CMP-004
"""操作ID属性による権限判定（core.access の許可区分表を使う）。

ビューは operations（HTTPメソッド→操作ID）を持つ。未定義メソッドは判定せず、ディスパッチで 405 とする。
"""

from __future__ import annotations

from rest_framework.permissions import BasePermission

from accounts.services import actor_of
from core.access import authorize


class OperationPermission(BasePermission):
    def has_permission(self, request, view) -> bool:
        operations = getattr(view, "operations", {})
        operation = operations.get(request.method)
        if operation is None:
            return True
        authorize(operation, actor_of(request.user))
        return True
