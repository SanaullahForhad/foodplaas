from django.urls import path
from . import views

app_name = 'wallet'

urlpatterns = [
    path('', views.wallet_dashboard, name='wallet'),
    path('transactions/', views.transaction_list, name='transactions'),
    path('withdraw/', views.withdraw_request, name='withdraw_request'),
    path('withdrawals/', views.withdrawal_list, name='withdrawal_list'),
]
