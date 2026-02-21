# analytics/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib import messages
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import timedelta
import json
from decimal import Decimal


@login_required
def analytics_dashboard(request):
    """Analytics dashboard - Admin only (backward compatibility)"""
    return dashboard(request)


@login_required
def dashboard(request):
    """Analytics dashboard - Admin only"""
    if not request.user.is_staff:
        messages.error(request, _('You are not authorized to access analytics dashboard.'))
        return redirect('home')

    # Get date range (default: last 30 days)
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)

    # Import models here to avoid circular imports
    from users.models import User
    from products.models import Product, Category
    from orders.models import Order, OrderItem
    from affiliates.models import Commission, Referral

    # User statistics
    total_users = User.objects.count()
    new_users = User.objects.filter(date_joined__gte=start_date).count()
    active_users = User.objects.filter(is_active=True).count()

    # User growth data
    user_growth_data = []
    date_labels = []

    current_date = start_date
    while current_date <= end_date:
        next_date = current_date + timedelta(days=1)
        count = User.objects.filter(
            date_joined__gte=current_date,
            date_joined__lt=next_date
        ).count()

        date_labels.append(current_date.strftime('%d/%m'))
        user_growth_data.append(count)
        current_date = next_date

    # Order statistics
    total_orders = Order.objects.filter(created_at__range=[start_date, end_date]).count()
    completed_orders = Order.objects.filter(
        created_at__range=[start_date, end_date],
        status='DELIVERED'
    ).count()

    # Revenue statistics
    revenue_data = Order.objects.filter(
        created_at__range=[start_date, end_date],
        status='DELIVERED'
    ).aggregate(
        total_revenue=Sum('total'),
        avg_order_value=Avg('total'),
        order_count=Count('id')
    )

    total_revenue = revenue_data['total_revenue'] or 0
    avg_order_value = revenue_data['avg_order_value'] or 0

    # Product statistics
    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    
    # Using 'stock' field
    low_stock_products = Product.objects.filter(
        stock__lt=10,
        stock__gt=0
    ).count()
    
    out_of_stock_products = Product.objects.filter(stock=0).count()

    # Top selling products
    top_products = OrderItem.objects.filter(
        order__created_at__range=[start_date, end_date]
    ).values(
        'product__name', 'product__category__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum('total_price')
    ).order_by('-total_sold')[:10]

    # Category statistics
    category_stats = Category.objects.annotate(
        product_count=Count('products')
    ).values('name', 'product_count').order_by('-product_count')

    # Revenue by day
    revenue_by_day = []
    current_date = start_date

    while current_date <= end_date:
        next_date = current_date + timedelta(days=1)
        daily_revenue = Order.objects.filter(
            created_at__gte=current_date,
            created_at__lt=next_date,
            status='DELIVERED'
        ).aggregate(total=Sum('total'))['total'] or 0

        revenue_by_day.append(float(daily_revenue))
        current_date = next_date

    # Commission statistics
    total_commissions = Commission.objects.filter(
        created_at__range=[start_date, end_date]
    ).aggregate(total=Sum('commission_amount'))['total'] or 0

    paid_commissions = Commission.objects.filter(
        created_at__range=[start_date, end_date],
        status='PAID'
    ).aggregate(total=Sum('commission_amount'))['total'] or 0

    # Referral statistics - using correct fields
    total_referrals = Referral.objects.filter(created_at__range=[start_date, end_date]).count()
    
    # Using 'has_made_purchase' instead of 'is_active'
    active_referrals = Referral.objects.filter(
        created_at__range=[start_date, end_date],
        has_made_purchase=True
    ).count()

    context = {
        # Dates
        'start_date': start_date,
        'end_date': end_date,

        # User stats
        'total_users': total_users,
        'new_users': new_users,
        'active_users': active_users,
        'user_growth_data': json.dumps(user_growth_data),
        'date_labels': json.dumps(date_labels),

        # Order stats
        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'total_revenue': total_revenue,
        'avg_order_value': avg_order_value,
        'revenue_by_day': json.dumps(revenue_by_day),

        # Product stats
        'total_products': total_products,
        'active_products': active_products,
        'low_stock_products': low_stock_products,
        'out_of_stock_products': out_of_stock_products,
        'top_products': top_products,
        'category_stats': category_stats,

        # Affiliate stats
        'total_commissions': total_commissions,
        'paid_commissions': paid_commissions,
        'total_referrals': total_referrals,
        'active_referrals': active_referrals,

        # Chart data
        'chart_data': {
            'user_growth': user_growth_data,
            'revenue_by_day': revenue_by_day,
        }
    }

    return render(request, 'analytics/dashboard.html', context)


