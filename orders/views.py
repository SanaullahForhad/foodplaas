# 	orders/views.py - আপডেটেড ভার্সন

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
from wallet.models import Wallet, Transaction


# ============ HELPER FUNCTIONS ==========

def get_or_create_cart(request):
    """Get or create a cart for the current user/session"""
    try:
        if request.user.is_authenticated:
            # ইউজারের জন্য সব কার্ট চেক করুন
            carts = Cart.objects.filter(user=request.user).order_by('-created_at')
            
            if carts.exists():
                # যদি একাধিক কার্ট থাকে, সবচেয়ে recent টি রাখুন
                if carts.count() > 1:
                    latest_cart = carts.first()
                    # ডুপ্লিকেট ডিলিট করুন
                    carts.exclude(id=latest_cart.id).delete()
                    return latest_cart, False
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
    except Exception as e:
        print(f"Get or create cart error: {e}")
        # এরর হলে নতুন কার্ট তৈরি করুন
        if request.user.is_authenticated:
            return Cart.objects.create(user=request.user), True
        else:
            session_key = request.session.session_key or 'temp'
            return Cart.objects.create(session_key=session_key), True

# ============ CART VIEWS ============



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
                    'price': product.price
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
            
            # কার্ট কাউন্ট বের করুন
            cart_count = cart.items.count()

            messages.success(request, _(f'{product.name} added to cart.'))

            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'count': cart_count,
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

def add_to_cart(request, product_id):
    """Add product to cart - UUID সাপোর্ট সহ"""
    if request.method == 'POST':
        try:
            print(f"=== add_to_cart called with product_id: {product_id} ===")
            
            # UUID কে স্ট্রিং হিসেবে নিন
            if isinstance(product_id, uuid.UUID):
                product_id = str(product_id)
            
            # প্রোডাক্ট খুঁজুন (UUID স্ট্রিং দিয়ে)
            try:
                product = Product.objects.get(id=product_id, is_active=True)
                print(f"Product found: {product.name}")
            except Product.DoesNotExist:
                print(f"Product not found with ID: {product_id}")
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': _('Product not found')
                    })
                messages.error(request, _('Product not found'))
                return redirect('products:product_list')
            
            # কার্ট পান
            cart = get_cart(request)
            print(f"Cart: {cart.id}")
            
            # প্রোডাক্টের প্রাইস চেক করুন
            if not product.price or product.price <= 0:
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': _('Invalid product price')
                    })
                messages.error(request, _('Invalid product price'))
                return redirect('products:product_detail', slug=product.slug)

            # স্টক চেক করুন
            if product.stock <= 0:
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': _('Product is out of stock')
                    })
                messages.error(request, _('Product is out of stock!'))
                return redirect('products:product_detail', slug=product.slug)

            # কার্ট আইটেম খুঁজুন বা তৈরি করুন
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={
                    'quantity': 1,
                    'price': product.price
                }
            )
            print(f"Cart item created: {created}")

            if not created:
                # স্টক চেক করুন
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
                print(f"Cart item quantity updated to: {cart_item.quantity}")

            # কার্ট টোটাল ক্যালকুলেট করুন
            cart_total = float(cart.get_total())
            cart_count = cart.items.count()
            
            print(f"Cart count: {cart_count}")

            messages.success(request, _(f'{product.name} added to cart.'))

            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                response_data = {
                    'success': True,
                    'count': cart_count,
                    'cart_total': cart_total,
                    'item_total': float(cart_item.get_total()),
                    'message': _(f'{product.name} added to cart')
                }
                print(f"AJAX response: {response_data}")
                return JsonResponse(response_data)

            return redirect('orders:view_cart')

        except Exception as e:
            print(f"Error adding to cart: {e}")
            import traceback
            traceback.print_exc()
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': _('Failed to add product to cart')
                })
            messages.error(request, _('Failed to add product to cart'))
            return redirect('products:product_list')

    return redirect('products:product_list')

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

