# trace: CMP-001, CMP-015
"""画面テンプレートのフィルター・タグ（表示書式と送信トークンの埋込み）。"""

from __future__ import annotations

from django import template

from web import formatting, submission_guard

register = template.Library()


# trace: CMP-001
@register.filter
def yen(value):
    return formatting.yen(value)


# trace: CMP-001
@register.filter
def dt(value):
    return formatting.datetime_text(value)


# trace: CMP-001
@register.filter
def price_pair(value):
    return formatting.price_pair(value)


# trace: CMP-001
@register.filter
def status_label(value):
    return formatting.status_label(value)


# trace: CMP-001
@register.filter
def payment_label(value):
    return formatting.PAYMENT_LABELS.get(value, formatting.DASH)


# trace: CMP-001
@register.filter
def role_label(value):
    return formatting.ROLE_LABELS.get(value, formatting.DASH)


# trace: CMP-001
@register.filter
def discount_text(coupon):
    return formatting.discount_text(coupon.discount_type, coupon.discount_value)


# trace: CMP-001
@register.filter
def postal(value):
    return formatting.postal_text(value)


# trace: CMP-001
@register.filter
def dash(value):
    return formatting.DASH if value in (None, "") else value


# trace: CMP-001
@register.filter
def inapplicable_reason(value):
    return formatting.INAPPLICABLE_REASONS.get(value, "")


# trace: CMP-001
@register.filter
def field_error(errors, name):
    """項目名に対応する入力エラーの理由（なければ空文字）。"""

    if not errors:
        return ""
    return errors.get(str(name), "")


# trace: CMP-001
@register.filter
def value_for(mapping, key):
    """入力値の保持用（キーは文字列化して引く。無ければ None）。"""

    if not mapping:
        return None
    return mapping.get(str(key))


# trace: CMP-015
@register.simple_tag(takes_context=True)
def submission_token(context):
    """更新フォームに埋め込むワンタイム送信トークン。"""

    return submission_guard.issue(context["request"])
