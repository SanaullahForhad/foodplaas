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

    # Title on the login screen
    "site_header": "Foodplaas",

    # Text on the brand
    "site_brand": "Foodplaas",

    # Logo for your site, must be present in static files, used for brand on top left
    "site_logo": "images/logo.png",

    # Logo for login form
    "login_logo": None,

    # Logo for login form in dark themes
    "login_logo_dark": None,

    # CSS classes that are applied to the logo
    "site_logo_classes": "img-circle",

    # Relative path to a favicon for your site, will default to site_logo if absent
    "site_icon": None,

    # Welcome text on the login screen
    "welcome_sign": "Welcome to Foodplaas Admin",

    # Copyright on the footer
    "copyright": "Foodplaas Ltd.",

    # List of model admins to search from the search bar, search bar omitted if excluded
    "search_model": ["users.User", "products.Product"],

    # Field name on user model that contains avatar image
    "user_avatar": None,

    # ============= Top Menu Links =============
    "topmenu_links": [
        # Url that gets reversed (Permissions can be added)
        {"name": "Home", "url": "admin:index", "permissions": ["auth.view_user"]},

        # external url that opens in a new window
        {"name": "Site", "url": "/", "new_window": True},

        # Custom admin URL
        {"name": "Category Manager", "url": "/products/admin/categories/", "new_window": False, "icon": "fas fa-tags"},
    ],

    # ============= User Menu Links =============
    "usermenu_links": [
        {"name": "Support", "url": "https://github.com/farridav/django-jazzmin/issues", "new_window": True},
    ],

    # ============= Sidebar Configuration =============
    "show_sidebar": True,
    "navigation_expanded": True,

    # Hide these apps when generating side menu
    "hide_apps": [],

    # Hide these models when generating side menu
    "hide_models": [],

    # Order of apps/models
    "order_with_respect_to": ["users", "products", "orders", "wallet", "affiliates", "analytics"],

    # ============= Icons =============
    # Icons that are used for various apps and models
    "icons": {
        # Users app
        "users.User": "fas fa-user",
        "users.UserProfile": "fas fa-id-card",

        # Products app
        "products.Category": "fas fa-tags",
        "products.Product": "fas fa-shopping-basket",
        "products.ProductImage": "fas fa-image",
        "products.ProductReview": "fas fa-star",

        # Orders app
        "orders.Order": "fas fa-shopping-cart",
        "orders.OrderItem": "fas fa-box",

        # Affiliates app
        "affiliates.Referral": "fas fa-user-friends",
        "affiliates.AffiliateSettings": "fas fa-cog",
        "affiliates.Commission": "fas fa-percentage",

        # Wallet app
        "wallet.Wallet": "fas fa-wallet",
        "wallet.Transaction": "fas fa-exchange-alt",

        # Analytics app
        "analytics.DailyReport": "fas fa-chart-bar",
        "analytics.SalesReport": "fas fa-chart-line",
    },

    # ============= Custom Links =============
    # Add custom links to the sidebar
    "custom_links": {
        "products": [
            {
                "name": "🎯 Category Manager",
                "url": "/products/admin/categories/",
                "icon": "fas fa-tags",
                "permissions": ["products.view_category"]
            },
            {
                "name": "➕ Add Category (Custom)",
                "url": "/products/admin/categories/add/",
                "icon": "fas fa-plus-circle",
                "permissions": ["products.add_category"]
            },
            {
                "name": "📊 Product Analytics",
                "url": "/analytics/products/",
                "icon": "fas fa-chart-pie",
                "permissions": ["products.view_product"]
            }
        ],
        "orders": [
            {
                "name": "📊 Sales Analytics",
                "url": "/analytics/dashboard/",
                "icon": "fas fa-chart-line",
                "permissions": ["orders.view_order"]
            },
            {
                "name": "🚚 Delivery Status",
                "url": "/orders/delivery/dashboard/",
                "icon": "fas fa-truck",
                "permissions": ["orders.view_order"]
            }
        ],
        "affiliates": [
            {
                "name": "💰 Commission Settings",
                "url": "/admin/affiliates/affiliatesettings/1/change/",
                "icon": "fas fa-coins",
                "permissions": ["affiliates.view_affiliatesettings"]
            },
            {
                "name": "📈 Affiliate Dashboard",
                "url": "/affiliates/dashboard/",
                "icon": "fas fa-chart-bar",
                "permissions": ["affiliates.view_referral"]
            }
        ],
        "wallet": [
            {
                "name": "💳 Pending Payouts",
                "url": "/wallet/admin/payouts/",
                "icon": "fas fa-clock",
                "permissions": ["wallet.view_transaction"]
            }
        ]
    },

    # Icons that are used when one is not manually specified
    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",

    # ============= UI Settings =============
    "related_modal_active": False,

    # Custom css/js files
    "custom_css": None,
    "custom_js": None,

    # Show the UI builder
    "show_ui_builder": False,

    # ============= Changeform Settings =============
    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {
        "users.User": "collapsible",
        "products.Product": "horizontal_tabs",
        "orders.Order": "carousel"
    },
}

# ============================================
# JAZZMIN UI TWEAKS
# ============================================
JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "footer_small_text": False,
    "body_small_text": False,
    "brand_small_text": False,
    "brand_colour": "navbar-success",
    "accent": "accent-teal",
    "navbar": "navbar-dark",
    "no_navbar_border": False,
    "navbar_fixed": False,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": False,
    "sidebar": "sidebar-dark-success",
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": False,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_flat_style": False,
    "theme": "default",
    "dark_mode_theme": None,
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success"
    }
}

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
# CONTEXT PROCESSORS
# ============================================
from django.conf import global_settings

TEMPLATES[0]['OPTIONS']['context_processors'] += [
    'core.context_processors.currency_context',
]

# ============================================
# SITE ID
# ============================================
SITE_ID = 1