@login_required
def user_analytics(request):
    """User analytics with filters"""
    if not request.user.is_staff:
        messages.error(request, _('You are not authorized to access user analytics.'))
        return redirect('home')

    from users.models import User

    users = User.objects.all()

    # Filters
    role_filter = request.GET.get('role')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    search_query = request.GET.get('q')

    if role_filter:
        users = users.filter(role=role_filter)

    if date_from:
        users = users.filter(date_joined__date__gte=date_from)

    if date_to:
        users = users.filter(date_joined__date__lte=date_to)

    if search_query:
        users = users.filter(
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(phone__icontains=search_query)
        )

    # User statistics
    total_users = users.count()
    active_users = users.filter(is_active=True).count()
    verified_users = users.filter(is_verified=True).count()

    # User roles breakdown
    roles = users.values('role').annotate(count=Count('id')).order_by('-count')

    # Recent users
    recent_users = users.order_by('-date_joined')[:10]

    context = {
        'users': users,
        'total_users': total_users,
        'active_users': active_users,
        'verified_users': verified_users,
        'roles': roles,
        'recent_users': recent_users,
        'role_filter': role_filter,
        'date_from': date_from,
        'date_to': date_to,
        'search_query': search_query,
    }

    return render(request, 'analytics/user_analytics.html', context)


@login_required
def product_analytics(request):
    """Product analytics"""
    if not request.user.is_staff:
        messages.error(request, _('You are not authorized to access product analytics.'))
        return redirect('home')

    from products.models import Product, Category
    from orders.models import OrderItem

    # Get date range
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)

    # Product statistics - using correct field names
    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    out_of_stock = Product.objects.filter(stock=0).count()
    low_stock = Product.objects.filter(stock__lt=10, stock__gt=0).count()

    # Category distribution
    category_distribution = Category.objects.annotate(
        product_count=Count('products')
    ).values('name', 'product_count').order_by('-product_count')

    # Top selling products
    top_selling = OrderItem.objects.filter(
        order__created_at__range=[start_date, end_date]
    ).values(
        'product__name',
        'product__category__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum('total_price')
    ).order_by('-total_sold')[:10]

    # Recently added products
    recent_products = Product.objects.order_by('-created_at')[:10]

    context = {
        'total_products': total_products,
        'active_products': active_products,
        'out_of_stock': out_of_stock,
        'low_stock': low_stock,
        'category_distribution': category_distribution,
        'top_selling': top_selling,
        'recent_products': recent_products,
    }

    return render(request, 'analytics/product_analytics.html', context)


@login_required
def sales_analytics(request):
    """Sales analytics with filters"""
    if not request.user.is_staff:
        messages.error(request, _('You are not authorized to access sales analytics.'))
        return redirect('home')

    from orders.models import Order
    from orders.models import OrderItem

    orders = Order.objects.all()

    # Date filters
    period = request.GET.get('period', '30days')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')

    # Set date range based on period
    end_date = timezone.now()
    if period == '7days':
        start_date = end_date - timedelta(days=7)
    elif period == '30days':
        start_date = end_date - timedelta(days=30)
    elif period == '90days':
        start_date = end_date - timedelta(days=90)
    elif period == 'year':
        start_date = end_date - timedelta(days=365)
    else:
        start_date = end_date - timedelta(days=30)

    # Override with custom dates if provided
    if date_from:
        from datetime import datetime
        start_date = datetime.strptime(date_from, '%Y-%m-%d')
    if date_to:
        from datetime import datetime
        end_date = datetime.strptime(date_to, '%Y-%m-%d')

    orders = orders.filter(created_at__range=[start_date, end_date])

    # Status filter
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)

    # Sales statistics
    sales_stats = orders.aggregate(
        total_orders=Count('id'),
        total_revenue=Sum('total'),
        avg_order_value=Avg('total'),
        completed_orders=Count('id', filter=Q(status='DELIVERED'))
    )

    # Revenue by status
    revenue_by_status = orders.values('status').annotate(
        order_count=Count('id'),
        total_revenue=Sum('total')
    ).order_by('-total_revenue')

    # Daily revenue trend
    daily_revenue = []
    daily_labels = []

    current_date = start_date
    while current_date <= end_date:
        next_date = current_date + timedelta(days=1)
        daily_total = Order.objects.filter(
            created_at__gte=current_date,
            created_at__lt=next_date,
            status='DELIVERED'
        ).aggregate(total=Sum('total'))['total'] or 0

        daily_labels.append(current_date.strftime('%d/%m'))
        daily_revenue.append(float(daily_total))
        current_date = next_date

    # Top products by revenue
    top_products = OrderItem.objects.filter(
        order__created_at__range=[start_date, end_date]
    ).values(
        'product__name',
        'product__category__name'
    ).annotate(
        total_quantity=Sum('quantity'),
        total_revenue=Sum('total_price')
    ).order_by('-total_revenue')[:10]

    context = {
        'period': period,
        'date_from': date_from or start_date.strftime('%Y-%m-%d'),
        'date_to': date_to or end_date.strftime('%Y-%m-%d'),
        'sales_stats': sales_stats,
        'revenue_by_status': revenue_by_status,
        'daily_labels': json.dumps(daily_labels),
        'daily_revenue': json.dumps(daily_revenue),
        'top_products': top_products,
        'status_filter': status_filter,
        'orders_count': orders.count(),
    }

    return render(request, 'analytics/sales_analytics.html', context)


