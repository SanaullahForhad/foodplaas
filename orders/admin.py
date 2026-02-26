from django.contrib import admin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe
from django.urls import path
from django.shortcuts import redirect, render
from django.db.models import Count, Sum, F
from .models import Order, OrderItem, Cart, CartItem
from users.models import Notification
import uuid

# ============ Custom Admin Actions ============

@admin.action(description='✅ Mark selected orders as Approved')
def make_approved(modeladmin, request, queryset):
    """Approve selected orders"""
    count = queryset.update(status='APPROVED')

    # Send notifications to customers
    for order in queryset:
        Notification.objects.create(
            id=uuid.uuid4(),
            user=order.user,
            title='Order Approved',
            title_ar='تمت الموافقة على الطلب',
            message=f'Your order #{order.order_number} has been approved and is being processed.',
            message_ar=f'تمت الموافقة على طلبك #{order.order_number} ويتم معالجته الآن.',
            notification_type='ORDER',
            related_object_id=order.id
        )

    messages.success(request, f'{count} order(s) marked as approved.')


@admin.action(description='🔄 Mark selected orders as Processing')
def make_processing(modeladmin, request, queryset):
    """Mark orders as processing"""
    count = queryset.update(status='PROCESSING')
    messages.success(request, f'{count} order(s) marked as processing.')


@admin.action(description='📦 Mark selected orders as Shipped')
def make_shipped(modeladmin, request, queryset):
    """Mark orders as shipped"""
    from django.utils import timezone
    count = queryset.update(status='SHIPPED')
    messages.success(request, f'{count} order(s) marked as shipped.')


@admin.action(description='✅ Mark selected orders as Delivered')
def make_delivered(modeladmin, request, queryset):
    """Mark orders as delivered"""
    from django.utils import timezone
    count = queryset.update(status='DELIVERED', delivered_at=timezone.now())

    # Send notifications
    for order in queryset:
        Notification.objects.create(
            id=uuid.uuid4(),
            user=order.user,
            title='Order Delivered',
            title_ar='تم توصيل الطلب',
            message=f'Your order #{order.order_number} has been delivered. Thank you for shopping with us!',
            message_ar=f'تم توصيل طلبك #{order.order_number}. شكراً لتسوقك معنا!',
            notification_type='ORDER',
            related_object_id=order.id
        )

    messages.success(request, f'{count} order(s) marked as delivered.')


@admin.action(description='❌ Mark selected orders as Cancelled')
def make_cancelled(modeladmin, request, queryset):
    """Cancel selected orders"""
    count = queryset.update(status='CANCELLED')

    # Send notifications
    for order in queryset:
        Notification.objects.create(
            id=uuid.uuid4(),
            user=order.user,
            title='Order Cancelled',
            title_ar='تم إلغاء الطلب',
            message=f'Your order #{order.order_number} has been cancelled.',
            message_ar=f'تم إلغاء طلبك #{order.order_number}.',
            notification_type='ORDER',
            related_object_id=order.id
        )

    messages.success(request, f'{count} order(s) marked as cancelled.')


@admin.action(description='💰 Mark selected orders as Paid')
def make_paid(modeladmin, request, queryset):
    """Mark orders as paid"""
    from django.utils import timezone
    count = queryset.update(payment_status='PAID', paid_at=timezone.now())
    messages.success(request, f'{count} order(s) marked as paid.')


