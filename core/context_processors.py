# core/context_processors.py
from django.conf import settings

def global_context(request):
    """Global context variables available to all templates"""
    return {
        'SITE_NAME': 'Foodplaas',
        'CONTACT_EMAIL': 'info@foodplaas.com',
        'CONTACT_PHONE': '+965 0000 0000',
        'PRIMARY_COLOR': '#1A5D1A',
        'ACCENT_COLOR': '#C1F24D',
        'CURRENCY': 'KD',
        # settings.py থেকে নিচ্ছি
        'CURRENCY_SYMBOL': getattr(settings, 'CURRENCY_SYMBOL', 'د.ك'),
        'BUSINESS_NAME': getattr(settings, 'BUSINESS_NAME', 'Foodplaas'),
        'BUSINESS_ID': getattr(settings, 'BUSINESS_ID', 'HKO-001'),
        'LANGUAGES': settings.LANGUAGES,
        'current_language': request.LANGUAGE_CODE if hasattr(request, 'LANGUAGE_CODE') else 'en',
    }
