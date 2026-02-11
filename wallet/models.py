# wallet/models.py
import uuid
from django.db import models
from django.utils.translation import gettext as _
from django.conf import settings
from django.utils import timezone

class Wallet(models.Model):
    """User wallet for storing funds"""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wallet'
    )
    balance = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=0.000
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.get_full_name()}'s Wallet - {self.balance} KD"
    
    def deposit(self, amount, description=""):
        """Deposit funds to wallet"""
        if amount <= 0:
            raise ValueError(_("Deposit amount must be positive"))
        
        self.balance += amount
        self.save()
        
        # Create transaction record
        Transaction.objects.create(
            wallet=self,
            amount=amount,
            transaction_type='deposit',
            description=description,
            status='completed'
        )
        
        return self.balance
    
    def withdraw(self, amount, description=""):
        """Withdraw funds from wallet"""
        if amount <= 0:
            raise ValueError(_("Withdrawal amount must be positive"))
        
        if amount > self.balance:
            raise ValueError(_("Insufficient balance"))
        
        self.balance -= amount
        self.save()
        
        # Create transaction record
        Transaction.objects.create(
            wallet=self,
            amount=amount,
            transaction_type='withdrawal',
            description=description,
            status='completed'
        )
        
        return self.balance
    
    def can_withdraw(self, amount):
        """Check if user can withdraw specified amount"""
        return self.balance >= amount and amount > 0
    
    def get_transactions(self):
        """Get all transactions for this wallet"""
        return self.transactions.all().order_by('-created_at')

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
        decimal_places=3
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
    
    def __str__(self):
        return f"{self.transaction_type.title()} - {self.amount} KD"
    
    def mark_as_completed(self):
        """Mark transaction as completed"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
    
    def mark_as_failed(self, reason=""):
        """Mark transaction as failed"""
        self.status = 'failed'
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
    ]
    
    PAYMENT_METHODS = [
        ('bank_transfer', _('Bank Transfer')),
        ('paypal', _('PayPal')),
        ('vodafone_cash', _('Vodafone Cash')),
        ('zain_cash', _('Zain Cash')),
        ('ooredoo_money', _('Ooredoo Money')),
    ]
    
    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name='withdrawal_requests'
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=3
    )
    payment_method = models.CharField(
        max_length=50,
        choices=PAYMENT_METHODS,
        default='bank_transfer'
    )
    account_details = models.TextField()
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
    
    def __str__(self):
        return f"Withdrawal Request: {self.wallet.user} - {self.amount} KD"
    
    def approve(self, admin_user):
        """Approve withdrawal request"""
        if self.status != 'pending':
            raise ValueError(_("Only pending requests can be approved"))
        
        try:
            # Create transaction
            transaction = Transaction.objects.create(
                wallet=self.wallet,
                amount=self.amount,
                transaction_type='withdrawal',
                description=f"Withdrawal via {self.get_payment_method_display()}",
                status='pending',
                reference_id=f"WDR{self.id}"
            )
            
            self.transaction = transaction
            self.status = 'approved'
            self.admin_notes = f"Approved by {admin_user.get_full_name()}"
            self.save()
            
            return True
        except Exception as e:
            raise ValueError(_("Failed to approve withdrawal: %s") % str(e))
    
    def complete(self, transaction_id=""):
        """Mark withdrawal as completed"""
        if self.status != 'approved':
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
        self.wallet.withdraw(self.amount, f"Withdrawal completed: {self.get_payment_method_display()}")
    
    def reject(self, reason=""):
        """Reject withdrawal request"""
        if self.status != 'pending':
            raise ValueError(_("Only pending requests can be rejected"))
        
        self.status = 'rejected'
        self.rejection_reason = reason
        self.processed_at = timezone.now()
        self.save()
    
    def can_cancel(self):
        """Check if withdrawal can be cancelled"""
        return self.status == 'pending'
    
    def cancel(self):
        """Cancel withdrawal request"""
        if not self.can_cancel():
            raise ValueError(_("Cannot cancel this withdrawal request"))
        
        self.status = 'cancelled'
        self.processed_at = timezone.now()
        self.save()

class CommissionPayment(models.Model):
    """Commission payment to affiliates"""
    affiliate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='commission_payments'
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=3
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
    
    def __str__(self):
        return f"Commission Payment: {self.affiliate} - {self.amount} KD"
