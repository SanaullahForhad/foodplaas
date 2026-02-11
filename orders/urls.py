# orders/urls.py
from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('cart/', views.view_cart, name='view_cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_cart_item, name='remove_from_cart'),  # নাম পরিবর্তন
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/count/', views.cart_count, name='cart_count'),
    path('cart/sidebar/', views.cart_sidebar, name='cart_sidebar'),
    path('checkout/', views.checkout, name='checkout'),
    path('order-history/', views.order_history, name='order_history'),
    path('place-order/', views.place_order, name='place_order'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),
    path('order/<int:order_id>/cancel/', views.cancel_order, name='cancel_order'),
    path('orders/', views.order_list, name='order_list'),
]
