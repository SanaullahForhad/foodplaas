from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.core.paginator import Paginator
from django.contrib import messages
from django.db.models import Q
from django.db import models
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse
from .models import Product, Category, ProductReview


def home_page(request):
    """Home page view"""
    # Get featured products
    featured_products = Product.objects.filter(
        is_featured=True,
        is_active=True,
        status='APPROVED'
    )[:8]

    # Get categories with product count
    categories = Category.objects.filter(is_active=True)
    for category in categories:
        category.product_count = Product.objects.filter(
            category=category,
            is_active=True,
            status='APPROVED'
        ).count()

    # Get new arrivals (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    new_arrivals = Product.objects.filter(
        created_at__gte=thirty_days_ago,
        is_active=True,
        status='APPROVED'
    ).order_by('-created_at')[:8]

    context = {
        'featured_products': featured_products,
        'categories': categories,
        'new_arrivals': new_arrivals,
    }

    return render(request, 'home.html', context)


def product_list(request):
    products = Product.objects.filter(status='APPROVED', is_active=True)

    # Filter by category
    category_slug = request.GET.get('category')
    if category_slug:
        try:
            category = Category.objects.get(slug=category_slug)
            products = products.filter(category=category)
        except Category.DoesNotExist:
            pass

    # Filter by price range
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except ValueError:
            pass

    # Sort products
    sort_by = request.GET.get('sort', '')
    if sort_by == 'price_asc':
        products = products.order_by('price')
    elif sort_by == 'price_desc':
        products = products.order_by('-price')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')
    elif sort_by == 'popular':
        products = products.order_by('-stock_quantity')  # Placeholder for popularity

    # Search
    search_query = request.GET.get('q')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(sku__icontains=search_query) |
            Q(vendor__company_name__icontains=search_query)
        )

    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'products': page_obj,
        'categories': Category.objects.filter(is_active=True),
        'total_products': products.count(),
    }
    return render(request, 'products/product_list.html', context)


def category_products(request, category_slug):
    """View products by category"""
    category = get_object_or_404(Category, slug=category_slug, is_active=True)
    products = Product.objects.filter(
        category=category,
        status='APPROVED',
        is_active=True
    )

    # Filter by price range
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except ValueError:
            pass

    # Sort products
    sort_by = request.GET.get('sort', '')
    if sort_by == 'price_asc':
        products = products.order_by('price')
    elif sort_by == 'price_desc':
        products = products.order_by('-price')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')

    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'category': category,
        'products': page_obj,
        'categories': Category.objects.filter(is_active=True).exclude(id=category.id),
    }
    return render(request, 'products/category_products.html', context)


def product_search(request):
    """Search products"""
    query = request.GET.get('q', '')
    category_slug = request.GET.get('category')

    if query:
        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(sku__icontains=query) |
            Q(vendor__company_name__icontains=query),
            status='APPROVED',
            is_active=True
        )

        if category_slug:
            try:
                category = Category.objects.get(slug=category_slug)
                products = products.filter(category=category)
            except Category.DoesNotExist:
                pass
    else:
        products = Product.objects.none()

    context = {
        'products': products[:20],  # Limit to 20 results
        'query': query,
        'category_slug': category_slug,
    }
    return render(request, 'products/search_results.html', context)


def product_detail(request, slug):
    """Product detail view"""
    product = get_object_or_404(Product, slug=slug)

    # Only show approved and active products to non-staff users
    if not request.user.is_staff and (product.status != 'APPROVED' or not product.is_active):
        return render(request, 'products/product_not_available.html')

    related_products = Product.objects.filter(
        category=product.category,
        status='APPROVED',
        is_active=True
    ).exclude(id=product.id)[:4]

    reviews = product.reviews.filter(is_approved=True)

    context = {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
    }
    return render(request, 'products/product_detail.html', context)


