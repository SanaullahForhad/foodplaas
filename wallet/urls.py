# wallet/urls.py
from django.urls import path
from . import views

app_name = 'wallet'

urlpatterns = [
    path('', views.wallet_detail, name='wallet_detail'),
    path('transactions/', views.transaction_list, name='transaction_list'),
    path('withdraw/', views.withdraw_request, name='withdraw_request'),
    path('deposit/', views.deposit_funds, name='deposit_funds'),
    path('settings/', views.wallet_settings, name='wallet_settings'),
]
