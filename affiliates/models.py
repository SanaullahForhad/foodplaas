# affiliates/models.py
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.utils import timezone

class Referral(models.Model):
    """Referral model for affiliate marketing"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    affiliate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referrals_made'
    )
    referred_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referred_by'
    )
    referral_code = models.CharField(max_length=50)
    has_made_purchase = models.BooleanField(default=False)
    first_purchase_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['affiliate', 'referred_user']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.affiliate} → {self.referred_user}"
    
    def get_total_commission(self):
        """Get total commission earned from this referral"""
        return self.commissions.aggregate(total=models.Sum('commission_amount'))['total'] or 0


class Commission(models.Model):
    """Commission model for affiliate earnings"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('approved', _('Approved')),
        ('paid', _('Paid')),
        ('rejected', _('Rejected')),
    ]
    
    affiliate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='commissions'
    )
    referral = models.ForeignKey(
        Referral,
        on_delete=models.CASCADE,
        related_name='commissions',
        null=True,
        blank=True
    )
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    commission_amount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=0.000
    )
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00  # 10% default commission
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Commission: {self.affiliate} - {self.commission_amount} KD"
    
    def mark_as_paid(self):
        """Mark commission as paid"""
        self.status = 'paid'
        self.paid_at = timezone.now()
        self.save()


class Withdrawal(models.Model):
    """Withdrawal model for affiliate funds"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('processing', _('Processing')),
        ('completed', _('Completed')),
        ('rejected', _('Rejected')),
    ]
    
    PAYMENT_METHODS = [
        ('bank_transfer', _('Bank Transfer')),
        ('paypal', _('PayPal')),
        ('wallet', _('Wallet Transfer')),
    ]
    
    affiliate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='withdrawals'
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
    transaction_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Withdrawal: {self.affiliate} - {self.amount} KD"
    
    def can_cancel(self):
        """Check if withdrawal can be cancelled"""
        return self.status == 'pending'


# Add AffiliateSettings model
class AffiliateSettings(models.Model):
    """Affiliate program settings"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00,
        help_text=_("Default commission rate in percentage")
    )
    min_withdrawal_amount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=10.000,
        help_text=_("Minimum amount required for withdrawal")
    )
    cookie_duration = models.IntegerField(
        default=30,
        help_text=_("Cookie duration in days for tracking referrals")
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Affiliate Settings")
        verbose_name_plural = _("Affiliate Settings")
    
    def __str__(self):
        return _("Affiliate Program Settings")
    
    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        if not self.pk:
            # Check if settings already exist
            if AffiliateSettings.objects.exists():
                self.pk = AffiliateSettings.objects.first().pk
        super().save(*args, **kwargs)
    
    @classmethod
    def get_settings(cls):
        """Get affiliate settings singleton"""
        obj, created = cls.objects.get_or_create(
            defaults={
                'commission_rate': 10.00,
                'min_withdrawal_amount': 10.000,
                'cookie_duration': 30,
                'is_active': True
            }
        )
        return obj
