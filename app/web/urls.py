# trace: IF-028
"""画面ルーティング（IF-028 の画面URL）。更新はすべて POST。"""

from django.urls import path

from .views import admin, auth, orders, shop

app_name = "web"

urlpatterns = [
    path("", shop.product_list, name="product-list"),
    path("products/<str:product_id>/", shop.product_detail, name="product-detail"),
    path("products/<str:product_id>/cart-items", shop.add_to_cart, name="product-cart-items"),
    path("register/", auth.register_view, name="register"),
    path("login/", auth.login_view, name="login"),
    path("logout/", auth.logout_view, name="logout"),
    path("cart/", shop.cart_view, name="cart"),
    path("cart/items/<str:cart_item_id>/quantity", shop.change_quantity, name="cart-item-quantity"),
    path("cart/items/<str:cart_item_id>/delete", shop.remove_item, name="cart-item-delete"),
    path("cart/coupon", shop.apply_coupon, name="cart-coupon"),
    path("cart/coupon/delete", shop.remove_coupon, name="cart-coupon-delete"),
    path("checkout/", orders.checkout, name="checkout"),
    path("orders/", orders.order_list, name="order-list"),
    path("orders/<str:order_id>/", orders.order_detail, name="order-detail"),
    path("orders/<str:order_id>/complete/", orders.order_complete, name="order-complete"),
    path("orders/<str:order_id>/payment/", orders.payment, name="order-payment"),
    path("orders/<str:order_id>/cancel", orders.cancel_order, name="order-cancel"),
    path("admin/skus/", admin.sku_list, name="admin-skus"),
    path("admin/orders/", admin.order_list, name="admin-orders"),
    path("admin/orders/<str:order_id>/", admin.order_detail, name="admin-order-detail"),
    path("admin/orders/<str:order_id>/shipment", admin.ship, name="admin-order-shipment"),
    path("admin/orders/<str:order_id>/delivery", admin.deliver, name="admin-order-delivery"),
    path("admin/orders/<str:order_id>/cancel", admin.cancel, name="admin-order-cancel"),
]
