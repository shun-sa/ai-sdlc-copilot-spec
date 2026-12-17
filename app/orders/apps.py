# trace: CMP-014
"""注文アプリ。--reset の削除対象（注文状態履歴・決済記録・配送先・注文明細・注文）を登録する。"""

from django.apps import AppConfig

RESET_ORDER_STATUS_HISTORY = 40
RESET_ORDER_PAYMENT_RECORD = 50
RESET_ORDER_SHIPPING_ADDRESS = 60
RESET_ORDER_ORDER_ITEM = 70
RESET_ORDER_ORDER = 80


class OrdersConfig(AppConfig):
    name = "orders"
    verbose_name = "注文"

    def ready(self) -> None:
        from core import reset

        from .models import Order, OrderItem, OrderStatusHistory, PaymentRecord, ShippingAddress

        reset.register(RESET_ORDER_STATUS_HISTORY, OrderStatusHistory)
        reset.register(RESET_ORDER_PAYMENT_RECORD, PaymentRecord)
        reset.register(RESET_ORDER_SHIPPING_ADDRESS, ShippingAddress)
        reset.register(RESET_ORDER_ORDER_ITEM, OrderItem)
        reset.register(RESET_ORDER_ORDER, Order)
