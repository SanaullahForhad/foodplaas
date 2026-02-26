# products/models.py
from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator
from django.db.models import Avg
import uuid
import random

class Category(models.Model):
    class CategoryType(models.TextChoices):
        GROCERY = 'GROCERY', _('Grocery')
        VEGETABLES = 'VEGETABLES', _('Vegetables')
        FRUITS = 'FRUITS', _('Fruits')
        DRY_FRUITS = 'DRY_FRUITS', _('Dry Fruits')
        FISH_MEAT = 'FISH_MEAT', _('Fish & Meat')
        BAKERY = 'BAKERY', _('Bakery')
        DAIRY = 'DAIRY', _('Dairy & Eggs')
        BEVERAGES = 'BEVERAGES', _('Beverages')
        FROZEN = 'FROZEN', _('Frozen Foods')
        CANNED = 'CANNED', _('Canned Foods')
        SNACKS = 'SNACKS', _('Snacks')
        SPICES = 'SPICES', _('Spices & Condiments')
        ORGANIC = 'ORGANIC', _('Organic')
        IMPORTED = 'IMPORTED', _('Imported')
        OTHER = 'OTHER', _('Other')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_('name'), max_length=100)
    name_ar = models.CharField(_('name (Arabic)'), max_length=100, blank=True)
    slug = models.SlugField(_('slug'), max_length=120, unique=True)
    description = models.TextField(_('description'), blank=True)
    description_ar = models.TextField(_('description (Arabic)'), blank=True)
    
    # 🔥 নতুন ফিল্ড - ইমেজ এবং আইকন
    image = models.ImageField(
        _('category image'),
        upload_to='categories/',
        blank=True,
        null=True,
        help_text=_('Main category image (recommended size: 300x300px)')
    )
    icon = models.CharField(
        _('Font Awesome icon'),
        max_length=50,
        blank=True,
        help_text=_('e.g., fa-apple, fa-carrot, fa-fish (from Font Awesome 6)')
    )
    icon_upload = models.ImageField(
        _('custom icon'),
        upload_to='category_icons/',
        blank=True,
        null=True,
        help_text=_('Upload custom icon (SVG/PNG recommended)')
    )
    
    # ক্যাটাগরি টাইপ
    category_type = models.CharField(
        _('category type'),
        max_length=20,
        choices=CategoryType.choices,
        default=CategoryType.OTHER
    )
    
    # প্যারেন্ট ক্যাটাগরি (সাব-ক্যাটাগরির জন্য)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subcategories',
        verbose_name=_('parent category')
    )
    
    # মেটা তথ্য
    meta_title = models.CharField(_('meta title'), max_length=200, blank=True)
    meta_description = models.TextField(_('meta description'), blank=True)
    
    # স্ট্যাটাস
    is_active = models.BooleanField(_('active'), default=True)
    is_featured = models.BooleanField(_('featured on homepage'), default=False)
    display_order = models.PositiveIntegerField(_('display order'), default=0)
    
    # টাইমস্ট্যাম্প
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('category')
        verbose_name_plural = _('categories')
        ordering = ['display_order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def product_count(self):
        """Get count of active products in this category"""
        return self.products.filter(is_active=True).count()

    def get_icon_html(self):
        """Get HTML for icon display"""
        if self.icon_upload:
            return f'<img src="{self.icon_upload.url}" class="category-icon" alt="{self.name}">'
        elif self.icon:
            return f'<i class="fas {self.icon}"></i>'
        else:
            return '<i class="fas fa-folder"></i>'

class Product(models.Model):
    # UNIT CHOICES
    UNIT_CHOICES = [
        ('KG', 'Kilogram'),
        ('GRAM', 'Gram'),
        ('LITER', 'Liter'),
        ('ML', 'Milliliter'),
        ('PIECE', 'Piece'),
        ('DOZEN', 'Dozen'),
        ('BOX', 'Box'),
        ('CARTON', 'Carton'),
        ('SACK', 'Sack'),
        ('PACK', 'Pack'),
    ]

    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('PENDING', 'Pending Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Vendor & Category
    vendor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='products',
        limit_choices_to={'role': 'VENDOR'}
    )
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')

    # Basic Information
    name = models.CharField(max_length=200)
    name_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)

    # Pricing & Inventory
    price = models.DecimalField(max_digits=10, decimal_places=3, validators=[MinValueValidator(0)])
    compare_at_price = models.DecimalField(max_digits=10, decimal_places=3, blank=True, null=True, verbose_name="Compare at Price")

    unit_type = models.CharField(max_length=20, choices=UNIT_CHOICES, default='KG')
    unit_value = models.DecimalField(max_digits=10, decimal_places=3, default=1.000)
    minimum_order = models.PositiveIntegerField(default=1, help_text="Minimum order quantity for B2B")
    stock = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)

    # Origin & Specifications
    origin = models.CharField(max_length=100, blank=True, help_text="Country of origin")
    origin_ar = models.CharField(max_length=100, blank=True)
    brand = models.CharField(max_length=100, blank=True)
    model_number = models.CharField(max_length=100, blank=True)
    sku = models.CharField(max_length=100, unique=True, blank=True)
    tags = models.CharField(max_length=500, blank=True, help_text="Comma separated tags")

    # Images
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    
    # Video field (newly added)
    video = models.FileField(
        upload_to='products/videos/',
        null=True,
        blank=True,
        verbose_name=_('Product Video'),
        help_text=_('Upload a short product video (MP4, max 30 seconds, 10MB)')
    )

    # Status & Settings
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    is_active = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    featured_until = models.DateTimeField(blank=True, null=True)

    # Commission (for admin use)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10.00)
    affiliate_commission = models.DecimalField(max_digits=5, decimal_places=2, default=5.00)

    # Metadata
    view_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug

        if not self.sku:
            import random
            self.sku = f"{self.category.name[:3].upper() if self.category else 'PRD'}-{random.randint(1000, 9999)}"

        super().save(*args, **kwargs)

    # ==================== Properties & Methods ====================

    @property
    def is_in_stock(self):
        """Check if product is in stock"""
        return self.stock > 0

    @property
    def stock_quantity(self):
        return self.stock

    @property
    def is_low_stock(self):
        """Check if product has low stock"""
        return 0 < self.stock <= self.low_stock_threshold

    @property
    def discount_percentage(self):
        """Calculate discount percentage if compare price exists"""
        if self.compare_at_price and self.compare_at_price > self.price:
            return round(((self.compare_at_price - self.price) / self.compare_at_price) * 100, 1)
        return 0

    @property
    def has_discount(self):
        return self.compare_at_price and self.compare_at_price > self.price

    def get_average_rating(self):
        """Get average rating for this product"""
        reviews = self.reviews.all()
        if reviews.exists():
            return reviews.aggregate(Avg('rating'))['rating__avg'] or 0
        return 0

    def get_rating_count(self):
        """Get count of each rating"""
        reviews = self.reviews.all()
        rating_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for review in reviews:
            rating_counts[review.rating] += 1
        return rating_counts

    def get_related_products(self, limit=4):
        """Get related products based on category"""
        return Product.objects.filter(
            category=self.category,
            is_active=True,
            status='APPROVED'
        ).exclude(id=self.id)[:limit]


class ProductImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/gallery/')
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', 'created_at']

    def __str__(self):
        return f"Image for {self.product.name}"


class ProductReview(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(choices=[(i, i) for i in range(1, 6)])
    title = models.CharField(max_length=200, blank=True)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_verified_purchase = models.BooleanField(default=False)

    class Meta:
        unique_together = ['product', 'user']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} - {self.product.name} - {self.rating}★"

    @classmethod
    def get_average_rating(cls, product_id):
        """Get average rating for a product"""
        reviews = cls.objects.filter(product_id=product_id)
        if reviews.exists():
            return reviews.aggregate(Avg('rating'))['rating__avg'] or 0
        return 0
