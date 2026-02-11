from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib import messages
from django.db import transaction
from decimal import Decimal
from django.http import JsonResponse
from .models import Cart, CartItem, Order, OrderItem
from products.models import Product

@login_required
def view_cart(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    context = {
        'cart': cart,
    }
    return render(request, 'orders/cart.html', context)

def cart_sidebar(request):
    """Quick cart sidebar content"""
    cart = get_cart(request)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        from django.template.loader import render_to_string
        html = render_to_string('orders/cart_sidebar.html', {'cart': cart})
        return JsonResponse({'html': html})
    
    return render(request, 'orders/cart_sidebar.html', {'cart': cart})

def cart_count(request):
    """Get cart count for AJAX"""
    cart = get_cart(request)
    count = cart.items.count() if cart else 0
    return JsonResponse({'count': count})

def get_cart(request):
    """Helper function to get or create cart"""
    from .models import Cart
    
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        # For anonymous users, use session
        cart_id = request.session.get('cart_id')
        if cart_id:
            try:
                cart = Cart.objects.get(id=cart_id)
            except Cart.DoesNotExist:
                cart = None
        else:
            cart = None
    
    return cart

@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart, created = Cart.objects.get_or_create(user=request.user)
    
    # Check stock availability
    if product.stock_quantity <= 0:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'Product is out of stock'
            })
        messages.error(request, _('Product is out of stock!'))
        return redirect('products:product_detail', slug=product.slug)
    
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1}
    )
    
    if not created:
        # Check if adding more exceeds stock
        if cart_item.quantity + 1 > product.stock_quantity:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f'Only {product.stock_quantity} items available in stock'
                })
            messages.warning(request, _(f'Only {product.stock_quantity} items available in stock'))
            return redirect('products:product_detail', slug=product.slug)
        
        cart_item.quantity += 1
        cart_item.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'{product.name} added to cart',
            'count': cart.items.count()
        })
    
    messages.success(request, _(f'{product.name} added to cart!'))
    return redirect('orders:view_cart')

@login_required
def update_cart_item(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    
    if request.method == 'POST':
        try:
            quantity = int(request.POST.get('quantity', 1))
            
            # Check stock availability
            if quantity > cart_item.product.stock_quantity:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': f'Only {cart_item.product.stock_quantity} items available in stock'
                    })
                messages.warning(request, _(f'Only {cart_item.product.stock_quantity} items available in stock'))
                return redirect('orders:view_cart')
            
            if quantity > 0:
                cart_item.quantity = quantity
                cart_item.save()
            else:
                cart_item.delete()
                quantity = 0
            
            # Calculate new total
            new_total = cart_item.get_total() if quantity > 0 else 0
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'quantity': quantity,
                    'item_total': float(new_total),
                    'cart_total': float(cart_item.cart.get_total()),
                    'count': cart_item.cart.items.count()
                })
            
            messages.success(request, _('Cart updated successfully!'))
            
        except ValueError:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Invalid quantity'
                })
            messages.error(request, _('Invalid quantity!'))
    
    return redirect('orders:view_cart')

@login_required
def remove_cart_item(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    
    if request.method == 'POST':
        product_name = cart_item.product.name
        cart_item.delete()
        
        # Get updated cart count
        cart = get_cart(request)
        count = cart.items.count() if cart else 0
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True, 
                'message': f'{product_name} removed from cart',
                'count': count
            })
        
        messages.success(request, _('Item removed from cart!'))
        return redirect('orders:view_cart')
    
    # If not POST, redirect to cart
    return redirect('orders:view_cart')

@login_required
def checkout(request):
    cart = get_object_or_404(Cart, user=request.user)
    if not cart.items.exists():
        messages.warning(request, _('Your cart is empty!'))
        return redirect('product_list')

    context = {
        'cart': cart,
    }
    return render(request, 'orders/checkout.html', context)

@login_required
@transaction.atomic
def place_order(request):
    cart = get_object_or_404(Cart, user=request.user)

    if not cart.items.exists():
        messages.warning(request, _('Your cart is empty!'))
        return redirect('product_list')

    if request.method == 'POST':
        # Get form data
        shipping_name = request.POST.get('shipping_name')
        shipping_address = request.POST.get('shipping_address')
        shipping_city = request.POST.get('shipping_city')
        shipping_phone = request.POST.get('shipping_phone')

        # Create order
        order = Order.objects.create(
            user=request.user,
            email=request.user.email,
            phone=shipping_phone,
            shipping_name=shipping_name,
            shipping_address=shipping_address,
            shipping_city=shipping_city,
            shipping_country='Kuwait',
            # Set billing same as shipping for now
            billing_name=shipping_name,
            billing_address=shipping_address,
            billing_city=shipping_city,
            billing_country='Kuwait',
        )

        # Add order items
        subtotal = Decimal('0')
        for cart_item in cart.items.all():
            if cart_item.product.stock_quantity >= cart_item.quantity:
                total_price = cart_item.product.price * cart_item.quantity

                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    vendor=cart_item.product.vendor,
                    product_name=cart_item.product.name,
                    sku=cart_item.product.sku,
                    unit_price=cart_item.product.price,
                    quantity=cart_item.quantity,
                    total_price=total_price
                )

                # Update product stock
                cart_item.product.stock_quantity -= cart_item.quantity
                cart_item.product.save()

                subtotal += total_price

        # Calculate totals (Kuwaiti Dinar format - 3 decimal places)
        tax_rate = Decimal('0.05')  # 5% VAT for Kuwait
        shipping_cost = Decimal('2.000')  # Fixed shipping cost

        order.subtotal = subtotal.quantize(Decimal('0.001'))
        order.tax_amount = (subtotal * tax_rate).quantize(Decimal('0.001'))
        order.shipping_cost = shipping_cost.quantize(Decimal('0.001'))
        order.total = (order.subtotal + order.tax_amount + order.shipping_cost).quantize(Decimal('0.001'))
        order.save()

        # Clear cart
        cart.items.all().delete()

        messages.success(request, _('Order placed successfully!'))
        return redirect('order_detail', order_id=order.id)

    return redirect('checkout')

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    context = {
        'order': order,
    }
    return render(request, 'orders/order_detail.html', context)

@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    context = {
        'orders': orders,
    }
    return render(request, 'orders/order_list.html', context)

@login_required
def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    if order.status == Order.Status.PENDING:
        order.status = Order.Status.CANCELLED
        order.save()

        # Restore product stock
        for item in order.items.all():
            try:
                product = Product.objects.get(id=item.product.id)
                product.stock_quantity += item.quantity
                product.save()
            except Product.DoesNotExist:
                pass

        messages.success(request, _('Order cancelled successfully.'))

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True})

        return redirect('order_detail', order_id=order.id)

    messages.error(request, _('Order cannot be cancelled at this stage.'))
    return redirect('order_detail', order_id=order.id)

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
