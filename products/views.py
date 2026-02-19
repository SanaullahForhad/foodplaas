from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.contrib import messages
from django.db.models import Q, Count, F, Avg
from django.db import models
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse
from django.contrib.auth.decorators import user_passes_test
from django.utils.text import slugify
from django.contrib.auth import get_user_model
import uuid
import json

from .models import Product, Category, ProductReview

User = get_user_model()


# ==================== PUBLIC VIEWS ====================

def home_page(request):
    """Home page view with dynamic data"""
    # ক্যাটাগরি গুলো নিন
    categories = Category.objects.filter(is_active=True)[:8]

    # নতুন প্রোডাক্ট
    new_products = Product.objects.filter(
        is_active=True,
        status='APPROVED'
    ).order_by('-created_at')[:8]

    # ফিচার্ড প্রোডাক্ট
    featured_products = Product.objects.filter(
        is_active=True,
        is_featured=True,
        status='APPROVED'
    ).order_by('-created_at')[:8]

    # ডিসকাউন্টেড প্রোডাক্ট (ডিলস)
    deals = Product.objects.filter(
        is_active=True,
        status='APPROVED',
        compare_at_price__isnull=False,
        compare_at_price__gt=F('price')
    ).order_by('-created_at')[:4]

    # ভেন্ডর সংখ্যা
    vendor_count = User.objects.filter(role='VENDOR', is_active=True).count()

    # প্রোডাক্ট সংখ্যা
    product_count = Product.objects.filter(is_active=True, status='APPROVED').count()

    # ক্লায়েন্ট সংখ্যা
    client_count = User.objects.filter(role='CUSTOMER', is_active=True).count()

    context = {
        'categories': categories,
        'new_products': new_products,
        'featured_products': featured_products,
        'deals': deals,
        'vendor_count': vendor_count,
        'product_count': product_count,
        'client_count': client_count,
    }

    return render(request, 'base/home.html', context)


def product_list(request):
    """Display all products with filtering and sorting"""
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
        products = products.order_by('-view_count')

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
    """Display products for a specific category (by slug string)"""
    # ক্যাটাগরি স্লাগ থেকে ক্যাটাগরি খুঁজুন
    category = get_object_or_404(Category, slug=category_slug, is_active=True)

    # এই ক্যাটাগরি এবং এর সাবক্যাটেগরির সব প্রোডাক্ট
    categories = Category.objects.filter(
        Q(slug=category_slug) | Q(parent__slug=category_slug)
    )
    products = Product.objects.filter(
        category__in=categories,
        is_active=True,
        status='APPROVED'
    ).select_related('category', 'vendor')

    # ফিল্টারিং অপশন
    sort_by = request.GET.get('sort', 'newest')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')

    # সর্টিং
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'popular':
        products = products.annotate(order_count=Count('orderitem')).order_by('-order_count')
    else:  # newest
        products = products.order_by('-created_at')

    # প্রাইস ফিল্টার
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)

    context = {
        'category': category,
        'products': products,
        'product_count': products.count(),
        'sort_by': sort_by,
        'min_price': min_price,
        'max_price': max_price,
    }

    return render(request, 'products/category_products.html', context)


def category_list(request):
    """Display all categories with product counts"""
    from django.db.models import Count, Q
    
    # সব ক্যাটাগরি নিন (এনোটেশন ছাড়া)
    categories = Category.objects.filter(is_active=True).order_by('name')
    
    # প্রতিটি ক্যাটাগরির জন্য প্রোডাক্ট কাউন্ট ম্যানুয়ালি ক্যালকুলেট করুন
    category_list = []
    for category in categories:
        # ডাইনামিক অ্যাট্রিবিউট যোগ করুন
        category.product_count_display = category.products.filter(
            is_active=True,
            status='APPROVED'
        ).count()
        category_list.append(category)
    
    context = {
        'categories': category_list,  # পরিবর্তিত লিস্ট ব্যবহার করুন
        'total_categories': len(category_list),
    }
    return render(request, 'products/category_list.html', context)