@login_required
def view_cart(request):
    """Display full cart page"""
    try:
        cart = get_cart(request)
        
        # কার্ট চেক করুন
        if not cart:
            print("No cart found, creating new one")
            cart = Cart.objects.create(user=request.user)
        
        # কার্ট আইটেমগুলো নিন
        cart_items = cart.items.all().select_related('product')
        items_count = cart_items.count()
        
        # টোটাল ক্যালকুলেট করুন
        subtotal = cart.get_total()
        
        # শিপিং কস্ট (ফিক্সড)
        shipping_cost = Decimal('2.500')  # 2.5 KD
        
        # ট্যাক্স (5%)
        tax_rate = Decimal('0.05')
        tax_amount = subtotal * tax_rate
        
        # গ্র্যান্ড টোটাল
        total = subtotal + shipping_cost + tax_amount
        
        # ডিবাগ তথ্য
        print(f"View Cart - User: {request.user.id}, Cart ID: {cart.id}, Items: {items_count}")
        if items_count > 0:
            print("Cart Items:")
            for item in cart_items:
                print(f"  - {item.product.name}: {item.quantity} x {item.price} = {item.get_total()}")
        
        context = {
            'cart': cart,
            'cart_items': cart_items,
            'items_count': items_count,
            'subtotal': subtotal,
            'shipping_cost': shipping_cost,
            'tax_amount': tax_amount,
            'total': total,
            'CURRENCY_SYMBOL': 'KD',
        }
        
        return render(request, 'orders/cart.html', context)
        
    except Exception as e:
        print(f"View cart error: {e}")
        import traceback
        traceback.print_exc()
        
        # এরর হলে খালি কার্ট দেখান
        messages.error(request, _('Error loading cart. Please try again.'))
        
        context = {
            'cart': None,
            'cart_items': [],
            'items_count': 0,
            'subtotal': 0,
            'shipping_cost': 0,
            'tax_amount': 0,
            'total': 0,
            'CURRENCY_SYMBOL': 'KD',
        }
        return render(request, 'orders/cart.html', context)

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

