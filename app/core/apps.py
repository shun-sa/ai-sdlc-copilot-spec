# trace: CMP-013
"""横断基盤アプリ（DBモデルを持たない）。"""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "core"
    verbose_name = "横断基盤"
