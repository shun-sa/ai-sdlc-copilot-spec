# trace: CMP-003, DES-008, EC-034, EC-036, EC-035
"""会員の入力規則（メールアドレス形式・パスワード規則・氏名）。会員登録と初期データ一括投入で共通に使う。"""

from __future__ import annotations

import re

from core.text import has_nul, norm_text

EMAIL_MAX = 254
PASSWORD_MIN = 8
PASSWORD_MAX = 64
NAME_MAX = 50

_LOCAL = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~\-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~\-]+)*"
_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?"
EMAIL_PATTERN = re.compile(rf"^(?P<local>{_LOCAL})@(?P<domain>{_LABEL}(?:\.{_LABEL})+)$")

REASON_TYPE = "文字列で入力してください。"
REASON_EMAIL_REQUIRED = "メールアドレスを入力してください。"
REASON_EMAIL_LENGTH = "メールアドレスは254文字以内で入力してください。"
REASON_EMAIL_FORMAT = "メールアドレスの形式で入力してください。"
REASON_PASSWORD_REQUIRED = "パスワードを入力してください。"
REASON_PASSWORD_LENGTH = "パスワードは8文字以上64文字以下で入力してください。"
REASON_PASSWORD_CHARS = "パスワードには英字と数字をそれぞれ1文字以上含めてください。"
REASON_PASSWORD_SAME_AS_EMAIL = "メールアドレスと同じ文字列はパスワードに使用できません。"
REASON_CONFIRM_REQUIRED = "パスワード（確認）を入力してください。"
REASON_CONFIRM_MISMATCH = "パスワード（確認）がパスワードと一致しません。"
REASON_NAME_REQUIRED = "氏名を入力してください。"
REASON_NAME_LENGTH = "氏名は50文字以内で入力してください。"
REASON_NAME_INVALID_CHAR = "氏名に使用できない文字が含まれています。"


# trace: CMP-003
def normalize_email(value) -> str | None:
    """前後の空白を除去し英小文字化する。文字列以外は None。"""

    text = norm_text(value)
    return text.lower() if text is not None else None


# trace: CMP-003, DES-008, EC-034
def email_reason(email: str | None) -> str | None:
    """正規化済みメールアドレスの不備の理由（なければ None）。

    NUL（U+0000）を含む値は EMAIL_PATTERN に一致しないため、形式違反の理由になる（EC-034。NUL 専用の判定はしない）。
    """

    if email is None:
        return REASON_TYPE
    if email == "":
        return REASON_EMAIL_REQUIRED
    if len(email) > EMAIL_MAX:
        return REASON_EMAIL_LENGTH
    match = EMAIL_PATTERN.fullmatch(email)
    if match is None or len(match.group("local")) > 64:
        return REASON_EMAIL_FORMAT
    return None


# trace: CMP-003, DES-008, EC-036
def password_reason(password, normalized_email: str | None) -> str | None:
    """パスワード規則（8〜64文字、英字と数字を各1以上、英小文字化した値≠正規化後のメールアドレス）。

    NUL（U+0000）は判定しない（平文は DB へ渡さずハッシュだけを保存するため。EC-036）。
    """

    if password is None or password == "":
        return REASON_PASSWORD_REQUIRED
    if not isinstance(password, str):
        return REASON_TYPE
    if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        return REASON_PASSWORD_LENGTH
    if not (re.search(r"[A-Za-z]", password) and re.search(r"[0-9]", password)):
        return REASON_PASSWORD_CHARS
    if normalized_email and password.lower() == normalized_email:
        return REASON_PASSWORD_SAME_AS_EMAIL
    return None


# trace: CMP-003, DES-008, EC-035
def name_reason(name: str | None) -> str | None:
    """会員登録の氏名の不備の理由。型→未入力→文字数の判定の後に NUL（U+0000）を判定する（EC-035）。"""

    if name is None:
        return REASON_TYPE
    if name == "":
        return REASON_NAME_REQUIRED
    if len(name) > NAME_MAX:
        return REASON_NAME_LENGTH
    if has_nul(name):
        return REASON_NAME_INVALID_CHAR
    return None
