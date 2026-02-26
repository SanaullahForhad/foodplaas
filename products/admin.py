from django.contrib import admin
from django.contrib import messages
from django.utils.html import format_html
from django.urls import path
from django.shortcuts import render, redirect
from django.http import HttpResponseRedirect
from django.db.models import Count, Avg, Q
from django.utils.translation import gettext_lazy as _
from django.db import models
from .models import Category, Product, ProductImage, ProductReview
from users.models import Notification
import uuid


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'is_primary']


class ProductReviewInline(admin.TabularInline):
    model = ProductReview
    extra = 0
    readonly_fields = ['user', 'rating', 'comment', 'created_at']
    can_delete = False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category_type', 'display_order', 'is_active',
        'is_featured', 'product_count_display', 'display_icon', 
        'display_image_thumbnail', 'icon_preview', 'created_at'
    ]
    list_filter = ['category_type', 'is_active', 'is_featured', 'parent']
    search_fields = ['name', 'name_ar', 'description']
    prepopulated_fields = {'slug': ['name']}
    list_editable = ['display_order', 'is_active', 'is_featured']
    readonly_fields = ['id', 'created_at', 'updated_at']
    list_per_page = 25

    fieldsets = (
        (_('Basic Information'), {
            'fields': (
                'name', 'name_ar', 'slug', 'category_type', 'parent',
                'description', 'description_ar'
            )
        }),
        (_('Images & Icons'), {
            'fields': (
                'image',
                'icon',
                'icon_upload',
            ),
            'description': _('Upload category image or use Font Awesome icon (e.g., fa-apple, fa-carrot)')
        }),
        (_('SEO & Display'), {
            'fields': (
                'meta_title', 'meta_description',
                'display_order', 'is_active', 'is_featured'
            )
        }),
        (_('System Info'), {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.annotate(
            product_count_annotated=models.Count('products', filter=models.Q(products__is_active=True))
        )

    def product_count_display(self, obj):
        """Display number of products in category - FIXED VERSION"""
        # annotated value নিন, যদি না থাকে তাহলে সরাসরি কাউন্ট করুন
        count = getattr(obj, 'product_count_annotated', 0)
        if count == 0:
            count = obj.products.filter(is_active=True).count()

        url = f'/admin/products/product/?category__id__exact={obj.id}'

        # format_html ঠিকমতো ব্যবহার করুন - count ভেরিয়েবল পাস করতে হবে
        if count > 0:
            return format_html(
                '<a href="{}" style="background: #28a745; color: white; padding: 3px 8px; border-radius: 12px; text-decoration: none;">{}</a>',
                url,  # first variable for {}
                count  # second variable for {}
            )
        else:
            return format_html(
                '<span style="background: #6c757d; color: white; padding: 3px 8px; border-radius: 12px;">{}</span>',
                count  # variable for {}
            )
    product_count_display.short_description = _('Products')

    def display_icon(self, obj):
        """Display icon preview in admin list"""
        if obj.icon:
            return format_html('<i class="fas {}" style="font-size: 20px; color: #1A5D1A;"></i>', obj.icon)
        elif obj.icon_upload and obj.icon_upload.name:
            return format_html('<img src="{}" style="height: 30px; width: 30px; object-fit: contain;" />', obj.icon_upload.url)
        return '-'
    display_icon.short_description = _('Icon')

    def display_image_thumbnail(self, obj):
        """Display image thumbnail in admin list"""
        if obj.image and obj.image.name:
            return format_html('<img src="{}" style="height: 50px; width: 50px; object-fit: cover; border-radius: 5px;" />', obj.image.url)
        return '-'
    display_image_thumbnail.short_description = _('Image')

    def icon_preview(self, obj):
        """Alternative icon preview method (for compatibility)"""
        if obj.icon_upload and obj.icon_upload.name:
            return format_html(
                '<img src="{}" style="width: 30px; height: 30px; object-fit: contain;">',
                obj.icon_upload.url
            )
        elif obj.icon:
            return format_html('<i class="fas {}" style="font-size: 24px; color: #1A5D1A;"></i>', obj.icon)
        return '-'
    icon_preview.short_description = 'Icon'

    @admin.action(description='🌟 Mark as Featured')
    def make_featured(self, request, queryset):
        queryset.update(is_featured=True)
        self.message_user(request, f'{queryset.count()} categories marked as featured.')

    @admin.action(description='⭐ Remove from Featured')
    def remove_featured(self, request, queryset):
        queryset.update(is_featured=False)
        self.message_user(request, f'{queryset.count()} categories removed from featured.')

    @admin.action(description='✅ Activate categories')
    def activate_categories(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f'{queryset.count()} categories activated successfully.')

    @admin.action(description='❌ Deactivate categories')
    def deactivate_categories(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f'{queryset.count()} categories deactivated successfully.')


@admin.action(description='✅ Approve selected products')
def approve_products(modeladmin, request, queryset):
    """One-click approve products and notify vendors"""
    count = 0
    for product in queryset:
        if product.status != 'APPROVED':
            product.status = 'APPROVED'
            product.is_active = True
            product.save()
            count += 1

            # Send notification to vendor
            Notification.objects.create(
                id=uuid.uuid4(),
                user=product.vendor,
                title='Product Approved',
                title_ar='تمت الموافقة على المنتج',
                message=f'Your product "{product.name}" has been approved and is now live on Foodplaas.',
                message_ar=f'تمت الموافقة على منتجك "{product.name_ar if product.name_ar else product.name}" وهو الآن متاح على فودبلس.',
                notification_type='PRODUCT',
                related_object_id=product.id
            )

    messages.success(request, f'{count} product(s) approved successfully.')


@admin.action(description='❌ Reject selected products (with reason)')
def reject_products(modeladmin, request, queryset):
    """Redirect to rejection reason page"""
    selected = queryset.values_list('id', flat=True)
    return HttpResponseRedirect(f'/admin/products/product/reject/?ids={",".join(str(id) for id in selected)}')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    inlines = [ProductImageInline, ProductReviewInline]
    list_display = [
        'name', 'vendor_link', 'category', 'price', 'stock',
        'status_badge', 'is_featured', 'created_at', 'action_buttons'
    ]
    list_filter = ['status', 'category', 'is_featured', 'is_active', 'unit_type']
    search_fields = ['name', 'name_ar', 'sku', 'vendor__email']
    readonly_fields = ['id', 'created_at', 'updated_at', 'view_count']
    list_per_page = 25
    actions = [approve_products, reject_products]

    fieldsets = (
        ('Basic Information', {
            'fields': ('vendor', 'category', 'name', 'name_ar', 'slug')
        }),
        ('Pricing & Inventory', {
            'fields': ('price', 'unit_type', 'unit_value', 'minimum_order', 'stock', 'low_stock_threshold')
        }),
        ('Description', {
            'fields': ('description', 'description_ar')
        }),
        ('Origin & Specifications', {
            'fields': ('origin', 'origin_ar', 'model_number', 'sku')
        }),
        ('Status & Settings', {
            'fields': ('status', 'is_active', 'is_featured', 'featured_until', 'tags')
        }),
        ('Metadata', {
            'fields': ('id', 'view_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    prepopulated_fields = {'slug': ('name',)}

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('reject/', self.admin_site.admin_view(self.reject_view), name='product-reject'),
        ]
        return custom_urls + urls

    def reject_view(self, request):
        """Custom view for product rejection with reason"""
        if request.method == 'POST':
            product_ids = request.POST.getlist('product_ids')
            reason = request.POST.get('reason', 'Quality standards not met')

            for pid in product_ids:
                try:
                    product = Product.objects.get(id=pid)
                    product.status = 'REJECTED'
                    product.is_active = False
                    product.save()

                    # Send rejection notification
                    Notification.objects.create(
                        id=uuid.uuid4(),
                        user=product.vendor,
                        title='Product Rejected',
                        title_ar='تم رفض المنتج',
                        message=f'Your product "{product.name}" has been rejected. Reason: {reason}',
                        message_ar=f'تم رفض منتجك "{product.name_ar if product.name_ar else product.name}". السبب: {reason}',
                        notification_type='PRODUCT',
                        related_object_id=product.id
                    )

                except Product.DoesNotExist:
                    continue

            messages.success(request, f'{len(product_ids)} product(s) rejected.')
            return redirect('/admin/products/product/')

        ids = request.GET.get('ids', '').split(',')
        products = Product.objects.filter(id__in=ids)
        return render(request, 'admin/products/reject_form.html', {
            'products': products,
            'title': 'Reject Products'
        })

    # Helper methods for display
    def vendor_link(self, obj):
        if obj.vendor:
            return format_html(
                '<a href="/admin/users/user/{}/">{}</a>',
                obj.vendor.id, obj.vendor.email
            )
        return "-"
    vendor_link.short_description = 'Vendor'

    def status_badge(self, obj):
        colors = {
            'DRAFT': 'gray',
            'PENDING': 'orange',
            'APPROVED': 'green',
            'REJECTED': 'red',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 7px; border-radius: 3px;">{}</span>',
            colors.get(obj.status, 'gray'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def action_buttons(self, obj):
        if obj.status == 'PENDING':
            return format_html(
                '<a class="button" href="{}" style="background: #28a745; color: white; padding: 5px 10px; margin-right: 5px; border-radius: 3px; text-decoration: none;">✓ Approve</a>'
                '<a class="button" href="{}" style="background: #dc3545; color: white; padding: 5px 10px; border-radius: 3px; text-decoration: none;">✗ Reject</a>',
                f'/admin/products/product/{obj.id}/change/',
                f'/admin/products/product/reject/?ids={obj.id}'
            )
        return "-"
    action_buttons.short_description = 'Actions'
