# affiliates/urls.py
from django.urls import path
from . import views

app_name = 'affiliates'

urlpatterns = [
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Referrals
    path('referrals/', views.referral_list, name='referral_list'),
    
    # Commissions
    path('commissions/', views.commission_list, name='commission_list'),
    
    # Withdrawals
    path('withdraw/', views.withdraw_funds, name='withdraw_funds'),
    
    # Statistics
    path('stats/', views.referral_stats, name='referral_stats'),
    
    # Referral Links
    path('referral-link/', views.generate_referral_link, name='generate_referral_link'),
]
