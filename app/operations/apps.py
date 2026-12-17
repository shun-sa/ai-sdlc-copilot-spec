# trace: CMP-011
"""運用アプリ（初期データ一括投入コマンド）。画面・APIのURLを持たない。"""

from django.apps import AppConfig


class OperationsConfig(AppConfig):
    name = "operations"
    verbose_name = "運用"
