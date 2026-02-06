from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Category, Product, ProductImage, ProductReview

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'alt_text', 'is_primary', 'sort_order']

class ProductReviewInline(admin.TabularInline):
    model = ProductReview
    extra = 0
    fields = ['user', 'rating', 'title', 'is_approved']
    readonly_fields = ['created_at']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'category_type', 'is_active', 'product_count', 'sort_order']
    list_filter = ['category_type', 'is_active']
    search_fields = ['name', 'name_ar']
    prepopulated_fields = {'slug': ['name']}
    ordering = ['sort_order', 'name']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'sku', 'category', 'vendor', 'price', 'stock_quantity', 'status', 'is_active']
    list_filter = ['status', 'is_active', 'is_featured', 'category', 'vendor']
    search_fields = ['name', 'name_ar', 'sku', 'description']
    list_editable = ['price', 'stock_quantity', 'status', 'is_active']
    prepopulated_fields = {'slug': ['name']}
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (_('Basic Information'), {
            'fields': ('name', 'name_ar', 'slug', 'sku', 'description', 'description_ar', 'category', 'vendor')
        }),
        (_('Pricing'), {
            'fields': ('price', 'compare_price', 'cost_price')
        }),
        (_('Inventory'), {
            'fields': ('stock_quantity', 'low_stock_threshold', 'unit')
        }),
        (_('Status & SEO'), {
            'fields': ('status', 'is_active', 'is_featured', 'meta_title', 'meta_description')
        }),
        (_('Dates'), {
            'fields': ('created_at', 'updated_at', 'published_at')
        }),
    )
    
    inlines = [ProductImageInline, ProductReviewInline]

@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'image', 'is_primary', 'sort_order']
    list_filter = ['is_primary']
    search_fields = ['product__name', 'alt_text']

@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'title', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_approved']
    search_fields = ['product__name', 'user__email', 'title', 'comment']
    list_editable = ['is_approved']
    readonly_fields = ['created_at', 'updated_at']
