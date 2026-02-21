# wallet/urls.py
from django.urls import path
from . import views

app_name = 'wallet'

urlpatterns = [
    # Wallet URLs
    path('', views.wallet_detail, name='wallet_detail'),
    path('detail/', views.wallet_detail, name='wallet_detail_alt'),  # /wallet/detail/

    # Transaction URLs
    path('transactions/', views.transaction_history, name='transaction_list'),
    # path('transactions/<uuid:transaction_id>/', views.transaction_detail, name='transaction_detail'),  # এই লাইনটি কমেন্ট করে দিন

    # Withdrawal URLs
    path('withdraw/', views.withdraw_request, name='withdraw_request'),
    path('withdrawals/', views.withdrawal_list, name='withdrawal_list'),
    path('withdrawal/<uuid:request_id>/', views.withdrawal_detail, name='withdrawal_detail'),
    path('withdrawal/<uuid:request_id>/cancel/', views.cancel_withdrawal, name='cancel_withdrawal'),
    path('withdraw/', views.withdraw_request, name='withdraw'),

    # Deposit URLs
    path('deposit/', views.deposit_funds, name='deposit_funds'),
    path('deposit/callback/', views.deposit_callback, name='deposit_callback'),

    # Commission URLs
    path('commissions/', views.commission_list, name='commission_list'),

    # API endpoints for AJAX
    path('api/balance/', views.get_balance, name='get_balance'),
    path('api/transactions/', views.get_transactions_json, name='get_transactions_json'),

    # Admin URLs (staff only)
    path('admin/withdrawals/', views.admin_withdrawal_list, name='admin_withdrawal_list'),
    path('admin/withdrawal/<uuid:request_id>/process/', views.process_withdrawal, name='process_withdrawal'),
    path('admin/withdrawal/<uuid:request_id>/approve/', views.approve_withdrawal, name='approve_withdrawal'),
    path('admin/withdrawal/<uuid:request_id>/reject/', views.reject_withdrawal, name='reject_withdrawal'),
    path('admin/payouts/', views.admin_payout_list, name='admin_payout_list'),
    path('admin/payouts/process/', views.process_payouts, name='process_payouts'),
]