def cart_count(request):
    """Get cart item count for AJAX"""
    try:
        print(f"=== cart_count called ===")
        print(f"User authenticated: {request.user.is_authenticated}")
        
        count = 0
        cart = None
        
        if request.user.is_authenticated:
            print(f"User ID: {request.user.id}")
            # ইউজারের সব কার্ট চেক করুন
            carts = Cart.objects.filter(user=request.user).order_by('-created_at')
            
            if carts.exists():
                # যদি একাধিক কার্ট থাকে, সবচেয়ে recent টি নিন
                cart = carts.first()
                if carts.count() > 1:
                    # ডুপ্লিকেট কার্ট ডিলিট করুন
                    carts.exclude(id=cart.id).delete()
                    print(f"Deleted duplicate carts, kept cart {cart.id}")
                
                count = cart.items.count()
                print(f"Cart found: {cart.id}, Items count: {count}")
                if count > 0:
                    print(f"Cart items: {[item.product.name for item in cart.items.all()]}")
            else:
                # নতুন কার্ট তৈরি করুন
                cart = Cart.objects.create(user=request.user)
                count = 0
                print(f"New cart created: {cart.id}")
        else:
            # Session-based cart for anonymous users
            session_key = request.session.session_key
            if not session_key:
                request.session.save()
                session_key = request.session.session_key
                print(f"New session key created: {session_key}")
            
            cart = Cart.objects.filter(session_key=session_key).first()
            if cart:
                count = cart.items.count()
                print(f"Session cart found: {cart.id}, Items count: {count}")
                if count > 0:
                    print(f"Session cart items: {[item.product.name for item in cart.items.all()]}")
            else:
                print(f"No session cart found for key: {session_key}")
                # নতুন সেশন কার্ট তৈরি করুন
                cart = Cart.objects.create(session_key=session_key)
                print(f"New session cart created: {cart.id}")
                count = 0
        
        response_data = {'count': count}
        print(f"Response data: {response_data}")
        return JsonResponse(response_data)
        
    except Exception as e:
        print(f"Cart count error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'count': 0})

def get_cart(request):
    """Get or create cart for current user/session"""
    try:
        if request.user.is_authenticated:
            # ইউজারের জন্য সব কার্ট চেক করুন
            carts = Cart.objects.filter(user=request.user).order_by('-created_at')
            
            if carts.exists():
                # যদি একাধিক কার্ট থাকে, সবচেয়ে recent টি রাখুন
                if carts.count() > 1:
                    latest_cart = carts.first()
                    # ডুপ্লিকেট ডিলিট করুন
                    deleted_count = carts.exclude(id=latest_cart.id).delete()[0]
                    print(f"Deleted {deleted_count} duplicate carts for user {request.user.id}")
                    return latest_cart
                return carts.first()
            else:
                # নতুন কার্ট তৈরি করুন
                cart = Cart.objects.create(user=request.user)
                print(f"New cart created for user {request.user.id} with ID: {cart.id}")
                return cart
        else:
            # Session-based cart for anonymous users
            session_key = request.session.session_key
            if not session_key:
                request.session.save()
                session_key = request.session.session_key
                print(f"New session key created: {session_key}")

            cart, created = Cart.objects.get_or_create(
                session_key=session_key,
                defaults={'user': None}
            )
            
            if created:
                print(f"New session cart created with key: {session_key}, ID: {cart.id}")
            else:
                print(f"Existing session cart found: {cart.id} for key: {session_key}")
                
            return cart
            
    except Exception as e:
        print(f"Get cart error: {e}")
        import traceback
        traceback.print_exc()
        
        # এরর হলে নতুন কার্ট তৈরি করুন
        if request.user.is_authenticated:
            return Cart.objects.create(user=request.user)
        else:
            session_key = request.session.session_key or 'temp'
            return Cart.objects.create(session_key=session_key)


def cart_sidebar(request):
    """Quick cart sidebar content"""
    try:
        cart = get_cart(request)
        
        # কার্ট আইটেমের সংখ্যা চেক করুন
        items_count = cart.items.count() if cart else 0
        print(f"Cart sidebar: Cart ID {cart.id if cart else 'None'}, Items: {items_count}")
        
        # টোটাল ক্যালকুলেট করুন
        cart_total = cart.get_total() if cart else 0
        
        # আইটেমগুলো প্রিন্ট করুন (ডিবাগ)
        if items_count > 0:
            print("Cart items:")
            for item in cart.items.all():
                print(f"  - {item.product.name}: {item.quantity} x {item.price} = {item.get_total()}")
        
        context = {
            'cart': cart,
            'cart_items': cart.items.all() if cart else [],
            'items_count': items_count,
            'cart_total': cart_total,
            'CURRENCY_SYMBOL': 'KD',
        }
        
        return render(request, 'orders/cart_sidebar.html', context)
        
    except Exception as e:
        print(f"Cart sidebar error: {e}")
        import traceback
        traceback.print_exc()
        
        # এরর হলে খালি কার্ট দেখান
        context = {
            'cart': None,
            'cart_items': [],
            'items_count': 0,
            'cart_total': 0,
            'CURRENCY_SYMBOL': 'KD',
        }
        return render(request, 'orders/cart_sidebar.html', context)

# ============ ORDER VIEWS ============

@login_required
def order_list(request):
    """List user orders"""
    try:
        orders = Order.objects.filter(user=request.user).order_by('-created_at')
        
        # Order statistics
        total_orders = orders.count()
        pending_orders = orders.filter(status='PENDING').count()
        delivered_orders = orders.filter(status='DELIVERED').count()
        cancelled_orders = orders.filter(status='CANCELLED').count()
        
        context = {
            'orders': orders,
            'total_orders': total_orders,
            'pending_orders': pending_orders,
            'delivered_orders': delivered_orders,
            'cancelled_orders': cancelled_orders,
            'CURRENCY_SYMBOL': 'KD',
        }
        return render(request, 'orders/order_list.html', context)
        
    except Exception as e:
        print(f"Order list error: {e}")
        messages.error(request, _('Error loading orders.'))
        return redirect('home')


@login_required
def order_detail(request, order_id):
    """View order details"""
    try:
        order = get_object_or_404(Order, id=order_id, user=request.user)
        
        # Get order items
        order_items = order.items.all()
        
        # Calculate totals
        subtotal = sum(item.total_price for item in order_items)
        
        context = {
            'order': order,
            'order_items': order_items,
            'subtotal': subtotal,
            'CURRENCY_SYMBOL': 'KD',
        }
        return render(request, 'orders/order_detail.html', context)
        
    except Exception as e:
        print(f"Order detail error: {e}")
        messages.error(request, _('Error loading order details.'))
        return redirect('orders:order_list')

@login_required
def checkout(request):
    """Checkout page"""
    try:
        # get_or_create_cart ফাংশন একটি টাপল রিটার্ন করে (cart, created)
        result = get_or_create_cart(request)
        
        # চেক করুন result টাপল কিনা
        if isinstance(result, tuple):
            cart = result[0]  # প্রথম এলিমেন্ট হল cart
        else:
            cart = result  # যদি অবজেক্ট হয়
        
        # Check if cart has items
        if not cart or not cart.items.exists():
            messages.warning(request, _('Your cart is empty. Please add some products before checkout.'))
            return redirect('products:product_list')
        
        # Calculate totals
        subtotal = cart.get_total()
        shipping_cost = Decimal('2.500')  # Fixed shipping cost in KD
        tax_rate = Decimal('0.05')  # 5% tax
        tax_amount = subtotal * tax_rate
        total = subtotal + shipping_cost + tax_amount
        
        # Get user's default address
        default_address = request.user.addresses.filter(is_default=True).first()
        addresses = request.user.addresses.all()
        
        context = {
            'cart': cart,
            'cart_items': cart.items.all(),
            'subtotal': subtotal,
            'shipping_cost': shipping_cost,
            'tax_amount': tax_amount,
            'total': total,
            'default_address': default_address,
            'addresses': addresses,
            'CURRENCY_SYMBOL': 'KD',
        }
        
        return render(request, 'orders/checkout.html', context)
        
    except Exception as e:
        print(f"Checkout error: {e}")
        import traceback
        traceback.print_exc()
        messages.error(request, _('An error occurred. Please try again.'))
        return redirect('orders:view_cart')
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
    """Cancel an order (if pending)"""
    if request.method == 'POST':
        try:
            order = get_object_or_404(Order, id=order_id, user=request.user)
            
            if order.status != 'PENDING':
                return JsonResponse({
                    'success': False,
                    'message': _('Only pending orders can be cancelled.')
                })
            
            order.status = 'CANCELLED'
            order.save()
            
            # Restore stock (if needed)
            for item in order.items.all():
                if item.product:
                    item.product.stock += item.quantity
                    item.product.save()
            
            return JsonResponse({
                'success': True,
                'message': _('Order cancelled successfully.')
            })
            
        except Order.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': _('Order not found.')
            })
        except Exception as e:
            print(f"Cancel order error: {e}")
            return JsonResponse({
                'success': False,
                'message': _('Error cancelling order.')
            })
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

