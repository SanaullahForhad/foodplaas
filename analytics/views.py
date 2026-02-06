from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib.admin.views.decorators import staff_member_required
from orders.models import Order
from products.models import Product
from affiliates.models import Commission, Referral
from users.models import User

@staff_member_required
def analytics_dashboard(request):
    # Basic analytics data
    total_orders = Order.objects.count()
    total_revenue = sum(order.total for order in Order.objects.all())
    total_products = Product.objects.count()
    total_users = User.objects.count()
    total_affiliates = User.objects.filter(role='AFFILIATE').count()
    total_vendors = User.objects.filter(role='VENDOR').count()
    
    # Recent orders
    recent_orders = Order.objects.order_by('-created_at')[:10]
    
    # Top products
    top_products = Product.objects.filter(is_active=True).order_by('-stock_quantity')[:10]
    
    context = {
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'total_products': total_products,
        'total_users': total_users,
        'total_affiliates': total_affiliates,
        'total_vendors': total_vendors,
        'recent_orders': recent_orders,
        'top_products': top_products,
    }
    return render(request, 'analytics/dashboard.html', context)

@staff_member_required
def sales_analytics(request):
    orders = Order.objects.all().order_by('-created_at')
    
    # Calculate monthly sales
    monthly_sales = {}
    for order in orders:
        month_year = order.created_at.strftime('%Y-%m')
        if month_year not in monthly_sales:
            monthly_sales[month_year] = 0
        monthly_sales[month_year] += float(order.total)
    
    context = {
        'orders': orders,
        'monthly_sales': monthly_sales,
    }
    return render(request, 'analytics/sales.html', context)

@staff_member_required
def product_analytics(request):
    products = Product.objects.all()
    low_stock_products = products.filter(stock_quantity__lte=10, stock_quantity__gt=0)
    out_of_stock_products = products.filter(stock_quantity=0)
    
    context = {
        'total_products': products.count(),
        'active_products': products.filter(is_active=True).count(),
        'low_stock_products': low_stock_products,
        'out_of_stock_products': out_of_stock_products,
    }
    return render(request, 'analytics/products.html', context)

@staff_member_required
def affiliate_analytics(request):
    affiliates = User.objects.filter(role='AFFILIATE')
    referrals = Referral.objects.all()
    commissions = Commission.objects.all()
    
    total_commission = sum(c.commission_amount for c in commissions)
    total_paid = sum(c.commission_amount for c in commissions.filter(status='PAID'))
    
    context = {
        'total_affiliates': affiliates.count(),
        'total_referrals': referrals.count(),
        'total_commission': total_commission,
        'total_paid': total_paid,
        'affiliates': affiliates,
    }
    return render(request, 'analytics/affiliates.html', context)
