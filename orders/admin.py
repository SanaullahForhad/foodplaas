from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Order, OrderItem, Cart, CartItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product', 'vendor', 'product_name', 'sku', 'unit_price', 'quantity', 'total_price']
    can_delete = False

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'user', 'email', 'total', 'status', 'payment_status', 'created_at']
    list_filter = ['status', 'payment_status', 'created_at']
    search_fields = ['order_number', 'user__email', 'email', 'shipping_name']
    readonly_fields = ['order_number', 'created_at', 'updated_at', 'subtotal', 'tax_amount', 'shipping_cost', 'discount_amount', 'total']
    
    fieldsets = (
        (_('Order Information'), {
            'fields': ('order_number', 'user', 'status')
        }),
        (_('Customer Information'), {
            'fields': ('email', 'phone')
        }),
        (_('Shipping Address'), {
            'fields': ('shipping_name', 'shipping_address', 'shipping_city', 'shipping_country', 'shipping_postal_code')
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
            'fields': ('affiliate', 'commission_percentage', 'commission_amount')
        }),
        (_('Notes'), {
            'fields': ('customer_note', 'admin_note')
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at', 'delivered_at')
        }),
    )
    
    inlines = [OrderItemInline]

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'vendor', 'quantity', 'unit_price', 'total_price']
    list_filter = ['vendor']
    search_fields = ['order__order_number', 'product__name', 'sku']

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'session_key', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__email', 'session_key']

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart', 'product', 'quantity', 'created_at']
    list_filter = ['created_at']
    search_fields = ['cart__id', 'product__name']
