from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class Wallet(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet')
    
    # Balance
    balance = models.DecimalField(_('balance'), max_digits=12, decimal_places=3, default=0)
    pending_balance = models.DecimalField(_('pending balance'), max_digits=12, decimal_places=3, default=0)
    total_earned = models.DecimalField(_('total earned'), max_digits=12, decimal_places=3, default=0)
    total_withdrawn = models.DecimalField(_('total withdrawn'), max_digits=12, decimal_places=3, default=0)
    
    # Wallet settings
    is_active = models.BooleanField(_('active'), default=True)
    min_withdrawal_limit = models.DecimalField(_('minimum withdrawal limit'), max_digits=10, decimal_places=3, default=20.000)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('wallet')
        verbose_name_plural = _('wallets')
    
    def __str__(self):
        return f"Wallet of {self.user.email}"
    
    @property
    def available_balance(self):
        return self.balance - self.pending_balance
    
    @property
    def can_withdraw(self):
        return self.available_balance >= self.min_withdrawal_limit

class Transaction(models.Model):
    class TransactionType(models.TextChoices):
        DEPOSIT = 'DEPOSIT', _('Deposit')
        WITHDRAWAL = 'WITHDRAWAL', _('Withdrawal')
        COMMISSION = 'COMMISSION', _('Commission')
        ORDER_PAYMENT = 'ORDER_PAYMENT', _('Order Payment')
        REFUND = 'REFUND', _('Refund')
        BONUS = 'BONUS', _('Bonus')
        CORRECTION = 'CORRECTION', _('Correction')
    
    class Status(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        COMPLETED = 'COMPLETED', _('Completed')
        FAILED = 'FAILED', _('Failed')
        CANCELLED = 'CANCELLED', _('Cancelled')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    
    # Transaction details
    transaction_type = models.CharField(
        _('transaction type'),
        max_length=20,
        choices=TransactionType.choices
    )
    amount = models.DecimalField(_('amount'), max_digits=12, decimal_places=3)
    
    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # References
    reference_id = models.CharField(_('reference ID'), max_length=100, blank=True)
    reference_model = models.CharField(_('reference model'), max_length=50, blank=True)
    reference_model_id = models.UUIDField(_('reference model ID'), null=True, blank=True)
    
    # Payment details (READY FOR PAYMENT GATEWAY INTEGRATION)
    payment_method = models.CharField(_('payment method'), max_length=50, blank=True)
    payment_reference = models.CharField(_('payment reference'), max_length=100, blank=True)
    
    # Notes
    description = models.TextField(_('description'), blank=True)
    admin_note = models.TextField(_('admin note'), blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(_('completed at'), null=True, blank=True)
    
    class Meta:
        verbose_name = _('transaction')
        verbose_name_plural = _('transactions')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_transaction_type_display()}: {self.amount} ({self.status})"

class WithdrawalRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        APPROVED = 'APPROVED', _('Approved')
        PROCESSING = 'PROCESSING', _('Processing')
        COMPLETED = 'COMPLETED', _('Completed')
        REJECTED = 'REJECTED', _('Rejected')
        CANCELLED = 'CANCELLED', _('Cancelled')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='withdrawal_requests')
    
    # Withdrawal details
    amount = models.DecimalField(_('amount'), max_digits=12, decimal_places=3)
    requested_amount = models.DecimalField(_('requested amount'), max_digits=12, decimal_places=3)
    
    # Payment method (READY FOR PAYMENT GATEWAY INTEGRATION)
    payment_method = models.CharField(_('payment method'), max_length=50)
    payment_details = models.TextField(_('payment details'))
    
    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # Admin
    admin_note = models.TextField(_('admin note'), blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(_('processed at'), null=True, blank=True)
    
    class Meta:
        verbose_name = _('withdrawal request')
        verbose_name_plural = _('withdrawal requests')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Withdrawal Request #{self.id} - {self.amount}"