@admin.action(description='📊 Generate Invoice for selected orders')
def generate_invoice(modeladmin, request, queryset):
    """Redirect to invoice generation page"""
    selected = queryset.values_list('id', flat=True)
    return redirect(f'/admin/orders/order/generate-invoice/?ids={",".join(str(id) for id in selected)}')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product', 'vendor', 'product_name', 'sku', 'unit_price', 'quantity', 'total_price']
    can_delete = False
    fields = ['product', 'vendor', 'product_name', 'sku', 'quantity', 'unit_price', 'total_price']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'user_email', 'customer_name', 'total_with_currency', 'status_badge', 'payment_status_badge', 'created_at', 'action_buttons']
    list_filter = ['status', 'payment_status', 'created_at', 'payment_method']
    search_fields = ['order_number', 'user__email', 'email', 'shipping_name', 'shipping_phone']
    readonly_fields = ['order_number', 'created_at', 'updated_at', 'subtotal', 'tax_amount', 'shipping_cost', 'discount_amount', 'total']
    list_per_page = 25
    date_hierarchy = 'created_at'

    # এখানে অ্যাকশনগুলো যোগ করা হলো
    actions = [
        make_approved,
        make_processing,
        make_shipped,
        make_delivered,
        make_cancelled,
        make_paid,
        generate_invoice
    ]

    fieldsets = (
        (_('Order Information'), {
            'fields': ('order_number', 'user', 'status')
        }),
        (_('Customer Information'), {
            'fields': ('email', 'phone')
        }),
        (_('Shipping Address'), {
            'fields': ('shipping_name', 'shipping_address', 'shipping_city', 'shipping_country', 'shipping_postal_code', 'shipping_phone')
        }),
        (_('Billing Address'), {
            'fields': ('billing_name', 'billing_address', 'billing_city', 'billing_country', 'billing_postal_code')
        }),
        (_('Payment'), {
            'fields': ('payment_method', 'payment_status', 'transaction_id', 'paid_at')
        }),
        (_('Financials'), {
            'fields': ('subtotal', 'tax_amount', 'shipping_cost', 'discount_amount', 'total')
        }),
        (_('Affiliate'), {
            'fields': ('affiliate', 'commission_percentage', 'commission_amount'),
            'classes': ('collapse',),
        }),
        (_('Notes'), {
            'fields': ('customer_note', 'admin_note')
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at', 'delivered_at'),
            'classes': ('collapse',),
        }),
    )

    inlines = [OrderItemInline]

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('generate-invoice/', self.admin_site.admin_view(self.invoice_view), name='order-generate-invoice'),
        ]
        return custom_urls + urls

    def invoice_view(self, request):
        """Generate invoices for selected orders"""
        if request.method == 'POST':
            order_ids = request.POST.getlist('order_ids')
            # ইনভয়েস জেনারেট করার লজিক এখানে
            messages.success(request, f'Invoices generated for {len(order_ids)} order(s).')
            return redirect('/admin/orders/order/')

        ids = request.GET.get('ids', '').split(',')
        orders = Order.objects.filter(id__in=ids)
        return render(request, 'admin/orders/generate_invoice.html', {
            'orders': orders,
            'title': 'Generate Invoices'
        })

    # Helper methods for display
    def user_email(self, obj):
        return obj.user.email if obj.user else obj.email
    user_email.short_description = _('Email')
    user_email.admin_order_field = 'user__email'

    def customer_name(self, obj):
        return obj.shipping_name or obj.user.get_full_name() or obj.user.email
    customer_name.short_description = _('Customer')

    def total_with_currency(self, obj):
        return f"{obj.total:.3f} KD"
    total_with_currency.short_description = _('Total')

    def status_badge(self, obj):
        colors = {
            'PENDING': 'warning',
            'PROCESSING': 'info',
            'APPROVED': 'success',
            'SHIPPED': 'primary',
            'DELIVERED': 'success',
            'CANCELLED': 'danger',
            'REFUNDED': 'secondary',
        }
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            colors.get(obj.status, 'secondary'),
            obj.get_status_display()
        )
    status_badge.short_description = _('Status')

    def payment_status_badge(self, obj):
        colors = {
            'PENDING': 'warning',
            'PAID': 'success',
            'FAILED': 'danger',
            'REFUNDED': 'info',
        }
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            colors.get(obj.payment_status, 'secondary'),
            obj.get_payment_status_display()
        )
    payment_status_badge.short_description = _('Payment')

    def action_buttons(self, obj):
        """Display quick action buttons with icons - নিরাপদ এবং ক্লিন ভার্সন"""
        buttons = []
        
        # বাটনের বেসিক স্টাইল
        base_url = f"/admin/orders/order/{obj.id}/change/"
        btn_class = "btn btn-sm"
        btn_style = "margin: 2px; padding: 4px 8px; border-radius: 4px; text-decoration: none; display: inline-block;"

        # স্ট্যাটাস অনুযায়ী বাটন
        status_actions = {
            'PENDING': ('success', '✓ Approve', 'fas fa-check-circle'),
            'APPROVED': ('info', '🔄 Process', 'fas fa-cog'),
            'PROCESSING': ('primary', '📦 Ship', 'fas fa-truck'),
            'SHIPPED': ('success', '✅ Deliver', 'fas fa-check-double'),
        }

        if obj.status in status_actions:
            bg_color, text, icon = status_actions[obj.status]
            buttons.append(
                format_html(
                    '<a class="{}" href="{}" style="background-color: {}; color: white; {}"><i class="{}"></i> {}</a>',
                    btn_class,
                    base_url,
                    {
                        'success': '#28a745',
                        'info': '#17a2b8',
                        'primary': '#007bff',
                    }.get(bg_color, '#6c757d'),
                    btn_style,
                    icon,
                    text
                )
            )

        # ভিউ বাটন সবসময় থাকবে
        buttons.append(
            format_html(
                '<a class="{}" href="{}" style="background-color: #6c757d; color: white; {}"><i class="fas fa-eye"></i> View</a>',
                btn_class,
                base_url,
                btn_style
            )
        )

        return mark_safe(' '.join(buttons)) if buttons else '-'
    action_buttons.short_description = _('Quick Actions')


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order_link', 'product_name', 'vendor_link', 'quantity', 'unit_price', 'total_price']
    list_filter = ['vendor', 'order__status']
    search_fields = ['order__order_number', 'product__name', 'sku', 'vendor__email']
    readonly_fields = ['order', 'product', 'vendor', 'product_name', 'sku', 'unit_price', 'quantity', 'total_price']
    list_per_page = 50

    def order_link(self, obj):
        return format_html('<a href="/admin/orders/order/{}/change/">{}</a>', obj.order.id, obj.order.order_number)
    order_link.short_description = _('Order')

    def vendor_link(self, obj):
        if obj.vendor:
            return format_html('<a href="/admin/users/user/{}/change/">{}</a>', obj.vendor.id, obj.vendor.email)
        return '-'
    vendor_link.short_description = _('Vendor')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user_email', 'items_count', 'total_value', 'created_at', 'updated_at']
    list_filter = ['created_at']
    search_fields = ['user__email', 'session_key']
    readonly_fields = ['user', 'session_key', 'created_at', 'updated_at']

    def user_email(self, obj):
        return obj.user.email if obj.user else 'Anonymous'
    user_email.short_description = _('User')

    def items_count(self, obj):
        return obj.items.count()
    items_count.short_description = _('Items')

    def total_value(self, obj):
        total = sum(item.product.price * item.quantity for item in obj.items.all())
        return f"{total:.3f} KD"
    total_value.short_description = _('Total')


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart_id', 'product_name', 'quantity', 'price', 'created_at']
    list_filter = ['created_at']
    search_fields = ['cart__id', 'product__name', 'cart__user__email']
    readonly_fields = ['cart', 'product', 'quantity', 'created_at']

    def cart_id(self, obj):
        return obj.cart.id
    cart_id.short_description = _('Cart ID')

    def product_name(self, obj):
        return obj.product.name
    product_name.short_description = _('Product')

    def price(self, obj):
        return f"{obj.product.price:.3f} KD"
    price.short_description = _('Price')
