# orders/urls.py
from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Cart URLs
    path('', views.view_cart, name='view_cart'),  # /orders/
    path('cart/', views.view_cart, name='view_cart'),  # /orders/cart/
    path('cart/count/', views.cart_count, name='cart_count'),  # /orders/cart/count/
    path('cart/sidebar/', views.cart_sidebar, name='cart_sidebar'),  # /orders/cart/sidebar/
    path('cart/add/<uuid:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<uuid:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/<uuid:item_id>/', views.remove_from_cart, name='remove_from_cart'),  # remove_cart_item থেকে remove_from_cart
    path('cart/remove-item/<uuid:item_id>/', views.update_cart_item, name='remove_cart_item'),

    # Checkout URLs
    path('checkout/', views.checkout, name='checkout'),
    path('place-order/', views.place_order, name='place_order'),  # ✅ এই লাইন যোগ করুন
    path('order-confirmation/<uuid:order_id>/', views.order_confirmation, name='order_confirmation'),

    # Order URLs
    path('list/', views.order_list, name='order_list'),  # /orders/list/
    path('orders/', views.order_list, name='order_list_alt'),  # /orders/orders/ (দ্বিতীয় ফাইল থেকে)
    path('history/', views.order_history, name='order_history'),  # /orders/history/
    path('detail/<uuid:order_id>/', views.order_detail, name='order_detail'),
    path('orders/<uuid:order_id>/', views.order_detail, name='order_detail_alt'),  # দ্বিতীয় ফাইল থেকে
    path('cancel/<uuid:order_id>/', views.cancel_order, name='cancel_order'),

    # Vendor order management
    path('vendor/orders/', views.vendor_orders, name='vendor_orders'),
    path('vendor/update/<uuid:order_id>/', views.update_order_status, name='update_order_status'),

    # Delivery Dashboard (দ্বিতীয় ফাইল থেকে)
    path('delivery/dashboard/', views.delivery_dashboard, name='delivery_dashboard'),
    path('delivery/update/<uuid:order_id>/', views.update_delivery_status, name='update_delivery_status'),
]
