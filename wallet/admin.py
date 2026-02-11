# wallet/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import Wallet, Transaction, WithdrawalRequest, CommissionPayment

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ['user', 'balance', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    readonly_fields = ['created_at', 'updated_at']
    fields = ['user', 'balance', 'created_at', 'updated_at']
    ordering = ['-created_at']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['wallet', 'transaction_type', 'amount', 'status', 'created_at']
    list_filter = ['transaction_type', 'status', 'created_at']
    search_fields = ['wallet__user__email', 'reference_id', 'description']
    readonly_fields = ['created_at', 'completed_at']
    fields = ['wallet', 'transaction_type', 'amount', 'description', 
              'status', 'reference_id', 'metadata', 'created_at', 'completed_at']
    ordering = ['-created_at']

@admin.register(WithdrawalRequest)
class WithdrawalRequestAdmin(admin.ModelAdmin):
    list_display = ['wallet', 'amount', 'payment_method', 'status', 'created_at', 'processed_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['wallet__user__email', 'account_details']
    readonly_fields = ['created_at', 'processed_at']
    fieldsets = (
        ('Request Information', {
            'fields': ('wallet', 'amount', 'payment_method', 'account_details')
        }),
        ('Status', {
            'fields': ('status', 'transaction', 'admin_notes', 'rejection_reason')
        }),
        ('Dates', {
            'fields': ('created_at', 'processed_at')
        }),
    )
    actions = ['approve_selected', 'reject_selected']
    ordering = ['-created_at']
    
    def approve_selected(self, request, queryset):
        for withdrawal in queryset.filter(status='pending'):
            try:
                withdrawal.approve(request.user)
                self.message_user(request, f"Approved withdrawal #{withdrawal.id}")
            except Exception as e:
                self.message_user(request, f"Failed to approve withdrawal #{withdrawal.id}: {e}", level='error')
    approve_selected.short_description = "Approve selected withdrawals"
    
    def reject_selected(self, request, queryset):
        for withdrawal in queryset.filter(status='pending'):
            withdrawal.reject("Rejected by admin")
            self.message_user(request, f"Rejected withdrawal #{withdrawal.id}")
    reject_selected.short_description = "Reject selected withdrawals"

@admin.register(CommissionPayment)
class CommissionPaymentAdmin(admin.ModelAdmin):
    list_display = ['affiliate', 'amount', 'period_start', 'period_end', 'created_at']
    list_filter = ['created_at', 'period_start', 'period_end']
    search_fields = ['affiliate__email', 'description']
    readonly_fields = ['created_at']
    fields = ['affiliate', 'amount', 'wallet', 'transaction', 
              'period_start', 'period_end', 'description', 'created_at']
    ordering = ['-created_at']
