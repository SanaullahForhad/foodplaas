# wallet/admin.py
from django.contrib import admin
from django.contrib import messages
from django.utils.html import format_html
from .models import Wallet, Transaction, WithdrawalRequest, CommissionPayment
from django.utils.translation import gettext_lazy as _

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ['user', 'balance', 'pending_balance', 'total_earned', 'total_withdrawn', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at', 'is_active']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    readonly_fields = ['created_at', 'updated_at']
    fields = ['user', 'balance', 'pending_balance', 'total_earned', 'total_withdrawn', 
              'is_active', 'created_at', 'updated_at']
    ordering = ['-created_at']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['wallet_user', 'transaction_type_colored', 'amount_colored', 'status_badge', 'created_at']
    list_filter = ['transaction_type', 'status', 'created_at']
    search_fields = ['wallet__user__email', 'reference_id', 'description']
    readonly_fields = ['created_at', 'completed_at']
    fields = ['wallet', 'transaction_type', 'amount', 'description',
              'status', 'reference_id', 'metadata', 'created_at', 'completed_at']
    ordering = ['-created_at']
    
    def wallet_user(self, obj):
        return obj.wallet.user.email
    wallet_user.short_description = 'User'
    wallet_user.admin_order_field = 'wallet__user__email'
    
    def transaction_type_colored(self, obj):
        colors = {
            'deposit': 'green',
            'withdrawal': 'orange',
            'commission': 'blue',
            'refund': 'purple',
            'purchase': 'red',
            'transfer': 'teal',
        }
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            colors.get(obj.transaction_type, 'black'),
            obj.get_transaction_type_display()
        )
    transaction_type_colored.short_description = 'Type'
    
    def amount_colored(self, obj):
        if obj.transaction_type in ['deposit', 'commission']:
            return format_html('<span style="color: green; font-weight: bold;">+{}</span>', obj.amount)
        elif obj.transaction_type in ['withdrawal', 'purchase']:
            return format_html('<span style="color: red; font-weight: bold;">-{}</span>', obj.amount)
        return obj.amount
    amount_colored.short_description = 'Amount'
    
    def status_badge(self, obj):
        colors = {
            'pending': 'orange',
            'completed': 'green',
            'failed': 'red',
            'cancelled': 'gray',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 7px; border-radius: 12px; font-size: 0.8em;">{}</span>',
            colors.get(obj.status, 'gray'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'

@admin.register(WithdrawalRequest)
class WithdrawalRequestAdmin(admin.ModelAdmin):
    list_display = ['id_short', 'wallet_user', 'amount_colored', 'payment_method', 'status_badge', 'created_at', 'action_buttons']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['wallet__user__email', 'account_details', 'id']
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
    actions = ['approve_selected', 'reject_selected', 'complete_selected']
    ordering = ['-created_at']

    def id_short(self, obj):
        return str(obj.id)[:8]
    id_short.short_description = 'ID'

    def wallet_user(self, obj):
        return obj.wallet.user.email
    wallet_user.short_description = 'User'
    wallet_user.admin_order_field = 'wallet__user__email'

    def amount_colored(self, obj):
        return format_html('<span style="font-weight: bold;">{} KD</span>', obj.amount)
    amount_colored.short_description = 'Amount'

    def status_badge(self, obj):
        colors = {
            'pending': 'orange',
            'approved': 'blue',
            'processing': 'purple',
            'completed': 'green',
            'rejected': 'red',
            'cancelled': 'gray',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 7px; border-radius: 12px; font-size: 0.8em;">{}</span>',
            colors.get(obj.status, 'gray'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def action_buttons(self, obj):
        """Quick action buttons for pending withdrawals"""
        if obj.status == 'pending':
            return format_html(
                '<a class="button" href="/admin/wallet/withdrawalrequest/{}/change/" style="background: #28a745; color: white; padding: 3px 8px; margin-right: 3px; border-radius: 3px; text-decoration: none;">✓ Approve</a>'
                '<a class="button" href="/admin/wallet/withdrawalrequest/{}/change/" style="background: #dc3545; color: white; padding: 3px 8px; border-radius: 3px; text-decoration: none;">✗ Reject</a>',
                obj.id, obj.id
            )
        return "-"
    action_buttons.short_description = 'Quick Actions'

    def approve_selected(self, request, queryset):
        """Approve selected withdrawal requests"""
        count = 0
        for withdrawal in queryset.filter(status='pending'):
            try:
                withdrawal.approve(admin_user=request.user)
                count += 1
                self.message_user(request, f"✅ Approved withdrawal #{str(withdrawal.id)[:8]} for {withdrawal.amount} KD")
            except Exception as e:
                self.message_user(request, f"❌ Failed to approve #{str(withdrawal.id)[:8]}: {e}", level='error')
        if count > 0:
            self.message_user(request, f"✅ Successfully approved {count} withdrawal(s)")
    approve_selected.short_description = "✅ Approve selected withdrawals"

    def reject_selected(self, request, queryset):
        """Reject selected withdrawal requests"""
        count = 0
        reason = request.POST.get('rejection_reason', 'Rejected by admin')
        for withdrawal in queryset.filter(status='pending'):
            withdrawal.reject(reason)
            count += 1
            self.message_user(request, f"❌ Rejected withdrawal #{str(withdrawal.id)[:8]}")
        if count > 0:
            self.message_user(request, f"❌ Rejected {count} withdrawal(s)")
    reject_selected.short_description = "❌ Reject selected withdrawals"

    def complete_selected(self, request, queryset):
        """Complete selected approved withdrawals"""
        count = 0
        for withdrawal in queryset.filter(status='approved'):
            try:
                withdrawal.complete()
                count += 1
                self.message_user(request, f"✅ Completed withdrawal #{str(withdrawal.id)[:8]}")
            except Exception as e:
                self.message_user(request, f"❌ Failed to complete #{str(withdrawal.id)[:8]}: {e}", level='error')
        if count > 0:
            self.message_user(request, f"✅ Successfully completed {count} withdrawal(s)")
    complete_selected.short_description = "✅ Complete selected withdrawals"

@admin.register(CommissionPayment)
class CommissionPaymentAdmin(admin.ModelAdmin):
    list_display = ['affiliate', 'amount_colored', 'period', 'wallet_balance', 'created_at']
    list_filter = ['created_at', 'period_start', 'period_end']
    search_fields = ['affiliate__email', 'description']
    readonly_fields = ['created_at']
    fields = ['affiliate', 'amount', 'wallet', 'transaction',
              'period_start', 'period_end', 'description', 'created_at']
    ordering = ['-created_at']
    
    def amount_colored(self, obj):
        return format_html('<span style="color: green; font-weight: bold;">+{} KD</span>', obj.amount)
    amount_colored.short_description = 'Amount'
    
    def period(self, obj):
        return f"{obj.period_start.strftime('%d %b')} - {obj.period_end.strftime('%d %b %Y')}"
    period.short_description = 'Period'
    
    def wallet_balance(self, obj):
        if obj.wallet:
            return format_html(
                '<span style="font-weight: bold;">{} KD</span>',
                obj.wallet.balance
            )
        return '-'
    wallet_balance.short_description = 'Wallet Balance'
