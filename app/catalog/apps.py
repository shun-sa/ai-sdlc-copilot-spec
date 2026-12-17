# trace: CMP-014
"""カタログアプリ。--reset の削除対象（商品分類所属・在庫単位・クーポン・商品・商品分類・仕入先）を登録する。"""

from django.apps import AppConfig

RESET_ORDER_PRODUCT_CATEGORY = 110
RESET_ORDER_SKU = 120
RESET_ORDER_COUPON = 130
RESET_ORDER_PRODUCT = 140
RESET_ORDER_CATEGORY = 150
RESET_ORDER_SUPPLIER = 160


class CatalogConfig(AppConfig):
    name = "catalog"
    verbose_name = "カタログ"

    def ready(self) -> None:
        from core import reset

        from .models import Category, Coupon, Product, ProductCategory, Sku, Supplier

        reset.register(RESET_ORDER_PRODUCT_CATEGORY, ProductCategory)
        reset.register(RESET_ORDER_SKU, Sku)
        reset.register(RESET_ORDER_COUPON, Coupon)
        reset.register(RESET_ORDER_PRODUCT, Product)
        reset.register(RESET_ORDER_CATEGORY, Category)
        reset.register(RESET_ORDER_SUPPLIER, Supplier)
