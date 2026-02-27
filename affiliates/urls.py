# affiliates/urls.py
from django.urls import path
from . import views

app_name = 'affiliates'

urlpatterns = [
    # Dashboard
    path('dashboard/', views.affiliate_dashboard, name='dashboard'),
    path('register/', views.affiliate_register, name='register'),

    # Referral links
    path('generate-link/', views.generate_referral_link, name='generate_referral_link'),
    path('my-links/', views.my_referral_links, name='my_referral_links'),
    
    # Referrals
    path('referrals/', views.referral_list, name='referral_list'),
    path('referrals/<uuid:referral_id>/', views.referral_detail, name='referral_detail'),
    
    # Commissions
    path('commissions/', views.commission_list, name='commission_list'),
    path('commissions/<uuid:commission_id>/', views.commission_detail, name='commission_detail'),
    
    # Withdrawals
    path('withdraw/', views.withdraw_funds, name='withdraw_funds'),
    path('withdrawals/', views.withdrawal_list, name='withdrawal_list'),
    path('withdrawal/<uuid:request_id>/', views.withdrawal_detail, name='withdrawal_detail'),
    
    # Stats
    path('stats/', views.referral_stats, name='referral_stats'),
    
    # API endpoints
    path('api/stats/', views.get_affiliate_stats, name='get_affiliate_stats'),
    path('api/commissions/', views.get_commissions_json, name='get_commissions_json'),

]
