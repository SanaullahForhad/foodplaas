# analytics/urls.py
from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('users/', views.user_analytics, name='user_analytics'),
    path('sales/', views.sales_analytics, name='sales_analytics'),
    path('export/', views.export_data, name='export_data'),
]
