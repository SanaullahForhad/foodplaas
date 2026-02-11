from django import template
from django.template.defaultfilters import stringfilter

register = template.Library()

@register.filter
@stringfilter
def kd_format(value):
    """
    Format Kuwaiti Dinar (KD) with 3 decimal places
    Example: 1.5 -> 1.500 KD
    """
    try:
        # Convert to float and format with 3 decimal places
        return f"{float(value):.3f} KD"
    except (ValueError, TypeError):
        return value

@register.filter
def kd_numeric(value):
    """
    Format numeric value for Kuwaiti Dinar display
    Example: 1500 -> 1.500 KD
    """
    try:
        # For amounts in fils (1 KD = 1000 fils)
        if value >= 1000:
            return f"{(value/1000):.3f} KD"
        else:
            return f"{float(value):.3f} KD"
    except (ValueError, TypeError):
        return value

@register.filter
def kd_intcomma(value):
    """
    Format KD with thousand separators
    Example: 1500 -> 1,500 KD
    """
    try:
        # Import here to avoid circular imports
        from django.contrib.humanize.templatetags.humanize import intcomma
        if value >= 1000:
            return f"{intcomma(value/1000)} KD"
        else:
            return f"{intcomma(value)} KD"
    except (ValueError, TypeError):
        return value
