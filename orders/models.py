from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.contrib.auth import get_user_model
import uuid
import random
from datetime import datetime

User = get_user_model()

class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        CONFIRMED = 'CONFIRMED', _('Confirmed')
        PROCESSING = 'PROCESSING', _('Processing')
        SHIPPED = 'SHIPPED', _('Shipped')
        DELIVERED = 'DELIVERED', _('Delivered')
        CANCELLED = 'CANCELLED', _('Cancelled')
        REFUNDED = 'REFUNDED', _('Refunded')

    class PaymentStatus(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        AUTHORIZED = 'AUTHORIZED', _('Authorized')
        PAID = 'PAID', _('Paid')
        PARTIALLY_PAID = 'PARTIALLY_PAID', _('Partially Paid')
        PARTIALLY_REFUNDED = 'PARTIALLY_REFUNDED', _('Partially Refunded')
        REFUNDED = 'REFUNDED', _('Refunded')
        VOIDED = 'VOIDED', _('Voided')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(_('order number'), max_length=20, unique=True)

    # Customer information
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    email = models.EmailField(_('email'))
    phone = models.CharField(_('phone'), max_length=20)

    # Shipping address
    shipping_name = models.CharField(_('shipping name'), max_length=100)
    shipping_address = models.TextField(_('shipping address'))
    shipping_city = models.CharField(_('shipping city'), max_length=100)
    shipping_country = models.CharField(_('shipping country'), max_length=100, default='Kuwait')
    shipping_postal_code = models.CharField(_('postal code'), max_length=20, blank=True)

    # Billing address (optional - same as shipping by default)
    billing_name = models.CharField(_('billing name'), max_length=100, blank=True)
    billing_address = models.TextField(_('billing address'), blank=True)
    billing_city = models.CharField(_('billing city'), max_length=100, blank=True)
    billing_country = models.CharField(_('billing country'), max_length=100, blank=True)
    billing_postal_code = models.CharField(_('billing postal code'), max_length=20, blank=True)

    # Order details
    subtotal = models.DecimalField(_('subtotal'), max_digits=12, decimal_places=3, default=0)
    tax_amount = models.DecimalField(_('tax amount'), max_digits=12, decimal_places=3, default=0)
    shipping_cost = models.DecimalField(_('shipping cost'), max_digits=10, decimal_places=3, default=0)
    discount_amount = models.DecimalField(_('discount amount'), max_digits=10, decimal_places=3, default=0)
    total = models.DecimalField(_('total'), max_digits=12, decimal_places=3, default=0)

    # Payment information (READY FOR STRIPE/SSLCOMMERZ INTEGRATION)
    payment_method = models.CharField(_('payment method'), max_length=50, blank=True)
    payment_status = models.CharField(
        _('payment status'),
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING
    )
    transaction_id = models.CharField(_('transaction ID'), max_length=100, blank=True)

    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    # Notes
    customer_note = models.TextField(_('customer note'), blank=True)
    admin_note = models.TextField(_('admin note'), blank=True)

    # Affiliate referral
    affiliate = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='referral_orders')
    commission_percentage = models.DecimalField(_('commission percentage'), max_digits=5, decimal_places=2, default=0)
    commission_amount = models.DecimalField(_('commission amount'), max_digits=10, decimal_places=3, default=0)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(_('paid at'), null=True, blank=True)
    delivered_at = models.DateTimeField(_('delivered at'), null=True, blank=True)

    class Meta:
        verbose_name = _('order')
        verbose_name_plural = _('orders')
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.order_number}"

    def save(self, *args, **kwargs):
        if not self.order_number:
            # Generate order number: FP-YYYYMMDD-XXXXX
            date_str = datetime.now().strftime('%Y%m%d')
            random_str = str(random.randint(10000, 99999))
            self.order_number = f"FP-{date_str}-{random_str}"
        
        # Generate order number if not exists
        if not self.order_number:
            date_str = datetime.now().strftime('%Y%m%d')
            random_str = str(random.randint(10000, 99999))
            self.order_number = f"FP-{date_str}-{random_str}"
            
            # Ensure uniqueness
            while Order.objects.filter(order_number=self.order_number).exists():
                random_str = str(random.randint(10000, 99999))
                self.order_number = f"FP-{date_str}-{random_str}"
        
        super().save(*args, **kwargs)

    @property
    def item_count(self):
        return self.items.count()

class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    vendor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='order_items')

    product_name = models.CharField(_('product name'), max_length=200)
    sku = models.CharField(_('SKU'), max_length=50)
    unit_price = models.DecimalField(_('unit price'), max_digits=10, decimal_places=3)
    quantity = models.PositiveIntegerField(_('quantity'), default=1)
    total_price = models.DecimalField(_('total price'), max_digits=10, decimal_places=3)

    # For inventory tracking
    shipped_quantity = models.PositiveIntegerField(_('shipped quantity'), default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('order item')
        verbose_name_plural = _('order items')

    def __str__(self):
        return f"{self.quantity} x {self.product_name}"

class Cart(models.Model):
    # আপনার existing fields...
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='carts'
    )
    session_key = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # এক ইউজারের জন্য একটিমাত্র কার্ট নিশ্চিত করুন
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(user__isnull=False),
                name='unique_user_cart'
            ),
            models.UniqueConstraint(
                fields=['session_key'],
                condition=models.Q(session_key__isnull=False),
                name='unique_session_cart'
            ),
        ]

    def __str__(self):
        if self.user:
            return f"Cart for {self.user.email}"
        return f"Cart (Session: {self.session_key})"
    
    # ✅ এই মেথডটি যোগ করুন
    def get_total(self):
        """Calculate cart total"""
        total = 0
        for item in self.items.all():
            total += item.get_total()
        return total
    
    def get_item_count(self):
        """Get total number of items in cart"""
        return self.items.count()


class CartItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=3)  # Price at time of adding
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['cart', 'product']

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    def get_total(self):
        return self.quantity * self.price
