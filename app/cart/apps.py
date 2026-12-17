# trace: CMP-014
"""カートアプリ。--reset の削除対象（カート明細・カート）を登録する。"""

from django.apps import AppConfig

RESET_ORDER_CART_ITEM = 90
RESET_ORDER_CART = 100


class CartConfig(AppConfig):
    name = "cart"
    verbose_name = "カート"

    def ready(self) -> None:
        from core import reset

        from .models import Cart, CartItem

        reset.register(RESET_ORDER_CART_ITEM, CartItem)
        reset.register(RESET_ORDER_CART, Cart)
