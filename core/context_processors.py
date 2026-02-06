def global_context(request):
    from django.conf import settings
    
    return {
        'SITE_NAME': 'Foodplaas',
        'CONTACT_EMAIL': 'info@foodplaas.com',
        'CONTACT_PHONE': '+965 0000 0000',
        'PRIMARY_COLOR': '#1A5D1A',
        'ACCENT_COLOR': '#C1F24D',
        'CURRENCY': 'KD',
        'CURRENCY_SYMBOL': 'د.ك',
        'LANGUAGES': settings.LANGUAGES,
        'current_language': request.LANGUAGE_CODE if hasattr(request, 'LANGUAGE_CODE') else 'en',
    }