def category_detail(request, slug):
    """Display products in a category"""
    category = get_object_or_404(Category, slug=slug, is_active=True)
    products = Product.objects.filter(category=category, is_active=True, status='APPROVED')

    # Get subcategories
    subcategories = Category.objects.filter(parent=category, is_active=True)

    context = {
        'category': category,
        'products': products,
        'subcategories': subcategories,
        'product_count': products.count(),
    }
    return render(request, 'products/category_detail.html', context)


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
    product = get_object_or_404(Product, slug=slug, is_active=True, status='APPROVED')

    # প্রোডাক্টের প্রাইস চেক করুন
    if not product.price or product.price <= 0:
        messages.warning(request, _('This product has no price set. Please contact vendor.'))

    # Get related products
    related_products = Product.objects.filter(
        category=product.category,
        is_active=True,
        status='APPROVED'
    ).exclude(id=product.id)[:4]

    # Get product reviews
    reviews = product.reviews.all()

    # Calculate average rating
    avg_rating = 0
    if reviews.exists():
        avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0

    context = {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1),
        'review_count': reviews.count(),
    }

    return render(request, 'products/product_detail.html', context)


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


def get_product_stats(request, product_id):
    """Get product statistics for AJAX"""
    try:
        product = Product.objects.get(id=product_id, is_active=True, status='APPROVED')
        return JsonResponse({
            'average_rating': product.reviews.aggregate(Avg('rating'))['rating__avg'] or 0,
            'review_count': product.reviews.count(),
            'stock': product.stock,
            'is_active': product.is_active,
            'is_featured': product.is_featured,
        })
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)


# ==================== REVIEW VIEWS ====================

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
                id=uuid.uuid4(),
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
def add_review(request, product_id):
    """Add a review for a product (UUID version)"""
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)

        # Check if user already reviewed this product
        existing_review = ProductReview.objects.filter(
            product=product,
            user=request.user
        ).first()

        if existing_review:
            messages.error(request, _('You have already reviewed this product.'))
            return redirect('products:product_detail', slug=product.slug)

        # Get form data
        rating = request.POST.get('rating')
        title = request.POST.get('title', '')
        comment = request.POST.get('comment', '')

        # Validate
        if not rating or not comment:
            messages.error(request, _('Please provide both rating and comment.'))
            return redirect('products:product_detail', slug=product.slug)

        try:
            # Create review
            review = ProductReview.objects.create(
                id=uuid.uuid4(),
                product=product,
                user=request.user,
                rating=int(rating),
                title=title,
                comment=comment,
                is_approved=False
            )

            messages.success(request, _('Thank you for your review!'))

        except Exception as e:
            messages.error(request, _('Error submitting review. Please try again.'))

        return redirect('products:product_detail', slug=product.slug)


@login_required
def my_reviews(request):
    """Show user's reviews"""
    reviews = ProductReview.objects.filter(user=request.user).select_related('product').order_by('-created_at')

    context = {
        'reviews': reviews,
        'total_reviews': reviews.count()
    }
    return render(request, 'products/my_reviews.html', context)


@login_required
def edit_review(request, review_id):
    """Edit user's review"""
    review = get_object_or_404(ProductReview, id=review_id, user=request.user)

    if request.method == 'POST':
        rating = request.POST.get('rating')
        title = request.POST.get('title', '')
        comment = request.POST.get('comment', '')

        if rating and comment:
            review.rating = int(rating)
            review.title = title
            review.comment = comment
            review.is_approved = False  # Need re-approval
            review.save()

            messages.success(request, _('Review updated successfully.'))
            return redirect('products:product_detail', slug=review.product.slug)

    context = {
        'review': review,
    }
    return render(request, 'products/edit_review.html', context)


@login_required
def delete_review(request, review_id):
    """Delete user's review"""
    review = get_object_or_404(ProductReview, id=review_id, user=request.user)

    if request.method == 'POST':
        product_slug = review.product.slug
        review.delete()
        messages.success(request, _('Review deleted successfully.'))
        return redirect('products:product_detail', slug=product_slug)

    return redirect('products:my_reviews')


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
    
    return JsonResponse({'has_reviewed': False})


# ==================== VENDOR VIEWS ====================

@login_required
@user_passes_test(lambda u: u.is_vendor)
def vendor_products(request):
    """Show vendor's products"""
    products = Product.objects.filter(vendor=request.user)

    # Filter by status
    status = request.GET.get('status', 'all')
    if status != 'all':
        products = products.filter(status=status.upper())

    # Filter by stock
    stock = request.GET.get('stock', 'all')
    if stock == 'low':
        products = products.filter(stock__lte=models.F('low_stock_threshold'))
    elif stock == 'out':
        products = products.filter(stock=0)

    context = {
        'products': products,
        'status': status,
        'stock': stock,
    }
    return render(request, 'products/vendor_products.html', context)


