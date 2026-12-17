# trace: CMP-009
"""支払アプリ（決済記録は orders が所有する。本アプリはモデルを持たない）。"""

from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    name = "payments"
    verbose_name = "支払"
