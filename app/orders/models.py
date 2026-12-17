# trace: CMP-014
"""注文・注文明細・配送先・決済記録・注文状態履歴（DES-003）。"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import F, Q

ORDER_STATUSES = ["created", "paid", "shipped", "delivered", "cancelled"]

# 注文状態履歴として許す（変更前, 変更後）の組（機能要件 8.1 の遷移表）
ALLOWED_TRANSITIONS = [
    (None, "created"),
    ("created", "paid"),
    ("created", "cancelled"),
    ("paid", "cancelled"),
    ("paid", "shipped"),
    ("shipped", "delivered"),
]


class Order(models.Model):
    STATUS_CREATED = "created"
    STATUS_PAID = "paid"
    STATUS_SHIPPED = "shipped"
    STATUS_DELIVERED = "delivered"
    STATUS_CANCELLED = "cancelled"

    id = models.BigAutoField(primary_key=True)
    order_number = models.CharField(max_length=11, unique=True)
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=10)
    coupon = models.ForeignKey("catalog.Coupon", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    coupon_code = models.CharField(max_length=20, null=True, blank=True)
    discount_type = models.CharField(max_length=10, null=True, blank=True)
    discount_value = models.IntegerField(null=True, blank=True)
    subtotal = models.BigIntegerField()
    discount_amount = models.BigIntegerField()
    discounted_subtotal = models.BigIntegerField()
    shipping_fee = models.BigIntegerField()
    tax_amount = models.BigIntegerField()
    total = models.BigIntegerField()
    ordered_at = models.DateTimeField()
    paid_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    tracking_number = models.CharField(max_length=30, null=True, blank=True)

    class Meta:
        db_table = "orders_order"
        indexes = [
            models.Index(fields=["buyer", "-ordered_at", "-order_number"], name="orders_order_buyer_idx"),
            models.Index(fields=["-ordered_at", "-order_number"], name="orders_order_ordered_idx"),
            models.Index(fields=["status"], name="orders_order_status_idx"),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(order_number__regex=r"^PO-[0-9]{8}$"), name="orders_order_number_check"),
            models.CheckConstraint(condition=Q(status__in=ORDER_STATUSES), name="orders_order_status_check"),
            models.CheckConstraint(
                condition=Q(
                    subtotal__gte=0,
                    discount_amount__gte=0,
                    discounted_subtotal__gte=0,
                    shipping_fee__in=[0, 500],
                    tax_amount__gte=0,
                    total__gte=0,
                    discount_amount__lte=F("subtotal"),
                    discounted_subtotal=F("subtotal") - F("discount_amount"),
                    total=F("discounted_subtotal") + F("shipping_fee") + F("tax_amount"),
                ),
                name="orders_order_amounts_check",
            ),
            models.CheckConstraint(
                condition=(
                    Q(coupon__isnull=False, coupon_code__isnull=False, discount_type__isnull=False,
                      discount_value__isnull=False)
                    | Q(coupon__isnull=True, coupon_code__isnull=True, discount_type__isnull=True,
                        discount_value__isnull=True, discount_amount=0)
                ),
                name="orders_order_coupon_copy_check",
            ),
            models.CheckConstraint(
                condition=(
                    Q(status="created", paid_at__isnull=True, shipped_at__isnull=True, delivered_at__isnull=True,
                      cancelled_at__isnull=True, tracking_number__isnull=True)
                    | Q(status="paid", paid_at__isnull=False, shipped_at__isnull=True, delivered_at__isnull=True,
                        cancelled_at__isnull=True, tracking_number__isnull=True)
                    | Q(status="shipped", paid_at__isnull=False, shipped_at__isnull=False,
                        delivered_at__isnull=True, cancelled_at__isnull=True)
                    | Q(status="delivered", paid_at__isnull=False, shipped_at__isnull=False,
                        delivered_at__isnull=False, cancelled_at__isnull=True)
                    | Q(status="cancelled", cancelled_at__isnull=False, shipped_at__isnull=True,
                        delivered_at__isnull=True, tracking_number__isnull=True)
                ),
                name="orders_order_status_dates_check",
            ),
        ]


class OrderItem(models.Model):
    id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    sku = models.ForeignKey("catalog.Sku", on_delete=models.PROTECT, related_name="+")
    line_no = models.SmallIntegerField()
    sku_code = models.CharField(max_length=32, db_column="sku")
    product_name = models.CharField(max_length=100)
    spec_name = models.CharField(max_length=50)
    unit_price = models.IntegerField()
    quantity = models.SmallIntegerField()
    line_amount = models.BigIntegerField()

    class Meta:
        db_table = "orders_orderitem"
        constraints = [
            models.UniqueConstraint(fields=["order", "sku"], name="orders_orderitem_order_sku_uniq"),
            models.UniqueConstraint(fields=["order", "line_no"], name="orders_orderitem_order_line_uniq"),
            models.CheckConstraint(
                condition=Q(quantity__gte=1, quantity__lte=10), name="orders_orderitem_quantity_check"
            ),
            models.CheckConstraint(
                condition=Q(line_amount=F("unit_price") * F("quantity")), name="orders_orderitem_line_amount_check"
            ),
        ]


class ShippingAddress(models.Model):
    id = models.BigAutoField(primary_key=True)
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="shipping_address")
    recipient_name = models.CharField(max_length=50)
    postal_code = models.CharField(max_length=7)
    prefecture_code = models.CharField(max_length=2)
    address1 = models.CharField(max_length=100)
    address2 = models.CharField(max_length=100, null=True, blank=True)
    phone_number = models.CharField(max_length=11)

    class Meta:
        db_table = "orders_shippingaddress"
        constraints = [
            models.CheckConstraint(
                condition=Q(postal_code__regex=r"^[0-9]{7}$"), name="orders_shippingaddress_postal_check"
            ),
            models.CheckConstraint(
                condition=Q(prefecture_code__regex=r"^(0[1-9]|[1-3][0-9]|4[0-7])$"),
                name="orders_shippingaddress_prefecture_check",
            ),
            models.CheckConstraint(
                condition=Q(phone_number__regex=r"^[0-9]{10,11}$"), name="orders_shippingaddress_phone_check"
            ),
        ]


class PaymentRecord(models.Model):
    RESULT_APPROVED = "approved"
    RESULT_DECLINED = "declined"
    RESULT_ERROR = "error"

    id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    result = models.CharField(max_length=10)
    amount = models.BigIntegerField()
    transaction_ref = models.CharField(max_length=21, null=True, blank=True)
    processed_at = models.DateTimeField()

    class Meta:
        db_table = "orders_paymentrecord"
        constraints = [
            models.UniqueConstraint(
                fields=["order"], condition=Q(result="approved"), name="orders_paymentrecord_one_approved"
            ),
            models.CheckConstraint(
                condition=Q(result__in=["approved", "declined", "error"]), name="orders_paymentrecord_result_check"
            ),
            models.CheckConstraint(
                condition=Q(result="approved", transaction_ref__isnull=False)
                | Q(result__in=["declined", "error"], transaction_ref__isnull=True),
                name="orders_paymentrecord_ref_check",
            ),
        ]


class OrderStatusHistory(models.Model):
    id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=10, null=True, blank=True)
    to_status = models.CharField(max_length=10)
    changed_at = models.DateTimeField()
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    actor_role = models.CharField(max_length=10)

    class Meta:
        db_table = "orders_orderstatushistory"
        constraints = [
            models.UniqueConstraint(
                fields=["order"], condition=Q(from_status__isnull=True), name="orders_history_one_initial"
            ),
            models.CheckConstraint(
                condition=(
                    Q(from_status__isnull=True, to_status="created")
                    | Q(from_status="created", to_status="paid")
                    | Q(from_status="created", to_status="cancelled")
                    | Q(from_status="paid", to_status="cancelled")
                    | Q(from_status="paid", to_status="shipped")
                    | Q(from_status="shipped", to_status="delivered")
                ),
                name="orders_history_transition_check",
            ),
            models.CheckConstraint(
                condition=Q(actor_role__in=["buyer", "admin"]), name="orders_history_actor_role_check"
            ),
        ]
