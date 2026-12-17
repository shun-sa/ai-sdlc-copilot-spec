# trace: IF-001
"""Web API の URL（ベースパス /api、管理者用 /api/admin。小文字・ハイフン区切り・末尾スラッシュなし）。"""

from django.urls import path, re_path

from . import views

urlpatterns = [
    path("auth/register", views.RegisterView.as_view(), name="api-register"),
    path("auth/login", views.LoginView.as_view(), name="api-login"),
    path("auth/logout", views.LogoutView.as_view(), name="api-logout"),
    path("auth/me", views.MeView.as_view(), name="api-me"),
    path("categories", views.CategoriesView.as_view(), name="api-categories"),
    path("products", views.ProductsView.as_view(), name="api-products"),
    path("products/<str:product_id>", views.ProductDetailView.as_view(), name="api-product"),
    path("cart", views.CartView.as_view(), name="api-cart"),
    path("cart/items", views.CartItemsView.as_view(), name="api-cart-items"),
    path("cart/items/<str:cart_item_id>", views.CartItemView.as_view(), name="api-cart-item"),
    path("cart/coupon", views.CouponView.as_view(), name="api-cart-coupon"),
    path("orders", views.OrdersView.as_view(), name="api-orders"),
    path("orders/<str:order_id>", views.OrderDetailView.as_view(), name="api-order"),
    path("orders/<str:order_id>/payment", views.PaymentView.as_view(), name="api-order-payment"),
    path("orders/<str:order_id>/cancel", views.OrderCancelView.as_view(), name="api-order-cancel"),
    path("admin/skus", views.AdminSkusView.as_view(), name="api-admin-skus"),
    path("admin/orders", views.AdminOrdersView.as_view(), name="api-admin-orders"),
    path("admin/orders/<str:order_id>", views.AdminOrderDetailView.as_view(), name="api-admin-order"),
    path("admin/orders/<str:order_id>/shipment", views.AdminShipmentView.as_view(), name="api-admin-shipment"),
    path("admin/orders/<str:order_id>/delivery", views.AdminDeliveryView.as_view(), name="api-admin-delivery"),
    path("admin/orders/<str:order_id>/cancel", views.AdminCancelView.as_view(), name="api-admin-cancel"),
    re_path(r"^.*$", views.UndefinedView.as_view(), name="api-undefined"),
]
