# affiliates/admin.py -

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from .models import Referral, Commission, Withdrawal, AffiliateSettings

@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ['affiliate', 'referred_user', 'has_made_purchase', 'created_at']
    list_filter = ['has_made_purchase', 'created_at']
    search_fields = ['affiliate__email', 'referred_user__email', 'referral_code']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['affiliate', 'referred_user']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('affiliate', 'referred_user', 'referral_code')
        }),
        ('Purchase Information', {
            'fields': ('has_made_purchase', 'first_purchase_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    actions = ['mark_as_purchased']
    
    def mark_as_purchased(self, request, queryset):
        queryset.update(has_made_purchase=True, first_purchase_date=timezone.now())
        self.message_user(request, f"{queryset.count()} referrals marked as purchased.")
    mark_as_purchased.short_description = "Mark selected as purchased"

@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    list_display = ['affiliate', 'commission_amount', 'commission_rate', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['affiliate__email', 'order__id', 'description']
    readonly_fields = ['created_at']
    raw_id_fields = ['affiliate', 'referral', 'order']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('affiliate', 'referral', 'order')
        }),
        ('Commission Details', {
            'fields': ('commission_amount', 'commission_rate', 'status', 'description')
        }),
        ('Payment Information', {
            'fields': ('paid_at',)
        }),
        ('Timestamps', {
            'fields': ('created_at',)
        }),
    )
    
    actions = ['mark_as_paid', 'mark_as_rejected']

    def mark_as_paid(self, request, queryset):
        for commission in queryset:
            commission.mark_as_paid()
        self.message_user(request, f"{queryset.count()} commissions marked as paid.")
    mark_as_paid.short_description = "Mark selected commissions as paid"
    
    def mark_as_rejected(self, request, queryset):
        queryset.update(status='rejected')
        self.message_user(request, f"{queryset.count()} commissions marked as rejected.")
    mark_as_rejected.short_description = "Mark selected commissions as rejected"

@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ['affiliate', 'amount', 'payment_method', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['affiliate__email', 'transaction_id']
    readonly_fields = ['created_at']
    raw_id_fields = ['affiliate']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('affiliate', 'amount', 'payment_method', 'account_details')
        }),
        ('Status Information', {
            'fields': ('status', 'transaction_id', 'notes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'processed_at')
        }),
    )
    
    actions = ['mark_as_processing', 'mark_as_completed', 'mark_as_rejected']

    def mark_as_processing(self, request, queryset):
        queryset.update(status='processing')
        self.message_user(request, f"{queryset.count()} withdrawals marked as processing.")
    mark_as_processing.short_description = "Mark selected withdrawals as processing"

    def mark_as_completed(self, request, queryset):
        queryset.update(status='completed', processed_at=timezone.now())
        self.message_user(request, f"{queryset.count()} withdrawals marked as completed.")
    mark_as_completed.short_description = "Mark selected withdrawals as completed"
    
    def mark_as_rejected(self, request, queryset):
        queryset.update(status='rejected')
        self.message_user(request, f"{queryset.count()} withdrawals marked as rejected.")
    mark_as_rejected.short_description = "Mark selected withdrawals as rejected"

@admin.register(AffiliateSettings)
class AffiliateSettingsAdmin(admin.ModelAdmin):
    # ⚠️ গুরুত্বপূর্ণ: list_display ঠিক করুন - min_payout এর জায়গায় min_withdrawal_amount ব্যবহার করুন
    list_display = ['id', 'commission_rate', 'min_withdrawal_amount', 'cookie_duration', 'is_active']
    
    fieldsets = (
        ('Commission Settings', {
            'fields': ('commission_rate',)
        }),
        ('Payout Settings', {
            'fields': ('min_withdrawal_amount', 'cookie_duration', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']
    
    def has_add_permission(self, request):
        # Only allow one instance of AffiliateSettings
        return not AffiliateSettings.objects.exists()
