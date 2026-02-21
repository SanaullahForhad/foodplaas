# orders/views.py - আপডেটেড ভার্সন

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.utils.translation import gettext as _
from django.db import transaction
from decimal import Decimal
from .models import Cart, CartItem, Order, OrderItem
from products.models import Product
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Q
from datetime import timedelta
import uuid

# ============ HELPER FUNCTIONS ==========

def get_or_create_cart(request):
    """Get or create a cart for the current user/session"""
    if request.user.is_authenticated:
        # ইউজারের জন্য সব কার্ট চেক করুন
        carts = Cart.objects.filter(user=request.user).order_by('-created_at')
        
        if carts.exists():
            # যদি একাধিক কার্ট থাকে, সবচেয়ে recent টি রাখুন, বাকি ডিলিট করুন
            if carts.count() > 1:
                latest_cart = carts.first()
                # ডুপ্লিকেট ডিলিট করুন
                carts.exclude(id=latest_cart.id).delete()
                return latest_cart, False
            else:
                return carts.first(), False
        else:
            # নতুন কার্ট তৈরি করুন
            cart = Cart.objects.create(user=request.user)
            return cart, True
    else:
        # Session-based cart for anonymous users
        session_key = request.session.session_key
        if not session_key:
            request.session.save()
            session_key = request.session.session_key
        
        cart, created = Cart.objects.get_or_create(
            session_key=session_key,
            defaults={'user': None}
        )
        return cart, created

# ============ CART VIEWS ============
@login_required
def view_cart(request):
    """Display full cart page"""
    cart = get_cart(request)
    return render(request, 'orders/cart.html', {'cart': cart})

@login_required
def add_to_cart(request, product_id):
    """Add product to cart"""
    if request.method == 'POST':
        try:
            product = get_object_or_404(Product, id=product_id, is_active=True)
            cart = get_or_create_cart(request)
            
            # 🔴 প্রোডাক্টের প্রাইস চেক করুন
            if not product.price or product.price <= 0:
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': _('Invalid product price')
                    })
                messages.error(request, _('Invalid product price'))
                return redirect('products:product_detail', slug=product.slug)
            
            # Check stock availability
            if product.stock <= 0:
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': _('Product is out of stock')
                    })
                messages.error(request, _('Product is out of stock!'))
                return redirect('products:product_detail', slug=product.slug)
            
            # Check if item already in cart
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={
                    'quantity': 1,
                    'price': product.price  # 🔴 প্রোডাক্টের বর্তমান প্রাইস
                }
            )
            
            if not created:
                # Check if adding more exceeds stock
                if cart_item.quantity + 1 > product.stock:
                    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': _(f'Only {product.stock} items available in stock')
                        })
                    messages.warning(request, _(f'Only {product.stock} items available in stock'))
                    return redirect('products:product_detail', slug=product.slug)
                
                cart_item.quantity += 1
                cart_item.save()
            
            # Calculate cart total
            cart_total = float(cart.get_total())
            
            messages.success(request, _(f'{product.name} added to cart.'))
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'count': cart.items.count(),
                    'cart_total': cart_total,
                    'item_total': float(cart_item.get_total()),
                    'message': _(f'{product.name} added to cart')
                })
            
            return redirect('orders:view_cart')
            
        except Product.DoesNotExist:
            messages.error(request, _('Product not found'))
            return redirect('products:product_list')
        except Exception as e:
            print(f"Error adding to cart: {e}")
            messages.error(request, _('Failed to add product to cart'))
            return redirect('products:product_list')
    
    return redirect('products:product_list')


def get_cart(request):
    """Get cart for current user/session (simplified)"""
    if request.user.is_authenticated:
        # ইউজারের জন্য সব কার্ট চেক করুন
        carts = Cart.objects.filter(user=request.user).order_by('-created_at')
        
        if carts.exists():
            # যদি একাধিক কার্ট থাকে, সবচেয়ে recent টি রাখুন
            if carts.count() > 1:
                latest_cart = carts.first()
                carts.exclude(id=latest_cart.id).delete()
                return latest_cart
            return carts.first()
        else:
            return Cart.objects.create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.save()
            session_key = request.session.session_key
        
        cart, created = Cart.objects.get_or_create(
            session_key=session_key,
            defaults={'user': None}
        )
        return cart