@login_required
def product_review(request, slug):
    """Add or update product review"""
    product = get_object_or_404(Product, slug=slug)

    # Check if product is approved and active
    if not product.is_active or product.status != 'APPROVED':
        messages.error(request, _('This product is not available for review.'))
        return redirect('products:product_detail', slug=slug)

    if request.method == 'POST':
        rating = request.POST.get('rating')
        title = request.POST.get('title')
        comment = request.POST.get('comment')

        # Validation
        if not rating or not title or not comment:
            messages.error(request, _('All fields are required.'))
            return redirect('products:product_detail', slug=slug)

        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                messages.error(request, _('Rating must be between 1 and 5.'))
                return redirect('products:product_detail', slug=slug)
        except ValueError:
            messages.error(request, _('Invalid rating value.'))
            return redirect('products:product_detail', slug=slug)

        # Check if user already reviewed this product
        existing_review = ProductReview.objects.filter(product=product, user=request.user).first()

        if existing_review:
            # Update existing review
            existing_review.rating = rating
            existing_review.title = title
            existing_review.comment = comment
            existing_review.is_approved = False  # Need re-approval for updates
            existing_review.save()
            messages.success(request, _('Review updated successfully! It will be visible after admin approval.'))
        else:
            # Create new review
            ProductReview.objects.create(
                product=product,
                user=request.user,
                rating=rating,
                title=title,
                comment=comment,
                is_approved=False  # Admin needs to approve
            )
            messages.success(request, _('Review submitted successfully! It will be visible after admin approval.'))

        return redirect('products:product_detail', slug=slug)

    # If GET request, redirect to product detail page
    return redirect('products:product_detail', slug=slug)


@login_required
def my_reviews(request):
    """View user's reviews"""
    reviews = ProductReview.objects.filter(user=request.user).order_by('-created_at')

    return render(request, 'products/my_reviews.html', {
        'reviews': reviews,
        'total_reviews': reviews.count()
    })


def quick_view(request, slug):
    """Quick view for product modal"""
    product = get_object_or_404(Product, slug=slug)

    # Only show approved and active products
    if not request.user.is_staff and (product.status != 'APPROVED' or not product.is_active):
        return JsonResponse({'error': 'Product not available'}, status=404)

    context = {
        'product': product,
    }
    return render(request, 'products/quick_view.html', context)


@login_required
def wishlist(request):
    """View user's wishlist"""
    # Placeholder implementation
    # You'll need to create a Wishlist model first
    context = {
        'wishlist_items': [],
        'title': 'My Wishlist'
    }
    return render(request, 'products/wishlist.html', context)


@login_required
def toggle_wishlist(request, product_id):
    """Toggle product in wishlist"""
    if request.method == 'POST':
        # Placeholder implementation
        # You'll need to create a Wishlist model first
        return JsonResponse({
            'success': True,
            'in_wishlist': False,
            'message': 'Wishlist feature coming soon!'
        })

    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def check_wishlist(request, product_id):
    """Check if product is in wishlist"""
    # Placeholder implementation
    return JsonResponse({'in_wishlist': False})


def wishlist_count(request):
    """Get wishlist count for AJAX"""
    if request.user.is_authenticated:
        # Placeholder - implement with Wishlist model
        count = 0
    else:
        count = 0

    return JsonResponse({'count': count})


# Additional helper views

def featured_products(request):
    """Featured products page"""
    products = Product.objects.filter(
        is_featured=True,
        is_active=True,
        status='APPROVED'
    ).order_by('-created_at')

    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'products': page_obj,
        'title': 'Featured Products',
        'is_featured_page': True,
    }
    return render(request, 'products/product_list.html', context)


def new_arrivals(request):
    """New arrivals page"""
    thirty_days_ago = timezone.now() - timedelta(days=30)
    products = Product.objects.filter(
        created_at__gte=thirty_days_ago,
        is_active=True,
        status='APPROVED'
    ).order_by('-created_at')

    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'products': page_obj,
        'title': 'New Arrivals',
        'is_new_page': True,
    }
    return render(request, 'products/product_list.html', context)


def check_review(request, product_id):
    """Check if user has reviewed a product"""
    if request.user.is_authenticated:
        has_reviewed = ProductReview.objects.filter(
            product_id=product_id,
            user=request.user
        ).exists()
        
        if has_reviewed:
            review = ProductReview.objects.get(product_id=product_id, user=request.user)
            return JsonResponse({
                'has_reviewed': True,
                'review': {
                    'rating': review.rating,
                    'title': review.title,
                    'comment': review.comment,
                }
            })
    
    return JsonResponse({'has_reviewed': False})


def get_product_stats(request, product_id):
    """Get product statistics for AJAX"""
    try:
        product = Product.objects.get(id=product_id)
        return JsonResponse({
            'average_rating': product.get_average_rating(),
            'review_count': product.reviews.filter(is_approved=True).count(),
            'stock_quantity': product.stock_quantity,
            'is_active': product.is_active,
            'is_featured': product.is_featured,
        })
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)
