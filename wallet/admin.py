from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Wallet, Transaction, WithdrawalRequest

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ['user', 'balance', 'pending_balance', 'available_balance', 'total_earned', 'total_withdrawn', 'is_active']
    list_filter = ['is_active']
    search_fields = ['user__email']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['wallet', 'transaction_type', 'amount', 'status', 'payment_method', 'created_at']
    list_filter = ['transaction_type', 'status', 'created_at']
    search_fields = ['wallet__user__email', 'reference_id', 'payment_reference']
    readonly_fields = ['created_at', 'updated_at', 'completed_at']

@admin.register(WithdrawalRequest)
class WithdrawalRequestAdmin(admin.ModelAdmin):
    list_display = ['wallet', 'amount', 'payment_method', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['wallet__user__email', 'payment_details']
    readonly_fields = ['created_at', 'updated_at', 'processed_at']
    list_editable = ['status']
