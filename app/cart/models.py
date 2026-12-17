# trace: CMP-014
"""カート・カート明細（DES-003）。"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q


class Cart(models.Model):
    STATUS_ACTIVE = "active"
    STATUS_ORDERED = "ordered"
    STATUS_CHOICES = [(STATUS_ACTIVE, "利用中"), (STATUS_ORDERED, "注文済")]

    id = models.BigAutoField(primary_key=True)
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="carts")
    coupon = models.ForeignKey("catalog.Coupon", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    ordered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "cart_cart"
        constraints = [
            models.UniqueConstraint(
                fields=["buyer"], condition=Q(status="active"), name="cart_cart_one_active_per_buyer"
            ),
            models.CheckConstraint(condition=Q(status__in=["active", "ordered"]), name="cart_cart_status_check"),
            models.CheckConstraint(
                condition=Q(status="ordered", ordered_at__isnull=False) | Q(status="active", ordered_at__isnull=True),
                name="cart_cart_ordered_at_check",
            ),
        ]


class CartItem(models.Model):
    id = models.BigAutoField(primary_key=True)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    sku = models.ForeignKey("catalog.Sku", on_delete=models.PROTECT, related_name="+")
    quantity = models.SmallIntegerField()
    added_at = models.DateTimeField()

    class Meta:
        db_table = "cart_cartitem"
        constraints = [
            models.UniqueConstraint(fields=["cart", "sku"], name="cart_cartitem_cart_sku_uniq"),
            models.CheckConstraint(condition=Q(quantity__gte=1, quantity__lte=10), name="cart_cartitem_quantity_check"),
        ]