@login_required
def affiliate_analytics(request):
    """Affiliate analytics"""
    if not request.user.is_staff:
        messages.error(request, _('You are not authorized to access affiliate analytics.'))
        return redirect('home')

    from users.models import User
    from affiliates.models import Commission, Referral

    # Get date range
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)

    # Affiliate statistics
    total_affiliates = User.objects.filter(role='AFFILIATE').count()
    active_affiliates = User.objects.filter(role='AFFILIATE', is_active=True).count()

    # Commission statistics
    commission_stats = Commission.objects.filter(
        created_at__range=[start_date, end_date]
    ).aggregate(
        total_commission=Sum('commission_amount'),
        total_orders=Count('order'),
        avg_commission=Avg('commission_amount')
    )

    # Top affiliates
    top_affiliates = Commission.objects.filter(
        created_at__range=[start_date, end_date]
    ).values(
        'affiliate__email',
        'affiliate__first_name',
        'affiliate__last_name'
    ).annotate(
        total_commission=Sum('commission_amount'),
        total_orders=Count('order')
    ).order_by('-total_commission')[:10]

    # Referral statistics - using correct fields
    referral_stats = Referral.objects.filter(
        created_at__range=[start_date, end_date]
    ).aggregate(
        total_referrals=Count('id'),
        active_referrals=Count('id', filter=Q(has_made_purchase=True))
    )

    context = {
        'total_affiliates': total_affiliates,
        'active_affiliates': active_affiliates,
        'total_commission': commission_stats['total_commission'] or 0,
        'total_commission_orders': commission_stats['total_orders'] or 0,
        'avg_commission': commission_stats['avg_commission'] or 0,
        'top_affiliates': top_affiliates,
        'total_referrals': referral_stats['total_referrals'] or 0,
        'active_referrals': referral_stats['active_referrals'] or 0,
    }

    return render(request, 'analytics/affiliate_analytics.html', context)


@login_required
def export_sales_report(request):
    """Export sales report to CSV"""
    if not request.user.is_staff:
        messages.error(request, _('You are not authorized to export reports.'))
        return redirect('home')

    from django.http import HttpResponse
    import csv
    from orders.models import Order

    # Create HttpResponse object with CSV header
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="sales_report.csv"'

    writer = csv.writer(response)
    writer.writerow(['Order ID', 'Date', 'Customer', 'Total', 'Status', 'Payment Status'])

    orders = Order.objects.all().order_by('-created_at')[:1000]
    for order in orders:
        writer.writerow([
            order.order_number or str(order.id)[:8],
            order.created_at.strftime('%Y-%m-%d %H:%M'),
            order.email,
            float(order.total),
            order.get_status_display(),
            order.get_payment_status_display()
        ])

    return response


@login_required
def export_products_report(request):
    """Export products report to CSV"""
    if not request.user.is_staff:
        messages.error(request, _('You are not authorized to export reports.'))
        return redirect('home')

    from django.http import HttpResponse
    import csv
    from products.models import Product

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="products_report.csv"'

    writer = csv.writer(response)
    writer.writerow(['Product Name', 'SKU', 'Category', 'Price', 'Stock', 'Status'])

    products = Product.objects.all().order_by('-created_at')
    for product in products:
        writer.writerow([
            product.name,
            product.sku,
            product.category.name if product.category else 'N/A',
            float(product.price),
            product.stock,
            product.get_status_display()
        ])

    return response


@login_required
def export_data(request):
    """Export analytics data"""
    if not request.user.is_staff:
        messages.error(request, _('You are not authorized to export data.'))
        return redirect('home')

    export_format = request.GET.get('format', 'csv')

    if export_format == 'csv':
        from django.http import HttpResponse
        import csv

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="analytics_export.csv"'

        writer = csv.writer(response)

        # Write header
        writer.writerow(['Metric', 'Value', 'Date'])

        # Write data
        from users.models import User
        from orders.models import Order

        total_users = User.objects.count()
        total_orders = Order.objects.count()
        total_revenue = Order.objects.filter(status='DELIVERED').aggregate(total=Sum('total'))['total'] or 0

        writer.writerow(['Total Users', total_users, timezone.now().strftime('%Y-%m-%d')])
        writer.writerow(['Total Orders', total_orders, timezone.now().strftime('%Y-%m-%d')])
        writer.writerow(['Total Revenue', float(total_revenue), timezone.now().strftime('%Y-%m-%d')])

        return response

    elif export_format == 'json':
        from django.http import JsonResponse

        from users.models import User
        from orders.models import Order
        from products.models import Product

        data = {
            'timestamp': timezone.now().isoformat(),
            'metrics': {
                'total_users': User.objects.count(),
                'active_users': User.objects.filter(is_active=True).count(),
                'total_products': Product.objects.count(),
                'total_orders': Order.objects.count(),
                'total_revenue': float(Order.objects.filter(status='DELIVERED').aggregate(total=Sum('total'))['total'] or 0),
            }
        }

        return JsonResponse(data)

    return redirect('analytics:dashboard')