# ============ ORDER HISTORY ============

@login_required
def order_history(request):
    """View user's order history"""
    try:
        orders = Order.objects.filter(user=request.user).order_by('-created_at')
        
        # Order statistics
        total_orders = orders.count()
        total_spent = orders.aggregate(Sum('total'))['total__sum'] or 0
        pending_orders = orders.filter(status='PENDING').count()
        delivered_orders = orders.filter(status='DELIVERED').count()
        cancelled_orders = orders.filter(status='CANCELLED').count()
        
        # Recent orders (last 30 days)
        thirty_days_ago = timezone.now() - timedelta(days=30)
        recent_orders = orders.filter(created_at__gte=thirty_days_ago).count()
        
        # Pagination
        from django.core.paginator import Paginator
        paginator = Paginator(orders, 10)  # Show 10 orders per page
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        # Get order items count for each order
        for order in page_obj:
            order.items_count = order.items.count()
        
        context = {
            'orders': page_obj,
            'total_orders': total_orders,
            'total_spent': total_spent,
            'pending_orders': pending_orders,
            'delivered_orders': delivered_orders,
            'cancelled_orders': cancelled_orders,
            'recent_orders': recent_orders,
            'CURRENCY_SYMBOL': 'KD',
            'business_id': 'HKO-001',
        }
        
        return render(request, 'orders/order_history.html', context)
        
    except Exception as e:
        print(f"Order history error: {e}")
        import traceback
        traceback.print_exc()
        messages.error(request, _('Error loading order history.'))
        
        context = {
            'orders': [],
            'total_orders': 0,
            'total_spent': 0,
            'pending_orders': 0,
            'delivered_orders': 0,
            'cancelled_orders': 0,
            'recent_orders': 0,
            'CURRENCY_SYMBOL': 'KD',
            'business_id': 'HKO-001',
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
    """Update order status and create wallet transactions for vendors"""
    if request.method == 'POST':
        order = get_object_or_404(Order, id=order_id)
        new_status = request.POST.get('status')
        
        old_status = order.status
        order.status = new_status
        
        # If order is delivered, create transactions for vendors
        if new_status == 'DELIVERED' and old_status != 'DELIVERED':
            order_items = OrderItem.objects.filter(order=order)
            
            for item in order_items:
                if item.vendor:
                    # Get or create vendor's wallet
                    wallet, created = Wallet.objects.get_or_create(
                        user=item.vendor,
                        defaults={'balance': 0}
                    )
                    
                    # Create transaction
                    Transaction.objects.create(
                        wallet=wallet,
                        transaction_type='CREDIT',
                        amount=item.total_price,
                        description=f"Payment for Order #{order.order_number} - {item.product_name}",
                        status='COMPLETED',
                        reference_id=str(order.id)
                    )
                    
                    # Update wallet balance
                    wallet.balance += item.total_price
                    wallet.save()
        
        order.save()
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False}, status=400)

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
