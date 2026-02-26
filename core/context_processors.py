# core/context_processors.py
from django.conf import settings
from products.models import Category                                    

def global_context(request):
    """Global context variables available to all templates"""           
    # Get active categories for navigation
    categories = Category.objects.filter(is_active=True).order_by('name')[:10]
    
    # Get cart count for authenticated users
    cart_count = 0
    if request.user.is_authenticated:
        try:
            from orders.models import Cart
            cart, created = Cart.objects.get_or_create(user=request.user)
            cart_count = cart.items.count()
        except (ImportError, Exception):
            # Fallback if orders app not available
            pass

    return {
        # Site Information
        'SITE_NAME': 'Foodplaas',
        'CONTACT_EMAIL': 'info@foodplaas.com',
        'CONTACT_PHONE': '+965 0000 0000',
        'PRIMARY_COLOR': '#1A5D1A',
        'ACCENT_COLOR': '#C1F24D',
        
        # Currency & Business
        'CURRENCY': 'KD',
        'CURRENCY_SYMBOL': getattr(settings, 'CURRENCY_SYMBOL', 'د.ك'),
        'BUSINESS_NAME': getattr(settings, 'BUSINESS_NAME', 'Foodplaas'),
        'BUSINESS_ID': getattr(settings, 'BUSINESS_ID', 'HKO-001'),

        # Categories for navigation
        'categories': categories,
        'cart_count': cart_count,

        # Language
        'LANGUAGES': settings.LANGUAGES,
        'current_language': request.LANGUAGE_CODE if hasattr(request, 'LANGUAGE_CODE') else 'en',
    }


def currency_context(request):
    """
    Add currency settings to template context
    """
    return {
        'CURRENCY_CODE': getattr(settings, 'CURRENCY_CODE', 'KWD'),
        'CURRENCY_SYMBOL': getattr(settings, 'CURRENCY_SYMBOL', 'KD'),
        'CURRENCY_PLACEMENT': getattr(settings, 'CURRENCY_PLACEMENT', 'before'),
    }
