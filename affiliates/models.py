from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class AffiliateSettings(models.Model):
    min_commission_rate = models.DecimalField(_('minimum commission rate'), max_digits=5, decimal_places=2, default=1.0)
    max_commission_rate = models.DecimalField(_('maximum commission rate'), max_digits=5, decimal_places=2, default=3.0)
    default_commission_rate = models.DecimalField(_('default commission rate'), max_digits=5, decimal_places=2, default=2.0)
    min_withdrawal_amount = models.DecimalField(_('minimum withdrawal amount'), max_digits=10, decimal_places=3, default=50.000)
    cookie_duration_days = models.IntegerField(_('cookie duration (days)'), default=30)
    is_active = models.BooleanField(_('active'), default=True)
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('affiliate settings')
        verbose_name_plural = _('affiliate settings')
    
    def __str__(self):
        return "Affiliate Settings"
    
    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        self.pk = 1
        super().save(*args, **kwargs)
    
    @classmethod
    def get_settings(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

class Referral(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    affiliate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referrals')
    referred_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referred_by')
    referral_code = models.CharField(_('referral code'), max_length=20)
    
    # Commission settings for this referral
    commission_rate = models.DecimalField(_('commission rate'), max_digits=5, decimal_places=2, default=2.0)
    
    # Status
    is_active = models.BooleanField(_('active'), default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('referral')
        verbose_name_plural = _('referrals')
        unique_together = ['affiliate', 'referred_user']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.affiliate} → {self.referred_user}"

class Commission(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        EARNED = 'EARNED', _('Earned')
        PAID = 'PAID', _('Paid')
        CANCELLED = 'CANCELLED', _('Cancelled')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    affiliate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='commissions')
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, related_name='commissions')
    referral = models.ForeignKey(Referral, on_delete=models.CASCADE, related_name='commissions', null=True, blank=True)
    
    # Commission details
    commission_rate = models.DecimalField(_('commission rate'), max_digits=5, decimal_places=2)
    order_amount = models.DecimalField(_('order amount'), max_digits=12, decimal_places=3)
    commission_amount = models.DecimalField(_('commission amount'), max_digits=12, decimal_places=3)
    
    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # Payout information
    paid_at = models.DateTimeField(_('paid at'), null=True, blank=True)
    payment_reference = models.CharField(_('payment reference'), max_length=100, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('commission')
        verbose_name_plural = _('commissions')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Commission: {self.commission_amount} for {self.affiliate}"

class AffiliateWithdrawal(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        APPROVED = 'APPROVED', _('Approved')
        PROCESSING = 'PROCESSING', _('Processing')
        PAID = 'PAID', _('Paid')
        REJECTED = 'REJECTED', _('Rejected')
        CANCELLED = 'CANCELLED', _('Cancelled')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    affiliate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawals')
    
    # Withdrawal details
    amount = models.DecimalField(_('amount'), max_digits=12, decimal_places=3)
    requested_amount = models.DecimalField(_('requested amount'), max_digits=12, decimal_places=3)
    
    # Payment method (READY FOR INTEGRATION)
    payment_method = models.CharField(_('payment method'), max_length=50)
    payment_details = models.TextField(_('payment details'))
    
    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # Admin notes
    admin_note = models.TextField(_('admin note'), blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(_('processed at'), null=True, blank=True)
    
    class Meta:
        verbose_name = _('affiliate withdrawal')
        verbose_name_plural = _('affiliate withdrawals')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Withdrawal #{self.id} - {self.amount}"
