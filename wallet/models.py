# wallet/models.py
import uuid
from django.db import models
from django.utils.translation import gettext as _
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class Wallet(models.Model):
    """User wallet for storing funds"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wallet'
    )
    balance = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal('0.000'),
        validators=[MinValueValidator(Decimal('0.000'))]
    )
    # ✅ নতুন ফিল্ড যোগ করুন
    pending_balance = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal('0.000'),
        validators=[MinValueValidator(Decimal('0.000'))]
    )
    total_earned = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal('0.000'),
        validators=[MinValueValidator(Decimal('0.000'))]
    )
    total_withdrawn = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal('0.000'),
        validators=[MinValueValidator(Decimal('0.000'))]
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Wallet')
        verbose_name_plural = _('Wallets')

    def __str__(self):
        return f"{self.user.email} - Balance: {self.balance} KD | Pending: {self.pending_balance} KD"

    def deposit(self, amount, description="", reference_id=""):
        """Deposit funds to wallet"""
        if amount <= 0:
            raise ValueError(_("Deposit amount must be positive"))

        # Use Decimal for precise calculation
        amount = Decimal(str(amount))
        
        self.balance += amount
        self.total_earned += amount
        self.save()

        # Create transaction record
        transaction = Transaction.objects.create(
            wallet=self,
            amount=amount,
            transaction_type='deposit',
            description=description,
            reference_id=reference_id,
            status='completed',
            completed_at=timezone.now()
        )

        return self.balance, transaction

    def withdraw(self, amount, description="", reference_id=""):
        """Withdraw funds from wallet"""
        if amount <= 0:
            raise ValueError(_("Withdrawal amount must be positive"))

        amount = Decimal(str(amount))

        if amount > self.balance:
            raise ValueError(_("Insufficient balance"))

        self.balance -= amount
        self.total_withdrawn += amount
        self.save()

        # Create transaction record
        transaction = Transaction.objects.create(
            wallet=self,
            amount=amount,
            transaction_type='withdrawal',
            description=description,
            reference_id=reference_id,
            status='completed',
            completed_at=timezone.now()
        )

        return self.balance, transaction

    def can_withdraw(self, amount):
        """Check if user can withdraw specified amount"""
        try:
            amount = Decimal(str(amount))
            return self.balance >= amount and amount > 0 and self.is_active
        except:
            return False

    def get_transactions(self, limit=None):
        """Get all transactions for this wallet"""
        queryset = self.transactions.all().order_by('-created_at')
        if limit:
            queryset = queryset[:limit]
        return queryset

    def get_balance_history(self, days=30):
        """Get balance history for last N days"""
        from django.db.models import Sum
        end_date = timezone.now()
        start_date = end_date - timezone.timedelta(days=days)
        
        transactions = self.transactions.filter(
            created_at__gte=start_date,
            created_at__lte=end_date,
            status='completed'
        ).order_by('created_at')
        
        return transactions


class Transaction(models.Model):
    """Wallet transaction record"""
    TRANSACTION_TYPES = [
        ('deposit', _('Deposit')),
        ('withdrawal', _('Withdrawal')),
        ('commission', _('Commission')),
        ('refund', _('Refund')),
        ('purchase', _('Purchase')),
        ('transfer', _('Transfer')),
    ]

    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('completed', _('Completed')),
        ('failed', _('Failed')),
        ('cancelled', _('Cancelled')),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name='transactions'
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal('0.001'))]
    )
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='completed'
    )
    reference_id = models.CharField(max_length=100, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Transaction')
        verbose_name_plural = _('Transactions')
        indexes = [
            models.Index(fields=['wallet', '-created_at']),
            models.Index(fields=['status']),
            models.Index(fields=['transaction_type']),
        ]

    def __str__(self):
        return f"{self.get_transaction_type_display()} - {self.amount} KD"

    def save(self, *args, **kwargs):
        if not self.completed_at and self.status == 'completed':
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)

    def mark_as_completed(self):
        """Mark transaction as completed"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()

    def mark_as_failed(self, reason=""):
        """Mark transaction as failed"""
        self.status = 'failed'
        if reason:
            self.description = f"{self.description} | Failed: {reason}"
        self.save()


