from django.urls import path
from . import views

app_name = 'affiliates'

urlpatterns = [
    path('dashboard/', views.affiliate_dashboard, name='dashboard'),
    path('referrals/', views.referral_list, name='referrals'),
    path('commissions/', views.commission_list, name='commissions'),
    path('withdraw/', views.withdraw_request, name='withdraw'),
    path('withdrawals/', views.withdrawal_list, name='withdrawals'),
]
