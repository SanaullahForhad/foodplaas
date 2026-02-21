from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    # Main dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('', views.dashboard, name='dashboard_alt'),
    
    # Product analytics
    path('products/', views.product_analytics, name='product_analytics'),
    
    # Sales analytics
    path('sales/', views.sales_analytics, name='sales_analytics'),
    
    # User analytics
    path('users/', views.user_analytics, name='user_analytics'),
    
    # Affiliate analytics
    path('affiliates/', views.affiliate_analytics, name='affiliate_analytics'),
    
    # Exports
    path('export/', views.export_data, name='export_data'),
    path('export/sales/', views.export_sales_report, name='export_sales'),
    path('export/products/', views.export_products_report, name='export_products'),
]