@login_required
@user_passes_test(lambda u: u.is_vendor)
def add_product(request):
    """Add new product"""
    from .models import Category

    if request.method == 'POST':
        try:
            # ফর্ম ডাটা সংগ্রহ করুন
            name = request.POST.get('name')
            name_ar = request.POST.get('name_ar', '')
            category_id = request.POST.get('category')
            price = request.POST.get('price')
            unit_type = request.POST.get('unit_type', 'KG')
            unit_value = request.POST.get('unit_value', 1)
            stock = request.POST.get('stock', 0)
            minimum_order = request.POST.get('minimum_order', 1)
            description = request.POST.get('description', '')
            description_ar = request.POST.get('description_ar', '')
            sku = request.POST.get('sku', '')
            origin = request.POST.get('origin', '')
            origin_ar = request.POST.get('origin_ar', '')
            low_stock_threshold = request.POST.get('low_stock_threshold', 5)
            status = request.POST.get('status', 'DRAFT')

            # ভ্যালিডেশন
            if not all([name, category_id, price]):
                messages.error(request, _('Please fill in all required fields'))
                return redirect('products:add_product')

            # ক্যাটাগরি পান
            try:
                category = Category.objects.get(id=category_id)
            except Category.DoesNotExist:
                messages.error(request, _('Invalid category selected'))
                return redirect('products:add_product')

            # ইউনিক SKU জেনারেট করুন যদি না থাকে
            if not sku:
                import random
                import string
                sku = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

            # প্রোডাক্ট তৈরি করুন
            product = Product(
                id=uuid.uuid4(),
                vendor=request.user,
                category=category,
                name=name,
                name_ar=name_ar,
                slug=slugify(name),
                price=price,
                unit_type=unit_type,
                unit_value=unit_value,
                stock=stock,
                minimum_order=minimum_order,
                description=description,
                description_ar=description_ar,
                sku=sku,
                origin=origin,
                origin_ar=origin_ar,
                low_stock_threshold=low_stock_threshold,
                status=status
            )

            # ইমেজ আপলোড থাকলে সেট করুন
            if 'image' in request.FILES:
                product.image = request.FILES['image']

            # সেভ করুন
            product.save()

            # সাকসেস মেসেজ
            if status == 'PENDING':
                messages.success(request, _('Product submitted for approval successfully!'))
            else:
                messages.success(request, _('Product saved as draft successfully!'))

            return redirect('products:vendor_products')

        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            return redirect('products:add_product')

    # GET রিকোয়েস্ট - ফর্ম দেখান
    categories = Category.objects.filter(is_active=True)
    context = {
        'categories': categories,
        'unit_choices': Product.UNIT_CHOICES,
    }
    return render(request, 'products/product_form.html', context)


@login_required
@user_passes_test(lambda u: u.is_vendor)
def edit_product(request, product_id):
    """Edit existing product"""
    product = get_object_or_404(Product, id=product_id, vendor=request.user)

    from .models import Category

    if request.method == 'POST':
        try:
            product.name = request.POST.get('name', product.name)
            product.name_ar = request.POST.get('name_ar', product.name_ar)
            product.description = request.POST.get('description', product.description)
            product.description_ar = request.POST.get('description_ar', product.description_ar)
            product.price = float(request.POST.get('price', product.price))
            product.unit_type = request.POST.get('unit_type', product.unit_type)
            product.unit_value = float(request.POST.get('unit_value', product.unit_value))
            product.minimum_order = int(request.POST.get('minimum_order', product.minimum_order))
            product.stock = int(request.POST.get('stock', product.stock))
            product.low_stock_threshold = int(request.POST.get('low_stock_threshold', product.low_stock_threshold))
            product.category_id = request.POST.get('category', product.category_id)
            product.origin = request.POST.get('origin', product.origin)
            product.origin_ar = request.POST.get('origin_ar', product.origin_ar)
            product.sku = request.POST.get('sku', product.sku)

            # Handle image
            if 'image' in request.FILES:
                product.image = request.FILES['image']

            # If editing, reset status to pending for admin approval
            if 'status' in request.POST and request.POST['status'] == 'PENDING':
                product.status = 'PENDING'

            product.save()

            messages.success(request, _('Product updated successfully!'))

        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('products:vendor_products')

    categories = Category.objects.filter(is_active=True)

    context = {
        'product': product,
        'categories': categories,
        'unit_choices': Product.UNIT_CHOICES,
    }
    return render(request, 'products/product_form.html', context)


