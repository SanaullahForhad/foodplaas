# affiliates/middleware.py
from .models import Referral, AffiliateSettings

class ReferralMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response

    def process_view(self, request, view_func, view_args, view_kwargs):
        """Process referral code from URL or cookie"""
        # Check for referral code in URL
        ref_code = request.GET.get('ref')
        
        if ref_code and not request.user.is_authenticated:
            # Store in session for 30 days
            request.session['referral_code'] = ref_code
            
            # Get cookie duration from settings
            settings = AffiliateSettings.get_settings()
            max_age = settings.cookie_duration * 24 * 60 * 60  # Convert days to seconds
            
            # Set cookie
            response = self.get_response(request)
            response.set_cookie('referral_code', ref_code, max_age=max_age)
            return response
        
        return None
