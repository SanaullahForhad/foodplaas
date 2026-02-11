from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
import uuid
from django.db import models

User = get_user_model()

class Category(models.Model):
    class CategoryType(models.TextChoices):
        GROCERY = 'GROCERY', _('Grocery')
        VEGETABLES = 'VEGETABLES', _('Vegetables')
        FRUITS = 'FRUITS', _('Fruits')
        DRY_FRUITS = 'DRY_FRUITS', _('Dry Fruits')
        FISH_MEAT = 'FISH_MEAT', _('Fish & Meat')
        BAKERY = 'BAKERY', _('Bakery')
        OTHER = 'OTHER', _('Other')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_('name'), max_length=100)
    name_ar = models.CharField(_('name (Arabic)'), max_length=100, blank=True)
    slug = models.SlugField(_('slug'), unique=True)
    category_type = models.CharField(
        _('category type'),
        max_length=20,
        choices=CategoryType.choices,
        default=CategoryType.GROCERY
    )
    description = models.TextField(_('description'), blank=True)
    description_ar = models.TextField(_('description (Arabic)'), blank=True)
    image = models.ImageField(_('image'), upload_to='categories/', blank=True, null=True)
    is_active = models.BooleanField(_('active'), default=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    sort_order = models.IntegerField(_('sort order'), default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('category')
        verbose_name_plural = _('categories')
        ordering = ['sort_order', 'name']
    
    def __str__(self):
        return self.name
    
    @property
    def product_count(self):
        return self.products.filter(is_active=True).count()

class Product(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', _('Draft')
        PENDING = 'PENDING', _('Pending Approval')
        APPROVED = 'APPROVED', _('Approved')
        REJECTED = 'REJECTED', _('Rejected')
        OUT_OF_STOCK = 'OUT_OF_STOCK', _('Out of Stock')
        DISCONTINUED = 'DISCONTINUED', _('Discontinued')
    
    class Unit(models.TextChoices):
        KILOGRAM = 'KG', _('Kilogram')
        GRAM = 'G', _('Gram')
        LITER = 'L', _('Liter')
        MILLILITER = 'ML', _('Milliliter')
        PIECE = 'PC', _('Piece')
        PACK = 'PK', _('Pack')
        BOX = 'BX', _('Box')
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sku = models.CharField(_('SKU'), max_length=50, unique=True)
    name = models.CharField(_('name'), max_length=200)
    name_ar = models.CharField(_('name (Arabic)'), max_length=200, blank=True)
    slug = models.SlugField(_('slug'), unique=True)
    description = models.TextField(_('description'), blank=True)
    description_ar = models.TextField(_('description (Arabic)'), blank=True)
    view_count = models.PositiveIntegerField(default=0)
    
    # Pricing
    price = models.DecimalField(_('price'), max_digits=10, decimal_places=3)
    compare_price = models.DecimalField(_('compare at price'), max_digits=10, decimal_places=3, null=True, blank=True)
    cost_price = models.DecimalField(_('cost price'), max_digits=10, decimal_places=3, null=True, blank=True)
    
    # Inventory
    stock_quantity = models.IntegerField(_('stock quantity'), default=0)
    low_stock_threshold = models.IntegerField(_('low stock threshold'), default=10)
    unit = models.CharField(_('unit'), max_length=10, choices=Unit.choices, default=Unit.PIECE)
    
    # Relationships
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')
    vendor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='products', limit_choices_to={'role': User.Role.VENDOR})
    
    # Status
    status = models.CharField(_('status'), max_length=20, choices=Status.choices, default=Status.DRAFT)
    is_active = models.BooleanField(_('active'), default=True)
    is_featured = models.BooleanField(_('featured'), default=False)
    
    # SEO
    meta_title = models.CharField(_('meta title'), max_length=200, blank=True)
    meta_description = models.TextField(_('meta description'), blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(_('published at'), null=True, blank=True)
    
    class Meta:
        verbose_name = _('product')
        verbose_name_plural = _('products')
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    @property
    def is_in_stock(self):
        return self.stock_quantity > 0
    
    @property
    def is_low_stock(self):
        return 0 < self.stock_quantity <= self.low_stock_threshold
    
    @property
    def discount_percentage(self):
        if self.compare_price and self.compare_price > self.price:
            return round(((self.compare_price - self.price) / self.compare_price) * 100, 2)
        return 0

class ProductImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(_('image'), upload_to='products/')
    alt_text = models.CharField(_('alt text'), max_length=200, blank=True)
    is_primary = models.BooleanField(_('primary image'), default=False)
    sort_order = models.IntegerField(_('sort order'), default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _('product image')
        verbose_name_plural = _('product images')
        ordering = ['sort_order', '-is_primary']
    
    def __str__(self):
        return f"Image for {self.product.name}"

class ProductReview(models.Model):
    """Product review model"""
    RATING_CHOICES = [
        (1, '1 Star'),
        (2, '2 Stars'),
        (3, '3 Stars'),
        (4, '4 Stars'),
        (5, '5 Stars'),
    ]
    
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.IntegerField(choices=RATING_CHOICES)
    title = models.CharField(max_length=200)
    comment = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

def get_average_rating(self):
    """Calculate average rating"""
    reviews = self.reviews.filter(is_approved=True)
    if reviews.exists():
        total_rating = sum(review.rating for review in reviews)
        return total_rating / reviews.count()
    return 0

def get_discount_percentage(self):
    """Calculate discount percentage"""
    if self.compare_price and self.compare_price > self.price:
        discount = ((self.compare_price - self.price) / self.compare_price) * 100
        return round(discount)
    return 0

def get_rating_count(self):
    """Get count of each rating"""
    reviews = self.reviews.filter(is_approved=True)
    rating_counts = {str(i): 0 for i in range(1, 6)}
    
    for review in reviews:
        rating_counts[str(review.rating)] += 1
    
    return rating_counts
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user} - {self.product} - {self.rating}"
