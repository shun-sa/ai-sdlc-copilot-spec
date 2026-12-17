# trace: CMP-014
"""会員・認証アプリ。--reset の削除対象（APIトークン・利用者）を core.reset へ登録する。"""

from django.apps import AppConfig

# 削除順位（DES-003 表現上の補足の子→親の固定順）
RESET_ORDER_API_TOKEN = 30
RESET_ORDER_USER = 170


class AccountsConfig(AppConfig):
    name = "accounts"
    verbose_name = "会員・認証"

    def ready(self) -> None:
        from core import reset

        from .models import ApiToken, User

        reset.register(RESET_ORDER_API_TOKEN, ApiToken)
        reset.register(RESET_ORDER_USER, User)
