"""
Django settings for foodplaas project.
"""

from pathlib import Path
import os
from django.utils.translation import gettext_lazy as _

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-your-secret-key-here-change-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0', '', '*']

# Application definition
INSTALLED_APPS = [
    'jazzmin',  # Must be before django.contrib.admin
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sites',
    # Third party apps
    'rest_framework',
    'corsheaders',
    'django_filters',
    'mathfilters',
    # Local apps
    'users',
    'products',
    'orders',
    'wallet',
    'affiliates',
    'analytics',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'affiliates.middleware.ReferralMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.currency_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en'
TIME_ZONE = 'Asia/Kuwait'
USE_I18N = True
USE_L10N = True
USE_TZ = True

LANGUAGES = [
    ('en', _('English')),
    ('ar', _('Arabic')),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom user model
AUTH_USER_MODEL = 'users.User'

# Login URLs
LOGIN_URL = 'users:login'
LOGIN_REDIRECT_URL = 'users:dashboard_redirect'
LOGOUT_REDIRECT_URL = 'home'

# ============================================
# CURRENCY SETTINGS
# ============================================
CURRENCY_CODE = 'KWD'
CURRENCY_SYMBOL = 'KD'
CURRENCY_PLACEMENT = 'before'  # 'before' or 'after'

# ============================================
# JAZZMIN ADMIN CONFIGURATION
# ============================================
JAZZMIN_SETTINGS = {
    # Title of the window
    "site_title": "Foodplaas Admin",
    "site_header": "Foodplaas",
    "site_brand": "Foodplaas Admin",
    "site_logo": None,
    "welcome_sign": "Welcome to Foodplaas Admin",
    "copyright": "Foodplaas Ltd",
    "search_model": ["users.User", "products.Product"],

    # Top menu links
    "topmenu_links": [
        {"name": "Home", "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "View Site", "url": "/", "new_window": True},
    ],

    # User menu links
    "usermenu_links": [
        {"name": "Support", "url": "https://github.com/farridav/django-jazzmin/issues", "new_window": True},
        {"model": "users.user"}
    ],

    # Sidebar configuration
    "navigation_expanded": True,
    "show_sidebar": True,
    "hide_apps": [],
    "hide_models": [],
    "order_with_respect_to": ["users", "products", "orders", "wallet", "affiliates"],

    # Icons
    "icons": {
        "users.User": "fas fa-user",
        "users.UserProfile": "fas fa-id-card",
        "products.Category": "fas fa-tags",
        "products.Product": "fas fa-shopping-basket",
        "products.ProductImage": "fas fa-image",
        "products.ProductReview": "fas fa-star",
        "orders.Order": "fas fa-shopping-cart",
        "orders.OrderItem": "fas fa-box",
        "affiliates.Referral": "fas fa-user-friends",
        "affiliates.AffiliateSettings": "fas fa-cog",
        "affiliates.Commission": "fas fa-percentage",
        "affiliates.Withdrawal": "fas fa-hand-holding-usd",
        "wallet.Wallet": "fas fa-wallet",
        "wallet.Transaction": "fas fa-exchange-alt",
        "wallet.WithdrawalRequest": "fas fa-download",
    },

    # ============= CRITICAL FIX - FORCE LIGHT MODE =============
    "theme": "litera",
    "theme_mode": "light",               # ফোর্স লাইট মোড
    "default_theme": "litera",
    "default_theme_mode": "light",
    "dark_mode_theme": None,
    "show_ui_builder": False,

    # ============= Custom Links =============
    "custom_links": {
        "products": [
            {"name": "🎯 Category Manager", "url": "/products/admin/categories/", "icon": "fas fa-tags", "permissions": ["products.view_category"]},
            {"name": "➕ Add Category", "url": "/products/admin/categories/add/", "icon": "fas fa-plus-circle", "permissions": ["products.add_category"]},
            {"name": "📊 Product Analytics", "url": "/analytics/products/", "icon": "fas fa-chart-pie", "permissions": ["products.view_product"]}
        ],
        "orders": [
            {"name": "📊 Sales Analytics", "url": "/analytics/dashboard/", "icon": "fas fa-chart-line", "permissions": ["orders.view_order"]},
            {"name": "🚚 Delivery Status", "url": "/orders/delivery/dashboard/", "icon": "fas fa-truck", "permissions": ["orders.view_order"]}
        ],
        "affiliates": [
            {"name": "💰 Commission Settings", "url": "/admin/affiliates/affiliatesettings/", "icon": "fas fa-coins", "permissions": ["affiliates.view_affiliatesettings"]},
            {"name": "📈 Affiliate Dashboard", "url": "/affiliates/dashboard/", "icon": "fas fa-chart-bar", "permissions": ["affiliates.view_referral"]}
        ],
        "wallet": [
            {"name": "💳 Pending Payouts", "url": "/wallet/admin/payouts/", "icon": "fas fa-clock", "permissions": ["wallet.view_transaction"]}
        ]
    },

    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",
    "related_modal_active": False,
    "custom_css": None,
    "custom_js": None,

    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {
        "users.User": "collapsible",
        "products.Product": "horizontal_tabs",
        "orders.Order": "carousel"
    },
}

# ============================================
# JAZZMIN UI TWEAKS - FINAL FIX
# ============================================

JAZZMIN_UI_TWEAKS = {
    # Navbar - সম্পূর্ণ লাইট
    "navbar": "navbar-light bg-white",
    "navbar_small_text": False,
    "navbar_fixed": True,
    "navbar_classes": "navbar-light bg-white",  # অতিরিক্ত নিশ্চয়তা

    # Sidebar - সম্পূর্ণ লাইট (ফোর্স করে লাইট করছি)
    "sidebar": "sidebar-light-primary",
    "sidebar_small_text": False,
    "sidebar_fixed": True,
    "sidebar_classes": "sidebar-light-primary",  # অতিরিক্ত নিশ্চয়তা

    # Footer
    "footer_small_text": False,
    "footer_fixed": False,
    "footer_classes": "bg-light",

    # Body
    "body_small_text": False,
    "body_classes": "bg-light",

    # Brand
    "brand_small_text": False,
    "brand_colour": "navbar-success",
    "brand_classes": "text-dark",

    # Accent
    "accent": "accent-primary",

    # Layout
    "layout_boxed": False,
    "no_navbar_border": True,

    # Sidebar nav options
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": False,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_flat_style": False,

    # Theme
    "theme": "litera",
    "dark_mode_theme": None,
    "default_theme": "litera",
    "default_theme_mode": "light",

    # Buttons
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success"
    },

    # Dark mode completely disabled
    "dark_mode_theme": None,
    "use_google_fonts": True,
    "show_ui_builder": False,
}

# ============================================
# LOGOUT SETTINGS
# ============================================
LOGOUT_ON_GET = True

# ============================================
# CORS SETTINGS
# ============================================
CORS_ALLOWED_ORIGINS = [
    "http://localhost:8001",
    "http://127.0.0.1:8001",
]

# ============================================
# SITE DOMAIN SETTINGS
# ============================================
SITE_DOMAIN = '127.0.0.1:8001'
SITE_PROTOCOL = 'http'
SITE_URL = f"{SITE_PROTOCOL}://{SITE_DOMAIN}"

# ============================================
# REST FRAMEWORK SETTINGS
# ============================================
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20
}

# ============================================
# EMAIL SETTINGS - Mailtrap
# ============================================
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
EMAIL_HOST = 'smtp.mailtrap.io'
EMAIL_PORT = 2525
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-mailtrap-username'
EMAIL_HOST_PASSWORD = 'your-mailtrap-password'

# ============================================
# SECURITY SETTINGS (update for production)
# ============================================
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# ============================================
# SITE ID
# ============================================
SITE_ID = 1
