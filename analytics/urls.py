from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('dashboard/', views.analytics_dashboard, name='dashboard'),
    path('sales/', views.sales_analytics, name='sales'),
    path('products/', views.product_analytics, name='products'),
    path('affiliates/', views.affiliate_analytics, name='affiliates'),
]
