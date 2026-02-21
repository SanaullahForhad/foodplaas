from django.urls import path
from . import views

app_name = 'affiliates'

urlpatterns = [
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Referrals
    path('referrals/', views.referral_list, name='referral_list'),
    path('referrals/<uuid:referral_id>/', views.referral_detail, name='referral_detail'),
    path('referrals/stats/', views.referral_stats, name='referral_stats'),
    
    # Commissions
    path('commissions/', views.commission_list, name='commission_list'),
    path('commissions/<uuid:commission_id>/', views.commission_detail, name='commission_detail'),
    
    # Withdrawals
    path('withdraw/', views.withdraw_funds, name='withdraw'),
    path('withdrawals/', views.withdrawal_list, name='withdrawal_list'),
    path('stats/', views.referral_stats, name='referral_stats'),
    path('generate-link/', views.generate_referral_link, name='generate_referral_link'),

]
