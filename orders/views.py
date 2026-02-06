from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib import messages
from django.db import transaction
from .models import Cart, CartItem, Order, OrderItem
from products.models import Product

@login_required
def view_cart(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    context = {
        'cart': cart,
    }
    return render(request, 'orders/cart.html', context)

@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart, created = Cart.objects.get_or_create(user=request.user)
    
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1}
    )
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    
    messages.success(request, _('Product added to cart!'))
    return redirect('view_cart')

@login_required
def update_cart_item(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        if quantity > 0:
            cart_item.quantity = quantity
            cart_item.save()
        else:
            cart_item.delete()
    
    return redirect('view_cart')

@login_required
def remove_cart_item(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    cart_item.delete()
    messages.success(request, _('Item removed from cart!'))
    return redirect('view_cart')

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
        subtotal = 0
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
        
        # Calculate totals (simplified for now)
        tax_rate = 0.05  # 5% VAT for Kuwait
        order.subtotal = subtotal
        order.tax_amount = subtotal * tax_rate
        order.shipping_cost = 2.000  # Fixed shipping cost for now
        order.total = order.subtotal + order.tax_amount + order.shipping_cost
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
