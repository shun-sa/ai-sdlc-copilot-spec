# trace: CMP-014
"""仕入先・商品分類・商品・商品分類所属・在庫単位・クーポン（DES-003）。"""

from __future__ import annotations

from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Length
from django.db.models.lookups import LessThanOrEqual


class Supplier(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)

    class Meta:
        db_table = "catalog_supplier"


class Category(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=50)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    depth = models.SmallIntegerField()
    display_order = models.SmallIntegerField(default=0)

    class Meta:
        db_table = "catalog_category"
        constraints = [
            models.UniqueConstraint(
                fields=["parent", "name"], name="catalog_category_parent_name_uniq", nulls_distinct=False
            ),
            models.CheckConstraint(condition=Q(depth__gte=1, depth__lte=3), name="catalog_category_depth_check"),
            models.CheckConstraint(
                condition=Q(display_order__gte=0, display_order__lte=999),
                name="catalog_category_display_order_check",
            ),
        ]


class Product(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    is_published = models.BooleanField(default=True)
    registered_at = models.DateTimeField()

    class Meta:
        db_table = "catalog_product"
        indexes = [
            models.Index(fields=["is_published", "-registered_at", "-id"], name="catalog_product_pub_new_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=LessThanOrEqual(Length("description"), 2000),
                name="catalog_product_description_length_check",
            ),
        ]


class ProductCategory(models.Model):
    id = models.BigAutoField(primary_key=True)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="product_categories")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="product_categories")

    class Meta:
        db_table = "catalog_productcategory"
        constraints = [
            models.UniqueConstraint(fields=["product", "category"], name="catalog_productcategory_uniq"),
        ]


class Sku(models.Model):
    id = models.BigAutoField(primary_key=True)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="skus")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="skus")
    sku = models.CharField(max_length=32, unique=True)
    spec_name = models.CharField(max_length=50)
    price = models.IntegerField()
    stock_quantity = models.IntegerField()
    updated_at = models.DateTimeField()

    class Meta:
        db_table = "catalog_sku"
        constraints = [
            models.CheckConstraint(condition=Q(price__gte=0, price__lte=9999999), name="catalog_sku_price_check"),
            models.CheckConstraint(
                condition=Q(stock_quantity__gte=0, stock_quantity__lte=99999), name="catalog_sku_stock_check"
            ),
        ]


class Coupon(models.Model):
    DISCOUNT_FIXED = "fixed"
    DISCOUNT_PERCENT = "percent"
    DISCOUNT_CHOICES = [(DISCOUNT_FIXED, "定額"), (DISCOUNT_PERCENT, "定率")]

    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=50)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_CHOICES)
    discount_value = models.IntegerField()
    minimum_amount = models.IntegerField(default=0)
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()

    class Meta:
        db_table = "catalog_coupon"
        constraints = [
            models.CheckConstraint(condition=Q(valid_from__lte=F("valid_to")), name="catalog_coupon_period_check"),
            models.CheckConstraint(
                condition=(
                    Q(discount_type="percent", discount_value__gte=1, discount_value__lte=100)
                    | Q(discount_type="fixed", discount_value__gte=1, discount_value__lte=9999999)
                ),
                name="catalog_coupon_discount_check",
            ),
            models.CheckConstraint(
                condition=Q(minimum_amount__gte=0, minimum_amount__lte=9999999),
                name="catalog_coupon_minimum_check",
            ),
        ]
