from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class SalesAnalytics(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Date range
    period_start = models.DateField(_('period start'))
    period_end = models.DateField(_('period end'))
    period_type = models.CharField(_('period type'), max_length=20, choices=[
        ('DAILY', _('Daily')),
        ('WEEKLY', _('Weekly')),
        ('MONTHLY', _('Monthly')),
        ('YEARLY', _('Yearly')),
    ])
    
    # Sales metrics
    total_orders = models.IntegerField(_('total orders'), default=0)
    total_products_sold = models.IntegerField(_('total products sold'), default=0)
    total_revenue = models.DecimalField(_('total revenue'), max_digits=12, decimal_places=3, default=0)
    average_order_value = models.DecimalField(_('average order value'), max_digits=10, decimal_places=3, default=0)
    
    # Customer metrics
    new_customers = models.IntegerField(_('new customers'), default=0)
    returning_customers = models.IntegerField(_('returning customers'), default=0)
    
    # Affiliate metrics
    affiliate_commissions = models.DecimalField(_('affiliate commissions'), max_digits=12, decimal_places=3, default=0)
    total_affiliates = models.IntegerField(_('total affiliates'), default=0)
    active_affiliates = models.IntegerField(_('active affiliates'), default=0)
    
    # Vendor metrics
    total_vendors = models.IntegerField(_('total vendors'), default=0)
    active_vendors = models.IntegerField(_('active vendors'), default=0)
    vendor_sales = models.DecimalField(_('vendor sales'), max_digits=12, decimal_places=3, default=0)
    
    # Timestamp
    calculated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('sales analytics')
        verbose_name_plural = _('sales analytics')
        ordering = ['-period_end']
    
    def __str__(self):
        return f"Analytics: {self.period_start} to {self.period_end}"

class ProductPerformance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='performance')
    
    # Date
    date = models.DateField(_('date'))
    
    # Performance metrics
    views = models.IntegerField(_('views'), default=0)
    clicks = models.IntegerField(_('clicks'), default=0)
    orders = models.IntegerField(_('orders'), default=0)
    quantity_sold = models.IntegerField(_('quantity sold'), default=0)
    revenue = models.DecimalField(_('revenue'), max_digits=12, decimal_places=3, default=0)
    
    # Conversion rates
    conversion_rate = models.DecimalField(_('conversion rate'), max_digits=5, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('product performance')
        verbose_name_plural = _('product performance')
        ordering = ['-date']
    
    def __str__(self):
        return f"Performance of {self.product.name} on {self.date}"

class AffiliatePerformance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    affiliate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='performance')
    
    # Date
    date = models.DateField(_('date'))
    
    # Performance metrics
    referrals = models.IntegerField(_('referrals'), default=0)
    orders = models.IntegerField(_('orders'), default=0)
    revenue = models.DecimalField(_('revenue'), max_digits=12, decimal_places=3, default=0)
    commissions = models.DecimalField(_('commissions'), max_digits=12, decimal_places=3, default=0)
    withdrawals = models.DecimalField(_('withdrawals'), max_digits=12, decimal_places=3, default=0)
    
    # Conversion metrics
    conversion_rate = models.DecimalField(_('conversion rate'), max_digits=5, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('affiliate performance')
        verbose_name_plural = _('affiliate performance')
        ordering = ['-date']
    
    def __str__(self):
        return f"Performance of {self.affiliate.email} on {self.date}"
