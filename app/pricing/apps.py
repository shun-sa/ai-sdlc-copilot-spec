# trace: CMP-007
"""金額計算アプリ（DBモデルを持たない純粋関数のみ）。"""

from django.apps import AppConfig


class PricingConfig(AppConfig):
    name = "pricing"
    verbose_name = "金額計算"