class WithdrawalRequest(models.Model):
    """Withdrawal request from wallet"""
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('approved', _('Approved')),
        ('processing', _('Processing')),
        ('completed', _('Completed')),
        ('rejected', _('Rejected')),
        ('cancelled', _('Cancelled')),
    ]

    PAYMENT_METHODS = [
        ('bank_transfer', _('Bank Transfer')),
        ('paypal', _('PayPal')),
        ('vodafone_cash', _('Vodafone Cash')),
        ('zain_cash', _('Zain Cash')),
        ('ooredoo_money', _('Ooredoo Money')),
        ('knet', _('KNET')),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name='withdrawal_requests'
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal('1.000'))]
    )
    payment_method = models.CharField(
        max_length=50,
        choices=PAYMENT_METHODS,
        default='bank_transfer'
    )
    account_details = models.TextField(help_text=_('Bank account or mobile money details'))
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    transaction = models.OneToOneField(
        Transaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='withdrawal_request'
    )
    admin_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Withdrawal Request')
        verbose_name_plural = _('Withdrawal Requests')
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        return f"Withdrawal: {self.wallet.user.email} - {self.amount} KD"

    def approve(self, admin_user=None):
        """Approve withdrawal request"""
        if self.status != 'pending':
            raise ValueError(_("Only pending requests can be approved"))

        try:
            admin_name = admin_user.get_full_name() if admin_user else 'System'
            
            # Create transaction
            transaction = Transaction.objects.create(
                wallet=self.wallet,
                amount=self.amount,
                transaction_type='withdrawal',
                description=f"Withdrawal via {self.get_payment_method_display()}",
                status='pending',
                reference_id=f"WDR{self.id.hex[:8]}",
                metadata={
                    'withdrawal_request_id': str(self.id),
                    'payment_method': self.payment_method,
                    'approved_by': admin_name
                }
            )

            self.transaction = transaction
            self.status = 'approved'
            self.admin_notes = f"Approved by {admin_name}"
            self.save()

            return True, transaction
        except Exception as e:
            raise ValueError(_("Failed to approve withdrawal: %s") % str(e))

    def complete(self, transaction_id=""):
        """Mark withdrawal as completed"""
        if self.status not in ['approved', 'processing']:
            raise ValueError(_("Only approved requests can be completed"))

        if self.transaction:
            self.transaction.mark_as_completed()

        self.status = 'completed'
        self.processed_at = timezone.now()
        if transaction_id:
            self.transaction.reference_id = transaction_id
            self.transaction.save()
        self.save()

        # Deduct from wallet balance
        self.wallet.withdraw(
            self.amount,
            f"Withdrawal completed: {self.get_payment_method_display()}",
            reference_id=str(self.id)
        )

    def reject(self, reason=""):
        """Reject withdrawal request"""
        if self.status != 'pending':
            raise ValueError(_("Only pending requests can be rejected"))

        self.status = 'rejected'
        self.rejection_reason = reason
        self.processed_at = timezone.now()
        self.save()

    def cancel(self):
        """Cancel withdrawal request"""
        if not self.can_cancel():
            raise ValueError(_("Cannot cancel this withdrawal request"))

        self.status = 'cancelled'
        self.processed_at = timezone.now()
        self.save()

    def can_cancel(self):
        """Check if withdrawal can be cancelled"""
        return self.status in ['pending', 'approved']

    def process(self):
        """Process withdrawal (mark as processing)"""
        if self.status != 'approved':
            raise ValueError(_("Only approved requests can be processed"))
        
        self.status = 'processing'
        self.save()


class CommissionPayment(models.Model):
    """Commission payment to affiliates"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    affiliate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='commission_payments'
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal('0.001'))]
    )
    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name='commission_payments'
    )
    transaction = models.OneToOneField(
        Transaction,
        on_delete=models.CASCADE,
        related_name='commission_payment'
    )
    period_start = models.DateField()
    period_end = models.DateField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Commission Payment')
        verbose_name_plural = _('Commission Payments')
        indexes = [
            models.Index(fields=['affiliate', '-created_at']),
            models.Index(fields=['period_start', 'period_end']),
        ]

    def __str__(self):
        return f"Commission: {self.affiliate.email} - {self.amount} KD"

    def save(self, *args, **kwargs):
        if not self.description:
            self.description = f"Commission payment for period {self.period_start} to {self.period_end}"
        super().save(*args, **kwargs)