@login_required
def remove_from_cart(request, item_id):
    """Remove item from cart"""
    if request.method == 'POST':
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        product_name = cart_item.product.name
        cart_item.delete()
        
        messages.success(request, _(f'{product_name} removed from cart.'))
        
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            cart = get_or_create_cart(request)
            return JsonResponse({
                'success': True,
                'count': cart.items.count(),
                'message': _(f'{product_name} removed from cart')
            })
        
        return redirect('orders:view_cart')
    
    return redirect('orders:view_cart')


# ============ আপডেটেড ফাংশন ============
@login_required
def update_cart_item(request, item_id):
    """Update cart item quantity via AJAX"""
    if request.method == 'POST':
        try:
            quantity = int(request.POST.get('quantity', 1))
            cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
            
            if quantity <= 0:
                cart_item.delete()
                message = _('Item removed from cart')
            else:
                cart_item.quantity = quantity
                cart_item.save()
                message = _('Cart updated successfully')
            
            # Recalculate cart total
            cart = cart_item.cart
            cart_total = float(cart.get_total())
            item_total = float(cart_item.get_total()) if quantity > 0 else 0
            
            return JsonResponse({
                'success': True,
                'message': message,
                'cart_total': cart_total,
                'item_total': item_total,
                'cart_count': cart.items.count()
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Invalid request'}, status=400)


@login_required(login_url='/users/login/')
def cart_count(request):
    """Get cart item count for AJAX"""
    try:
        cart = Cart.objects.get(user=request.user)
        count = cart.items.count()
    except Cart.DoesNotExist:
        count = 0
    return JsonResponse({'count': count})
    
def cart_sidebar(request):
    """Quick cart sidebar content"""
    cart = get_cart(request)
    return render(request, 'orders/cart_sidebar.html', {'cart': cart})

def get_cart(request):
    """Helper function to get or create cart"""
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
        return cart
    return None

# ============ ORDER VIEWS ============

@login_required
def order_list(request):
    """List user orders"""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    context = {
        'orders': orders,
    }
    return render(request, 'orders/order_list.html', context)


@login_required
def order_detail(request, order_id):
    """View order details"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    context = {
        'order': order,
    }
    return render(request, 'orders/order_detail.html', context)


@login_required
def checkout(request):
    """Checkout page"""
    cart = get_or_create_cart(request)
    
    if not cart.items.exists():
        messages.warning(request, _('Your cart is empty.'))
        return redirect('products:product_list')
    
    context = {
        'cart': cart,
    }
    return render(request, 'orders/checkout.html', context)


# ============ নতুন place_order ফাংশন ============
@login_required
@transaction.atomic
def place_order(request):
    """Place order from cart"""
    cart = Cart.objects.filter(user=request.user).first()
    
    if not cart or cart.items.count() == 0:
        messages.error(request, _('Your cart is empty'))
        return redirect('products:product_list')
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Create order
                order = Order.objects.create(
                    user=request.user,
                    email=request.user.email,
                    phone=request.POST.get('phone', ''),
                    shipping_name=request.POST.get('shipping_name', request.user.get_full_name()),
                    shipping_address=request.POST.get('shipping_address', ''),
                    shipping_city=request.POST.get('shipping_city', 'Kuwait City'),
                    shipping_country='Kuwait',
                    subtotal=cart.get_total(),
                    total=cart.get_total(),
                    payment_method=request.POST.get('payment_method', 'CASH'),
                    customer_note=request.POST.get('customer_note', '')
                )
                
                # Create order items from cart items
                for cart_item in cart.items.all():
                    OrderItem.objects.create(
                        order=order,
                        product=cart_item.product,
                        vendor=cart_item.product.vendor,
                        product_name=cart_item.product.name,
                        sku=cart_item.product.sku,
                        unit_price=cart_item.price,
                        quantity=cart_item.quantity,
                        total_price=cart_item.get_total()
                    )
                    
                    # Update product stock
                    product = cart_item.product
                    product.stock -= cart_item.quantity
                    product.save()
                
                # Clear cart
                cart.items.all().delete()
                
                messages.success(request, _('Order placed successfully!'))
                return redirect('orders:order_confirmation', order_id=order.id)
                
        except Exception as e:
            messages.error(request, _('Failed to place order. Please try again.'))
            return redirect('orders:checkout')
    
    return redirect('orders:checkout')

@login_required
def order_confirmation(request, order_id):
    """Order confirmation page"""
    try:
        order = Order.objects.get(id=order_id, user=request.user)
    except Order.DoesNotExist:
        messages.error(request, _('Order not found'))
        return redirect('orders:order_list')
    
    # Ensure order items are prefetched for efficiency
    order = Order.objects.prefetch_related('items__product').get(id=order_id, user=request.user)
    
    return render(request, 'orders/order_confirmation.html', {'order': order})

@login_required
def cancel_order(request, order_id):
    """Cancel pending order"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    if order.status == Order.Status.PENDING:
        order.status = Order.Status.CANCELLED
        order.save()
        
        # Restore product stock
        for item in order.items.all():
            try:
                product = Product.objects.get(id=item.product.id)
                product.stock += item.quantity
                product.save()
            except Product.DoesNotExist:
                pass
        
        messages.success(request, _('Order cancelled successfully.'))
        
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': True})
        
        return redirect('orders:order_detail', order_id=order.id)
    
    messages.error(request, _('Order cannot be cancelled at this stage.'))
    return redirect('orders:order_detail', order_id=order.id)


# ============ ORDER HISTORY ============

@login_required
def order_history(request):
    """View user's order history"""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(orders, 10)  # Show 10 orders per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'orders': page_obj,
    }
    return render(request, 'orders/order_history.html', context)


# ============ VENDOR ORDER VIEWS ============

@login_required
def vendor_orders(request):
    """Vendor order management"""
    if not request.user.is_vendor:
        messages.error(request, _('Access denied.'))
        return redirect('home')
    
    orders = OrderItem.objects.filter(vendor=request.user).select_related('order').order_by('-order__created_at')
    context = {
        'orders': orders,
    }
    return render(request, 'orders/vendor_orders.html', context)

@login_required
def update_order_status(request, order_id):
    """Update order status (vendor only)"""
    if not request.user.is_vendor:
        return JsonResponse({'success': False, 'error': 'Access denied'})
    
    if request.method == 'POST':
        order = get_object_or_404(Order, id=order_id)
        new_status = request.POST.get('status')
        
        # Verify vendor has items in this order
        if not OrderItem.objects.filter(order=order, vendor=request.user).exists():
            return JsonResponse({'success': False, 'error': 'Access denied'})
        
        order.status = new_status
        order.save()
        
        return JsonResponse({
            'success': True,
            'message': _(f'Order status updated to {order.get_status_display()}')
        })
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})