@login_required
@user_passes_test(lambda u: u.is_vendor)
def delete_product(request, product_id):
    """Delete product"""
    product = get_object_or_404(Product, id=product_id, vendor=request.user)

    if request.method == 'POST':
        product.delete()
        messages.success(request, _('Product deleted successfully.'))

    return redirect('products:vendor_products')


@login_required
@user_passes_test(lambda u: u.is_vendor)
def duplicate_product(request, product_id):
    """Duplicate existing product"""
    original = get_object_or_404(Product, id=product_id, vendor=request.user)

    try:
        # Create copy
        new_product = Product(
            id=uuid.uuid4(),
            vendor=request.user,
            category=original.category,
            name=f"{original.name} (Copy)",
            name_ar=original.name_ar,
            slug=f"{original.slug}-copy",
            description=original.description,
            description_ar=original.description_ar,
            price=original.price,
            unit_type=original.unit_type,
            unit_value=original.unit_value,
            stock=original.stock,
            minimum_order=original.minimum_order,
            low_stock_threshold=original.low_stock_threshold,
            sku=f"{original.sku}-COPY",
            origin=original.origin,
            origin_ar=original.origin_ar,
            image=original.image,
            status='DRAFT'
        )

        new_product.save()

        messages.success(request, _('Product duplicated successfully!'))

    except Exception as e:
        messages.error(request, f'Error duplicating product: {str(e)}')

    return redirect('products:vendor_products')


# ==================== WISHLIST VIEWS ====================

@login_required
def wishlist(request):
    """View user's wishlist"""
    # Placeholder - Wishlist model তৈরি করতে হবে
    context = {
        'wishlist_items': [],
        'title': 'My Wishlist'
    }
    return render(request, 'products/wishlist.html', context)


@login_required
def toggle_wishlist(request, product_id):
    """Toggle product in wishlist"""
    if request.method == 'POST':
        # Placeholder - Wishlist model তৈরি করতে হবে
        return JsonResponse({
            'success': True,
            'in_wishlist': False,
            'message': 'Wishlist feature coming soon!'
        })

    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def check_wishlist(request, product_id):
    """Check if product is in wishlist"""
    # Placeholder - Wishlist model তৈরি করতে হবে
    return JsonResponse({'in_wishlist': False})


def wishlist_count(request):
    """Get wishlist count for AJAX"""
    if request.user.is_authenticated:
        # Placeholder - Wishlist model তৈরি করতে হবে
        count = 0
    else:
        count = 0

    return JsonResponse({'count': count})


# ==================== ADMIN CATEGORY VIEWS ====================

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from orders.models import Order
from users.models import User

# এই ফাংশনটি অ্যাড করুন
@staff_member_required
def admin_dashboard(request):
    """Admin dashboard with counts"""
    context = {
        'category_count': Category.objects.count(),
        'product_count': Product.objects.count(),
        'user_count': User.objects.count(),
        'order_count': Order.objects.count(),
    }
    return render(request, 'admin/index.html', context)
