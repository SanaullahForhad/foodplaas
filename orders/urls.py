# orders/urls.py
from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Cart URLs
    path('', views.view_cart, name='view_cart'),  # /orders/
    path('cart/', views.view_cart, name='view_cart_alt'),  # /orders/cart/ (ঐচ্ছিক)
    path('cart/count/', views.cart_count, name='cart_count'),  # /orders/cart/count/
    path('cart/sidebar/', views.cart_sidebar, name='cart_sidebar'),  # /orders/cart/sidebar/
    path('cart/add/<uuid:product_id>/', views.add_to_cart, name='add_to_cart'),  # /orders/cart/add/<uuid>/
    path('cart/update/<uuid:item_id>/', views.update_cart_item, name='update_cart_item'),  # /orders/cart/update/<uuid>/
    path('cart/remove/<uuid:item_id>/', views.remove_from_cart, name='remove_from_cart'),  # /orders/cart/remove/<uuid>/
    
    # Checkout URLs
    path('checkout/', views.checkout, name='checkout'),  # /orders/checkout/
    path('place-order/', views.place_order, name='place_order'),  # /orders/place-order/
    path('order-confirmation/<uuid:order_id>/', views.order_confirmation, name='order_confirmation'),  # /orders/order-confirmation/<uuid>/

    # Order URLs
    path('list/', views.order_list, name='order_list'),  # /orders/list/
    path('history/', views.order_history, name='order_history'),  # /orders/history/
    path('detail/<uuid:order_id>/', views.order_detail, name='order_detail'),  # /orders/detail/<uuid>/
    path('cancel/<uuid:order_id>/', views.cancel_order, name='cancel_order'),  # /orders/cancel/<uuid>/

    # Vendor order management
    path('vendor/orders/', views.vendor_orders, name='vendor_orders'),  # /orders/vendor/orders/
    path('vendor/update/<uuid:order_id>/', views.update_order_status, name='update_order_status'),  # /orders/vendor/update/<uuid>/

    # Delivery Dashboard
    path('delivery/dashboard/', views.delivery_dashboard, name='delivery_dashboard'),  # /orders/delivery/dashboard/
    path('delivery/update/<uuid:order_id>/', views.update_delivery_status, name='update_delivery_status'),  # /orders/delivery/update/<uuid>/
]
