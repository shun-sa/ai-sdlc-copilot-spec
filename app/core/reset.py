# trace: CMP-013
"""初期データ一括投入の --reset の削除対象レジストリ（DES-004 依存ルール、DES-003 表現上の補足）。

各所有アプリが AppConfig.ready() で（削除順位、モデル）を登録し、CMP-011 はここから削除順とロック順を得る。
本モジュールはモデルを import せず、登録された値だけを保持する。
"""

from __future__ import annotations

import threading

LOCK_HEAD_TABLE = "accounts_user"

_lock = threading.Lock()
_registry: dict[str, tuple[int, type]] = {}


def register(order: int, model: type) -> None:
    """削除順位（小さいほど先に削除）とモデルを登録する。同じモデルの再登録は上書きする。"""

    label = model._meta.label_lower
    with _lock:
        for other_label, (other_order, _model) in _registry.items():
            if other_order == order and other_label != label:
                raise ValueError(f"Duplicate reset order {order} for {label} and {other_label}")
        _registry[label] = (order, model)


def registered_models() -> list[type]:
    """登録済みモデルを削除順（子→親）に返す。"""

    with _lock:
        items = sorted(_registry.values(), key=lambda item: item[0])
    return [model for _order, model in items]


def deletion_order() -> list[type]:
    return registered_models()


def lock_order() -> list[type]:
    """accounts_user を先頭とし、続けて削除順のモデルを返す。"""

    models = registered_models()
    head = [model for model in models if model._meta.db_table == LOCK_HEAD_TABLE]
    rest = [model for model in models if model._meta.db_table != LOCK_HEAD_TABLE]
    return head + rest


def registered_labels() -> set[str]:
    with _lock:
        return set(_registry)