@staff_member_required
def delivery_dashboard(request):
    """Delivery status dashboard for admin"""
    from django.db.models import Count, Q
    from datetime import timedelta
    
    orders = Order.objects.all().order_by('-created_at')
    
    # Statistics
    total_orders = orders.count()
    pending_delivery = orders.filter(status='SHIPPED').count()
    out_for_delivery = orders.filter(status='PROCESSING').count()
    delivered_today = orders.filter(
        status='DELIVERED',
        delivered_at__date=timezone.now().date()
    ).count()
    
    # Orders by status
    status_counts = orders.values('status').annotate(count=Count('id'))
    
    # Recent deliveries
    recent_deliveries = orders.filter(status='DELIVERED').order_by('-delivered_at')[:10]
    
    # Pending deliveries
    pending_orders = orders.filter(status__in=['SHIPPED', 'PROCESSING'])[:20]
    
    context = {
        'total_orders': total_orders,
        'pending_delivery': pending_delivery,
        'out_for_delivery': out_for_delivery,
        'delivered_today': delivered_today,
        'status_counts': status_counts,
        'recent_deliveries': recent_deliveries,
        'pending_orders': pending_orders,
    }
    
    return render(request, 'orders/delivery_dashboard.html', context)

@staff_member_required
def update_delivery_status(request, order_id):
    """Update delivery status via AJAX"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        order = get_object_or_404(Order, id=order_id)
        new_status = request.POST.get('status')
        
        if new_status in dict(Order.Status.choices):
            order.status = new_status
            if new_status == 'DELIVERED':
                order.delivered_at = timezone.now()
            order.save()
            
            return JsonResponse({
                'success': True,
                'status': order.get_status_display(),
                'status_class': order.status
            })
    
    return JsonResponse({'success': False}, status=400)
