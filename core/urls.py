# core/urls.py
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from products.views import home_page

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # Home page
    path('', home_page, name='home'),

    # Language
    path('i18n/', include('django.conf.urls.i18n')),

    # Apps
    path('products/', include('products.urls')),
    path('orders/', include('orders.urls')),
    path('users/', include('users.urls')),
    path('affiliates/', include('affiliates.urls')),
    path('wallet/', include('wallet.urls')),
    path('analytics/', include('analytics.urls')),
]

# Debug mode static and media files
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom error handlers (if views exist)
try:
    from core.views import handler404, handler500
    handler404 = handler404
    handler500 = handler500
except ImportError:
    # Let Django use default error handlers
    pass
