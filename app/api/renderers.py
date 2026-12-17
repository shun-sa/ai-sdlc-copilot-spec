# trace: CMP-002, IF-001, IF-010
"""JSON レンダラ（Content-Type: application/json; charset=utf-8）。ブラウザ用 API ビューは使わない。"""

from __future__ import annotations

import uuid

from rest_framework.renderers import JSONRenderer
from rest_framework.utils.encoders import JSONEncoder

from core.text import int_to_digits


# trace: IF-001, IF-010
def _replace_oversized_ints(value, token: str, replacements: dict[str, str]):
    """整数変換上限を超える桁数の整数を一意な置換用文字列へ置き換えた値を返す（辞書・リスト・タプルを再帰）。"""

    if isinstance(value, int) and not isinstance(value, bool):
        try:
            str(value)
        except ValueError:
            key = f"{token}-{len(replacements)}"
            replacements[f'"{key}"'] = int_to_digits(value)
            return key
        return value
    if isinstance(value, dict):
        return {name: _replace_oversized_ints(item, token, replacements) for name, item in value.items()}
    if isinstance(value, list | tuple):
        return [_replace_oversized_ints(item, token, replacements) for item in value]
    return value


# trace: IF-001, IF-010
class BoundedIntJSONEncoder(JSONEncoder):
    """整数変換上限（既定4300桁）を超える桁数の整数も JSON の数値として正確に出力するエンコーダ。

    IF-010 の合算数量（既存数量＋4300桁以下の追加数量＝高々4301桁）を 409 の context に正確に返すため。
    通常は標準の変換を使い、変換上限による ValueError の場合だけ、該当する整数を int_to_digits（上限の2倍の
    桁数までの有界な変換。全体の設定は変更しない）で変換した数字列に差し替える。
    """

    def encode(self, o):
        try:
            return super().encode(o)
        except ValueError:
            replacements: dict[str, str] = {}
            replaced = _replace_oversized_ints(o, uuid.uuid4().hex, replacements)
            if not replacements:
                raise
        text = super().encode(replaced)
        for quoted, digits in replacements.items():
            text = text.replace(quoted, digits)
        return text


# trace: IF-001
class Utf8JSONRenderer(JSONRenderer):
    charset = "utf-8"
    ensure_ascii = False
    encoder_class = BoundedIntJSONEncoder