@staff_member_required
def admin_category_list(request):

    from django.db.models import Count, Q

    # QuerySet তৈরি করুন এবং সাথে প্রোডাক্ট সংখ্যা গুনে নিন (একসাথে)
    # এখানে 'products' হলো Category মডেলের related_name (ডিফল্ট products অথবা product_set)
    queryset = Category.objects.annotate(
        total_products=Count('products')
    ).order_by('display_order', 'name')

    # Filter by category type
    category_type = request.GET.get('type')
    if category_type:
        queryset = queryset.filter(category_type=category_type)

    # Filter by status
    status = request.GET.get('status')
    if status == 'active':
        queryset = queryset.filter(is_active=True)
    elif status == 'inactive':
        queryset = queryset.filter(is_active=False)
    elif status == 'featured':
        queryset = queryset.filter(is_featured=True)

    # Search (সরাসরি ডাটাবেস লেভেলে সার্চ হবে যা অনেক ফাস্ট)
    search_query = request.GET.get('q')
    if search_query:
        queryset = queryset.filter(
            Q(name__icontains=search_query) |
            Q(name_ar__icontains=search_query)
        )

    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(queryset, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Stats (বক্স কার্ডের জন্য)
    total_categories = Category.objects.count()
    active_categories = Category.objects.filter(is_active=True).count()
    featured_categories = Category.objects.filter(is_featured=True).count()

    context = {
        'categories': page_obj,
        'category_types': Category.CategoryType.choices,
        'total_categories': total_categories,
        'active_categories': active_categories,
        'featured_categories': featured_categories,
    }
    return render(request, 'admin/products/category_list.html', context)


@staff_member_required
def admin_category_add(request):
    """Admin view to add a new category"""
    if request.method == 'POST':
        try:
            # Get form data
            name = request.POST.get('name')
            name_ar = request.POST.get('name_ar', '')
            category_type = request.POST.get('category_type')
            parent_id = request.POST.get('parent')
            description = request.POST.get('description', '')
            description_ar = request.POST.get('description_ar', '')
            icon = request.POST.get('icon', '')
            display_order = request.POST.get('display_order', 0)
            is_active = request.POST.get('is_active') == 'on'
            is_featured = request.POST.get('is_featured') == 'on'

            # Handle image upload
            image = request.FILES.get('image')
            icon_upload = request.FILES.get('icon_upload')

            # Get parent category if selected
            parent = None
            if parent_id:
                parent = Category.objects.get(id=parent_id)

            # Create slug from name
            slug = slugify(name)

            # Check if slug exists
            if Category.objects.filter(slug=slug).exists():
                slug = f"{slug}-{Category.objects.filter(slug__startswith=slug).count()}"

            # Create category
            category = Category.objects.create(
                name=name,
                name_ar=name_ar,
                slug=slug,
                category_type=category_type,
                parent=parent,
                description=description,
                description_ar=description_ar,
                icon=icon,
                image=image,
                icon_upload=icon_upload,
                display_order=display_order,
                is_active=is_active,
                is_featured=is_featured
            )

            messages.success(request, _('Category "{}" created successfully!').format(name))
            return redirect('products:admin_category_list')

        except Exception as e:
            messages.error(request, _('Error creating category: {}').format(str(e)))

    # GET request - show form
    categories = Category.objects.filter(is_active=True).order_by('name')
    context = {
        'categories': categories,
        'category_types': Category.CategoryType.choices,
        'font_awesome_icons': [
            'fa-apple', 'fa-carrot', 'fa-fish', 'fa-bread-slice', 'fa-egg',
            'fa-cheese', 'fa-wine-bottle', 'fa-cow', 'fa-drumstick-bite',
            'fa-seedling', 'fa-pepper-hot', 'fa-lemon', 'fa-candy-cane',
            'fa-cookie', 'fa-bowl-food', 'fa-burger', 'fa-pizza-slice'
        ]
    }
    return render(request, 'admin/products/category_form.html', context)


@staff_member_required
def admin_category_edit(request, category_id):
    """Admin view to edit a category"""
    category = get_object_or_404(Category, id=category_id)

    if request.method == 'POST':
        try:
            # Update fields
            category.name = request.POST.get('name', category.name)
            category.name_ar = request.POST.get('name_ar', category.name_ar)
            category.category_type = request.POST.get('category_type', category.category_type)

            parent_id = request.POST.get('parent')
            if parent_id:
                category.parent = Category.objects.get(id=parent_id)
            else:
                category.parent = None

            category.description = request.POST.get('description', category.description)
            category.description_ar = request.POST.get('description_ar', category.description_ar)
            category.icon = request.POST.get('icon', category.icon)
            category.display_order = request.POST.get('display_order', category.display_order)
            category.is_active = request.POST.get('is_active') == 'on'
            category.is_featured = request.POST.get('is_featured') == 'on'

            # Handle image updates
            if 'image' in request.FILES:
                category.image = request.FILES['image']
            if 'icon_upload' in request.FILES:
                category.icon_upload = request.FILES['icon_upload']

            # Handle image removal
            if request.POST.get('remove_image') == 'true':
                category.image.delete()
                category.image = None
            if request.POST.get('remove_icon_upload') == 'true':
                category.icon_upload.delete()
                category.icon_upload = None

            category.save()

            messages.success(request, _('Category "{}" updated successfully!').format(category.name))
            return redirect('products:admin_category_list')

        except Exception as e:
            messages.error(request, _('Error updating category: {}').format(str(e)))

    # GET request - show form with existing data
    categories = Category.objects.filter(is_active=True).exclude(id=category.id).order_by('name')
    context = {
        'category': category,
        'categories': categories,
        'category_types': Category.CategoryType.choices,
        'font_awesome_icons': [
            'fa-apple', 'fa-carrot', 'fa-fish', 'fa-bread-slice', 'fa-egg',
            'fa-cheese', 'fa-wine-bottle', 'fa-cow', 'fa-drumstick-bite',
            'fa-seedling', 'fa-pepper-hot', 'fa-lemon', 'fa-candy-cane',
            'fa-cookie', 'fa-bowl-food', 'fa-burger', 'fa-pizza-slice'
        ]
    }
    return render(request, 'admin/products/category_form.html', context)

@staff_member_required
def admin_category_delete(request, category_id):
    """Admin view to delete a category"""
    # Make sure category_id is treated as UUID
    try:
        category = get_object_or_404(Category, id=category_id)
    except (ValueError, TypeError):
        messages.error(request, _('Invalid category ID format.'))
        return redirect('products:admin_category_list')
    
    if request.method == 'POST':
        # Check if category has products
        product_count = category.product_set.count()
        if product_count > 0 and not request.POST.get('force_delete'):
            messages.warning(
                request,
                _('Cannot delete category "{}" because it has {} products. Move products first or check "Force Delete".').format(
                    category.name, product_count
                )
            )
            return redirect('products:admin_category_list')
        
        category_name = category.name
        category.delete()
        messages.success(request, _('Category "{}" deleted successfully!').format(category_name))
    
    return redirect('products:admin_category_list')

@staff_member_required
def admin_category_bulk_action(request):
    """Handle bulk actions on categories"""
    if request.method == 'POST':
        action = request.POST.get('action')
        category_ids = request.POST.getlist('category_ids')

        if not category_ids:
            messages.warning(request, _('No categories selected.'))
            return redirect('products:admin_category_list')

        categories = Category.objects.filter(id__in=category_ids)

        if action == 'activate':
            count = categories.update(is_active=True)
            messages.success(request, _('{} categories activated.').format(count))

        elif action == 'deactivate':
            count = categories.update(is_active=False)
            messages.success(request, _('{} categories deactivated.').format(count))

        elif action == 'feature':
            count = categories.update(is_featured=True)
            messages.success(request, _('{} categories marked as featured.').format(count))

        elif action == 'unfeature':
            count = categories.update(is_featured=False)
            messages.success(request, _('{} categories unmarked as featured.').format(count))

        elif action == 'delete':
            # Check if any have products
            categories_with_products = categories.annotate(
                product_count=Count('product')
            ).filter(product_count__gt=0)

            if categories_with_products.exists() and not request.POST.get('force_delete'):
                for cat in categories_with_products:
                    messages.warning(
                        request,
                        _('Category "{}" has {} products. Cannot delete.').format(cat.name, cat.product_count)
                    )
                return redirect('products:admin_category_list')

            count = categories.count()
            categories.delete()
            messages.success(request, _('{} categories deleted.').format(count))

        elif action == 'reorder':
            # Handle reordering
            order_data = request.POST.get('order_data')
            if order_data:
                try:
                    order_list = json.loads(order_data)
                    for index, cat_id in enumerate(order_list):
                        Category.objects.filter(id=cat_id).update(display_order=index)
                    messages.success(request, _('Categories reordered successfully.'))
                except:
                    messages.error(request, _('Error reordering categories.'))

    return redirect('products:admin_category_list')


# ==================== HELPER FUNCTIONS ====================

def check_verified_purchase(user, product):
    """Check if user has purchased this product"""
    try:
        from orders.models import OrderItem
        return OrderItem.objects.filter(
            order__user=user,
            order__status='DELIVERED',
            product=product
        ).exists()
    except ImportError:
        return False
