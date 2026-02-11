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
    
    # Authentication
    path('login/', auth_views.LoginView.as_view(
        template_name='users/login.html',
        redirect_authenticated_user=True
    ), name='login'),
    
    path('logout/', auth_views.LogoutView.as_view(
        next_page='/'
    ), name='logout'),
    
    # Profile and Dashboard
    path('profile/', views.profile, name='profile'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Account Settings
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/change-password/', views.change_password, name='change_password'),
    path('profile/address/', views.address_book, name='address_book'),
    
    # Notifications and Wishlist
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/count/', views.notification_count, name='notification_count'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/count/', views.wishlist_count, name='wishlist_count'),
    
    # Analytics (Admin only)
    path('analytics/', views.analytics_dashboard, name='analytics_dashboard'),
    path('analytics/export/', views.analytics_export, name='analytics_export'),

    path('password-reset/',
     auth_views.PasswordResetView.as_view(
         template_name='users/password_reset.html',
         email_template_name='users/password_reset_email.html',
         subject_template_name='users/password_reset_subject.txt'
     ),
     name='password_reset'),

     path('password-reset/done/',
     auth_views.PasswordResetDoneView.as_view(
         template_name='users/password_reset_done.html'
     ),
     name='password_reset_done'),

     path('password-reset-confirm/<uidb64>/<token>/',
     auth_views.PasswordResetConfirmView.as_view(
         template_name='users/password_reset_confirm.html'
     ),
     name='password_reset_confirm'),

     path('password-reset-complete/',
     auth_views.PasswordResetCompleteView.as_view(
         template_name='users/password_reset_complete.html'
     ),
     name='password_reset_complete'),
]
