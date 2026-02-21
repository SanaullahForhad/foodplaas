# users/urls.py
from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

app_name = 'users'

urlpatterns = [
    # Registration
    path('register/', views.register, name='register'),
    path('vendor/register/', views.vendor_register, name='vendor_register'),
    path('affiliate/register/', views.affiliate_register, name='affiliate_register'),
    path('affiliate/withdraw/', views.withdraw_request, name='withdraw'),
    path('referrals/', views.referral_list, name='referrals'),
    # Authentication
    path('login/', auth_views.LoginView.as_view(
        template_name='users/login.html',
        redirect_authenticated_user=True
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Password Reset
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='users/password_reset.html'
    ), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='users/password_reset_done.html'
    ), name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(
             template_name='users/password_reset_confirm.html'
         ), name='password_reset_confirm'),
    path('password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(
             template_name='users/password_reset_complete.html'
         ), name='password_reset_complete'),

    # Profile and Dashboard
    path('profile/', views.profile, name='profile'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('vendor/status/', views.vendor_registration_status, name='vendor_status'),
    path('vendor/dashboard/', views.vendor_dashboard, name='vendor_dashboard'),
    path('wallet/withdraw/', views.withdraw_request, name='withdraw'),

    # 🔔 Notifications
    path('notifications/', views.notification_list, name='notifications'),
    path('notifications/<uuid:notification_id>/', views.notification_detail, name='notification_detail'),
    path('notifications/mark-read/<uuid:notification_id>/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', views.mark_all_read, name='mark_all_read'),
    path('notifications/count/', views.notification_count, name='notification_count'),

    # Account Settings
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/change-password/', views.change_password, name='change_password'),
    path('profile/address/', views.address_book, name='address_book'),
    
    # 🔴 নতুন URL যোগ করা হলো - অ্যাকাউন্ট ডিঅ্যাক্টিভেট করার জন্য
    path('profile/deactivate/', views.deactivate_account, name='deactivate_account'),

    # Analytics (Admin only)
    path('analytics/', views.analytics_dashboard, name='analytics_dashboard'),
    path('analytics/export/', views.analytics_export, name='analytics_export'),

]
