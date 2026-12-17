# trace: CMP-013
"""照会用の読取り専用スナップショット（DES-005 IF-029 の read_snapshot）。

最外側では transaction.atomic を開始し、最初の文で
SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY を発行する。
既に atomic の内側（更新系サービスの応答組立て・試験のトランザクション）で呼ばれた場合は外側に参加する。
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from django.db import DEFAULT_DB_ALIAS, transaction


@contextmanager
def read_snapshot(using: str = DEFAULT_DB_ALIAS) -> Iterator[None]:
    connection = transaction.get_connection(using)
    if connection.in_atomic_block:
        yield
        return
    with transaction.atomic(using=using):
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        yield
