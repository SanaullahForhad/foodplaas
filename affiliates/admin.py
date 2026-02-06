from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import AffiliateSettings, Referral, Commission, AffiliateWithdrawal

@admin.register(AffiliateSettings)
class AffiliateSettingsAdmin(admin.ModelAdmin):
    list_display = ['min_commission_rate', 'max_commission_rate', 'default_commission_rate', 'min_withdrawal_amount', 'is_active']
    
    def has_add_permission(self, request):
        return False if self.model.objects.count() > 0 else super().has_add_permission(request)
    
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ['affiliate', 'referred_user', 'referral_code', 'commission_rate', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['affiliate__email', 'referred_user__email', 'referral_code']
    readonly_fields = ['created_at']

@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    list_display = ['affiliate', 'order', 'commission_rate', 'commission_amount', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['affiliate__email', 'order__order_number']
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['status']

@admin.register(AffiliateWithdrawal)
class AffiliateWithdrawalAdmin(admin.ModelAdmin):
    list_display = ['affiliate', 'amount', 'requested_amount', 'status', 'payment_method', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['affiliate__email', 'payment_details']
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['status']
