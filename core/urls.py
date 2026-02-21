from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from products.views import admin_dashboard

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    path('admin/dashboard/', admin_dashboard, name='admin_dashboard'),
    
    # Home page
    path('', TemplateView.as_view(template_name='base/home.html'), name='home'),
    
    # Apps
    path('users/', include('users.urls')),
    path('products/', include('products.urls')),
    path('orders/', include('orders.urls')),
    path('affiliates/', include('affiliates.urls')),
    path('wallet/', include('wallet.urls')),
    path('analytics/', include('analytics.urls')),
    
    # Authentication
    path('auth/', include('django.contrib.auth.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
