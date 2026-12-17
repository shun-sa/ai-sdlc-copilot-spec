# trace: CMP-013, DES-008, EC-032, EC-033, EC-035, EC-037
"""入力値の正規化・型判定の共通関数（CMN-15：前後の空白＝半角・全角スペース・タブ・改行を除去）。"""

from __future__ import annotations

import sys

WHITESPACE = " \u3000\t\n\r"
MAX_DB_ID = 9223372036854775807
# 整数として変換できない桁数（Python の整数変換上限、既定4300桁）の数字列の値。DB の整数上限を超える値として扱う。
OVERSIZED_INT = MAX_DB_ID + 1
# NUL 文字（U+0000）。PostgreSQL の文字列型は保存・比較できないため、含む値は DB の問合せ・登録に渡さない。
# 入力区分ごとの扱い・理由の文言は各サービスが DES-008「NUL（U+0000）を含む入力の扱い」（EC-032〜EC-037）に従って持つ。
NUL = "\x00"


# trace: CMP-013
def strip(value: str) -> str:
    return value.strip(WHITESPACE)


# trace: CMP-013, DES-008, EC-032, EC-033, EC-035, EC-037
def has_nul(value) -> bool:
    """文字列（または文字列の配列の要素）が NUL 文字を含むかを判定するだけの関数（文字列以外は False）。

    入力エラー化・理由の文言は持たない（ログインは照会なしの認証失敗、検索条件は0件、保存項目は項目別の
    入力エラー、初期データは文字種の違反として、各サービスが要件の判定の後に用いる）。
    """

    if isinstance(value, str):
        return NUL in value
    if isinstance(value, list | tuple):
        return any(isinstance(item, str) and NUL in item for item in value)
    return False


# trace: CMP-013
def is_text(value) -> bool:
    return isinstance(value, str)


# trace: CMP-013
def norm_text(value) -> str | None:
    """文字列なら前後の空白を除去して返す。None は空文字、文字列以外は None（型不正）。"""

    if value is None:
        return ""
    if isinstance(value, str):
        return strip(value)
    return None


# trace: CMP-013
def is_integer(value) -> bool:
    """JSON の整数（真偽値を除く）か。"""

    return isinstance(value, int) and not isinstance(value, bool)


# trace: CMP-013
def is_digits(value) -> bool:
    """ASCII の数字（0-9）だけからなる1文字以上の文字列か。"""

    return isinstance(value, str) and value.isascii() and value.isdigit()


# trace: CMP-013
def digits_to_int(digits: str) -> int:
    """ASCII 数字列を整数に変換する（CMN-18・CMN-35・FR-021／FR-022 の数値入力）。

    先頭の0を除いた桁数が Python の整数変換上限（sys.get_int_max_str_digits、既定4300桁）を超える場合は
    変換せず OVERSIZED_INT（DB の整数上限＋1）を返す。識別子は対象なし、数量は上限超過、ページ番号は
    総ページ数超過として、上限内の大きな値と同じ判定になり、変換の例外（ValueError）で処理を中断しない。
    """

    significant = digits.lstrip("0") or "0"
    limit = sys.get_int_max_str_digits()
    if limit and len(significant) > limit:
        return OVERSIZED_INT
    return int(significant)


# trace: CMP-013
def int_to_digits(value: int) -> str:
    """整数を10進の数字列（負なら先頭に "-"）へ変換する（IF-010 の合算数量など、応答へ正確な値を返すため）。

    Python の整数変換上限（sys.get_int_max_str_digits、既定4300桁）以下の桁数は通常どおり変換する。上限を超える
    桁数は、全体の設定（sys.set_int_max_str_digits）を変更せず、上限の桁で上位・下位に分けて上限内の変換2回で
    変換する。変換できるのは上限の2倍の桁数までに限り（数量入力は digits_to_int で上限以下のため合算は高々
    上限＋1桁）、それを超える値は無制限の変換をせず ValueError とする。
    """

    try:
        return str(value)
    except ValueError:
        limit = sys.get_int_max_str_digits()
        if not limit:
            raise
    sign = "-" if value < 0 else ""
    upper, lower = divmod(abs(value), 10**limit)
    if upper >= 10**limit:
        raise ValueError("integer has too many digits to convert")
    return sign + str(upper) + str(lower).zfill(limit)


# trace: CMP-013
def parse_identifier(value) -> int | None:
    """識別子（パス等の任意文字列）を正の整数IDとして解釈する。解釈できない値は None（対象なし）。"""

    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        number = value
    elif is_digits(value):
        if len(value.lstrip("0")) > len(str(MAX_DB_ID)):
            return None
        number = int(value.lstrip("0") or "0")
    else:
        return None
    if number < 1 or number > MAX_DB_ID:
        return None
    return number


# trace: CMP-013
def char_length(value: str) -> int:
    return len(value)
