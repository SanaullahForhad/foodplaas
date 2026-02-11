from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.utils.translation import gettext as _
from django.contrib.auth import get_user_model
from django.db import transaction, IntegrityError
from django.db.models import Sum, Count, Q
from django.contrib.auth import update_session_auth_hash
import random
import string
import csv
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from django.utils import timezone
from datetime import timedelta
from products.models import Product

# Import models
User = get_user_model()

# Try to import other models (handle if they don't exist)
try:
    from orders.models import Order, OrderItem
    has_orders = True
except ImportError:
    has_orders = False
    Order = None
    OrderItem = None

try:
    from products.models import Product, ProductReview
    has_products = True
except ImportError:
    has_products = False
    Product = None
    ProductReview = None

try:
    from affiliates.models import Commission, Referral
    has_affiliates = True
except ImportError:
    has_affiliates = False
    Commission = None
    Referral = None

try:
    from wallet.models import Wallet
    has_wallet = True
except ImportError:
    has_wallet = False
    Wallet = None

@login_required
def dashboard(request):
    """User dashboard based on role"""
    user = request.user
    context = {'user': user}

    if user.is_vendor:
        template = 'users/vendor_dashboard.html'
        if has_products:
            context.update({
                'total_products': Product.objects.filter(vendor=user).count(),
                'active_products': Product.objects.filter(vendor=user, is_active=True).count(),
            })
        else:
            context.update({
                'total_products': 0,
                'active_products': 0,
            })
        
        if has_orders and OrderItem:
            context['total_orders'] = OrderItem.objects.filter(vendor=user).count()
        else:
            context['total_orders'] = 0

    elif user.is_affiliate:
        template = 'users/affiliate_dashboard.html'
        
        if has_affiliates and Commission:
            total_commissions = Commission.objects.filter(
                affiliate=user
            ).aggregate(total=Sum('commission_amount'))['total'] or 0
        else:
            total_commissions = 0
        
        if has_affiliates and Referral:
            total_referrals = Referral.objects.filter(affiliate=user).count()
        else:
            total_referrals = 0
        
        wallet = None
        if has_wallet and Wallet:
            wallet, _ = Wallet.objects.get_or_create(user=user)
        
        context.update({
            'total_referrals': total_referrals,
            'total_commissions': total_commissions,
            'wallet': wallet,
        })

    elif user.is_customer:
        template = 'users/customer_dashboard.html'
        
        total_orders = 0
        recent_orders = []
        if has_orders and Order:
            total_orders = Order.objects.filter(user=user).count()
            recent_orders = Order.objects.filter(user=user).order_by('-created_at')[:5]
        
        reviews_count = 0
        if has_products and ProductReview:
            reviews_count = ProductReview.objects.filter(user=user).count()
        
        context.update({
            'total_orders': total_orders,
            'recent_orders': recent_orders,
            'reviews_count': reviews_count,
        })

    else:  # Admin
        template = 'users/admin_dashboard.html'
        
        # Get counts safely
        total_users = User.objects.count()
        total_vendors = User.objects.filter(role=User.Role.VENDOR).count()
        total_affiliates = User.objects.filter(role=User.Role.AFFILIATE).count()
        total_customers = User.objects.filter(role=User.Role.CUSTOMER).count()
        
        total_products = 0
        if has_products and Product:
            total_products = Product.objects.count()
        
        total_orders = 0
        total_revenue = 0
        if has_orders and Order:
            total_orders = Order.objects.count()
            total_revenue = Order.objects.aggregate(total=Sum('total'))['total'] or 0
        
        total_commissions = 0
        if has_affiliates and Commission:
            total_commissions = Commission.objects.aggregate(total=Sum('commission_amount'))['total'] or 0
        
        recent_users = User.objects.order_by('-date_joined')[:5]
        
        recent_orders = []
        if has_orders and Order:
            recent_orders = Order.objects.order_by('-created_at')[:5]
        
        context.update({
            'total_users': total_users,
            'total_vendors': total_vendors,
            'total_affiliates': total_affiliates,
            'total_customers': total_customers,
            'total_products': total_products,
            'total_orders': total_orders,
            'total_revenue': total_revenue,
            'total_commissions': total_commissions,
            'recent_users': recent_users,
            'recent_orders': recent_orders,
        })

    return render(request, template, context)

def register(request):
    """Customer registration"""
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')

        # Validation
        if not all([email, first_name, last_name, phone, password, password_confirm]):
            messages.error(request, _('All fields are required'))
            return render(request, 'users/register.html')

        if password != password_confirm:
            messages.error(request, _('Passwords do not match'))
            return render(request, 'users/register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, _('Email already registered. Please use a different email or login.'))
            return render(request, 'users/register.html')

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    phone=phone,
                    role=User.Role.CUSTOMER
                )

                # Auto login after registration
                user = authenticate(request, email=email, password=password)
                if user is not None:
                    login(request, user)
                    messages.success(request, _('Registration successful! Welcome to Foodplaas.'))
                    return redirect('users:dashboard')
                else:
                    messages.error(request, _('Login failed after registration. Please try logging in manually.'))
                    return redirect('users:login')

        except IntegrityError as e:
            messages.error(request, _('Registration failed due to database error. Please try again.'))
            return render(request, 'users/register.html')
        except Exception as e:
            messages.error(request, _('Registration failed. Please try again.'))
            return render(request, 'users/register.html')

    return render(request, 'users/register.html')

def vendor_register(request):
    """Vendor registration"""
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        company_name = request.POST.get('company_name')
        company_registration = request.POST.get('company_registration')
        tax_number = request.POST.get('tax_number')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')

        # Validation
        required_fields = [email, first_name, last_name, phone, company_name, password, password_confirm]
        if not all(required_fields):
            messages.error(request, _('All required fields must be filled'))
            return render(request, 'users/vendor_register.html')

        if password != password_confirm:
            messages.error(request, _('Passwords do not match'))
            return render(request, 'users/vendor_register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, _('Email already registered. Please use a different email or login.'))
            return render(request, 'users/vendor_register.html')

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    phone=phone,
                    role=User.Role.VENDOR,
                    company_name=company_name,
                    company_registration=company_registration or '',
                    tax_number=tax_number or '',
                    is_verified=False  # Admin needs to verify vendors
                )

                messages.success(request, _('Vendor registration submitted! Our team will review your application within 24-48 hours.'))
                messages.info(request, _('You will receive an email once your vendor account is approved.'))
                return redirect('home')

        except IntegrityError as e:
            messages.error(request, _('Registration failed due to database error. Please try again.'))
            return render(request, 'users/vendor_register.html')
        except Exception as e:
            messages.error(request, _('Registration failed. Please try again.'))
            return render(request, 'users/vendor_register.html')

    return render(request, 'users/vendor_register.html')

def affiliate_register(request):
    """Affiliate registration"""
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        referral_code = request.POST.get('referral_code', '')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')

        # Validation
        if not all([email, first_name, last_name, phone, password, password_confirm]):
            messages.error(request, _('All fields are required'))
            return render(request, 'users/affiliate_register.html')

        if password != password_confirm:
            messages.error(request, _('Passwords do not match'))
            return render(request, 'users/affiliate_register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, _('Email already registered. Please use a different email or login.'))
            return render(request, 'users/affiliate_register.html')

        try:
            with transaction.atomic():
                # Generate unique affiliate code
                while True:
                    affiliate_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
                    if not User.objects.filter(affiliate_code=affiliate_code).exists():
                        break

                user = User.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    phone=phone,
                    role=User.Role.AFFILIATE,
                    affiliate_code=affiliate_code,
                    referral_code=referral_code,
                    is_verified=True  # Affiliates auto-verified
                )

                # Create referral record if referral code provided
                if referral_code and has_affiliates and Referral:
                    try:
                        referrer = User.objects.get(affiliate_code=referral_code, role=User.Role.AFFILIATE)
                        Referral.objects.create(
                            affiliate=referrer,
                            referred_user=user,
                            referral_code=referral_code
                        )
                        messages.success(request, _('You have been referred by {}!').format(referrer.get_full_name()))
                    except User.DoesNotExist:
                        messages.warning(request, _('Invalid referral code. Registration continued without referral.'))

                messages.success(request, _('Affiliate registration successful!'))
                messages.info(request, _('Your affiliate code is: {}').format(affiliate_code))
                messages.info(request, _('You can now start sharing your referral link and earn commissions!'))

                # Auto login
                user = authenticate(request, email=email, password=password)
                if user is not None:
                    login(request, user)
                    return redirect('users:dashboard')
                else:
                    return redirect('users:login')

        except IntegrityError as e:
            messages.error(request, _('Registration failed due to database error. Please try again.'))
            return render(request, 'users/affiliate_register.html')
        except Exception as e:
            messages.error(request, _('Registration failed. Please try again.'))
            return render(request, 'users/affiliate_register.html')

    return render(request, 'users/affiliate_register.html')

@login_required
def profile(request):
    """User profile view"""
    user = request.user

    # If user hasn't set first_name/last_name, use email username
    if not user.first_name and user.email:
        username = user.email.split('@')[0]
        user.first_name = username

    orders_count = 0
    if has_orders and Order:
        orders_count = Order.objects.filter(user=user).count()

    context = {
        'user': user,
        'orders_count': orders_count,
    }

    return render(request, 'users/profile.html', context)

@login_required
def edit_profile(request):
    """Edit user profile"""
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.phone = request.POST.get('phone', '')

        # Save profile picture if uploaded
        if 'profile_picture' in request.FILES:
            user.profile_picture = request.FILES['profile_picture']

        user.save()
        messages.success(request, _('Profile updated successfully!'))
        return redirect('users:profile')

    return render(request, 'users/edit_profile.html')

@login_required
def change_password(request):
    """Change password view"""
    if request.method == 'POST':
        user = request.user
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        # Validation
        if not user.check_password(current_password):
            messages.error(request, _('Current password is incorrect'))
            return redirect('users:change_password')
        
        if new_password != confirm_password:
            messages.error(request, _('New passwords do not match'))
            return redirect('users:change_password')
        
        if len(new_password) < 8:
            messages.error(request, _('Password must be at least 8 characters long'))
            return redirect('users:change_password')
        
        # Set new password
        user.set_password(new_password)
        user.save()
        
        # Update session to prevent logout
        from django.contrib.auth import update_session_auth_hash
        update_session_auth_hash(request, user)
        
        messages.success(request, _('Password changed successfully!'))
        return redirect('users:profile')
    
    return render(request, 'users/change_password.html')

@login_required
def address_book(request):
    """Address book with Kuwaiti areas"""
    from .models import Address
    
    addresses = Address.objects.filter(user=request.user)
    
    # Kuwait governorates and areas
    kuwait_areas = {
        'Al Asimah': ['Kuwait City', 'Sharq', 'Qibla', 'Dasma', 'Bneid Al Qar'],
        'Hawalli': ['Hawalli', 'Salmiya', 'Mishref', 'Bayan', 'Salwa'],
        'Mubarak Al-Kabeer': ['Adan', 'Mubarak Al-Kabeer', 'Qurain', 'Abu Halifa'],
        'Al Ahmadi': ['Ahmadi', 'Fahaheel', 'Mangaf', 'Abu Hasaniya'],
        'Al Farwaniya': ['Farwaniya', 'Ardiya', 'Rabia', 'Jleeb Al-Shuyoukh'],
        'Al Jahra': ['Jahra', 'Sulaibiya', 'Saad Al Abdullah']
    }
    
    if request.method == 'POST':
        # Create new address
        Address.objects.create(
            user=request.user,
            full_name=request.POST.get('full_name'),
            phone=request.POST.get('phone'),
            email=request.POST.get('email'),
            governorate=request.POST.get('governorate'),
            area=request.POST.get('area'),
            block=request.POST.get('block'),
            street=request.POST.get('street'),
            house=request.POST.get('house'),
            additional_info=request.POST.get('additional_info'),
            is_default=request.POST.get('is_default') == 'on'
        )
        messages.success(request, _('Address added successfully!'))
        return redirect('users:address_book')
    
    return render(request, 'users/address_book.html', {
        'addresses': addresses,
        'kuwait_areas': kuwait_areas
    })

@login_required
def analytics_dashboard(request):
    """User analytics dashboard - Admin only"""
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, _('You do not have permission to access analytics.'))
        return redirect('users:dashboard')

    # Default date range: last 30 days
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)

    # Get filter parameters
    date_range = request.GET.get('date_range')
    user_type = request.GET.get('user_type', 'all')
    category = request.GET.get('category', 'all')
    sort_by = request.GET.get('sort_by', 'date_desc')

    # Filter users
    users = User.objects.all()

    # Apply date filter
    if date_range:
        try:
            start_str, end_str = date_range.split(' - ')
            start_date = timezone.datetime.strptime(start_str, '%d/%m/%Y')
            end_date = timezone.datetime.strptime(end_str, '%d/%m/%Y')
        except:
            pass

    users = users.filter(date_joined__range=[start_date, end_date])

    # Apply user type filter
    if user_type == 'new':
        # Users who joined in last 7 days
        week_ago = timezone.now() - timedelta(days=7)
        users = users.filter(date_joined__gte=week_ago)
    elif user_type == 'returning':
        # Users with more than 1 order
        users = users.annotate(order_count=Count('order'))
        users = users.filter(order_count__gt=1)
    elif user_type == 'premium':
        # Users who spent more than 100 KD
        users = users.annotate(total_spent=Sum('order__total'))
        users = users.filter(total_spent__gt=100)

    # Apply sorting
    if sort_by == 'date_desc':
        users = users.order_by('-date_joined')
    elif sort_by == 'date_asc':
        users = users.order_by('date_joined')
    elif sort_by == 'orders_desc':
        users = users.annotate(order_count=Count('order')).order_by('-order_count')
    elif sort_by == 'orders_asc':
        users = users.annotate(order_count=Count('order')).order_by('order_count')
    elif sort_by == 'revenue_desc':
        users = users.annotate(total_spent=Sum('order__total')).order_by('-total_spent')
    elif sort_by == 'revenue_asc':
        users = users.annotate(total_spent=Sum('order__total')).order_by('total_spent')

    # Prepare data for charts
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

    # Revenue data by day
    revenue_data = []
    current_date = start_date

    while current_date <= end_date:
        next_date = current_date + timedelta(days=1)
        revenue = 0
        if has_orders and Order:
            revenue = Order.objects.filter(
                created_at__gte=current_date,
                created_at__lt=next_date,
                status='completed'
            ).aggregate(total=Sum('total'))['total'] or 0

        revenue_data.append(float(revenue))
        current_date = next_date

    # Summary statistics
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()

    total_orders = 0
    if has_orders and Order:
        total_orders = Order.objects.filter(
            created_at__range=[start_date, end_date]
        ).count()

    total_revenue = 0
    if has_orders and Order:
        total_revenue = Order.objects.filter(
            created_at__range=[start_date, end_date],
            status='completed'
        ).aggregate(total=Sum('total'))['total'] or 0

    # Prepare user data for table
    user_list = []
    for user in users[:50]:  # Limit to 50 users for performance
        user_orders = Order.objects.filter(user=user) if has_orders and Order else []
        total_spent = 0
        if has_orders and Order:
            total_spent = user_orders.aggregate(total=Sum('total'))['total'] or 0
        
        user_list.append({
            'id': user.id,
            'name': user.get_full_name(),
            'email': user.email,
            'join_date': user.date_joined,
            'total_orders': user_orders.count() if has_orders else 0,
            'total_spent': total_spent,
            'status': 'active' if user.is_active else 'inactive',
            'last_login': user.last_login
        })

    context = {
        'users': user_list,
        'summary': {
            'total_users': total_users,
            'active_users': active_users,
            'total_orders': total_orders,
            'total_revenue': total_revenue,
        },
        'chart_data': {
            'user_growth': {
                'labels': date_labels,
                'values': user_growth_data,
            },
            'revenue': {
                'labels': date_labels,
                'values': revenue_data,
            }
        },
        'filters': {
            'date_range': f"{start_date.strftime('%d/%m/%Y')} - {end_date.strftime('%d/%m/%Y')}",
            'user_type': user_type,
            'category': category,
            'sort_by': sort_by,
        }
    }

    return render(request, 'users/analytics_dashboard.html', context)

@login_required
def analytics_export(request):
    """Export analytics data in CSV or PDF format"""
    if not request.user.is_staff:
        messages.error(request, _('You do not have permission to export analytics.'))
        return redirect('users:dashboard')

    export_format = request.GET.get('format', 'csv')

    # Get filter parameters
    date_range = request.GET.get('date_range')
    user_type = request.GET.get('user_type', 'all')
    sort_by = request.GET.get('sort_by', 'date_desc')

    # Default date range: last 30 days
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)

    if date_range:
        try:
            start_str, end_str = date_range.split(' - ')
            start_date = timezone.datetime.strptime(start_str, '%d/%m/%Y')
            end_date = timezone.datetime.strptime(end_str, '%d/%m/%Y')
        except:
            pass

    # Filter users
    users = User.objects.filter(date_joined__range=[start_date, end_date])

    # Apply user type filter
    if user_type == 'new':
        week_ago = timezone.now() - timedelta(days=7)
        users = users.filter(date_joined__gte=week_ago)
    elif user_type == 'returning':
        users = users.annotate(order_count=Count('order'))
        users = users.filter(order_count__gt=1)
    elif user_type == 'premium':
        users = users.annotate(total_spent=Sum('order__total'))
        users = users.filter(total_spent__gt=100)

    # Apply sorting
    if sort_by == 'date_desc':
        users = users.order_by('-date_joined')
    elif sort_by == 'date_asc':
        users = users.order_by('date_joined')
    elif sort_by == 'orders_desc':
        users = users.annotate(order_count=Count('order')).order_by('-order_count')
    elif sort_by == 'orders_asc':
        users = users.annotate(order_count=Count('order')).order_by('order_count')
    elif sort_by == 'revenue_desc':
        users = users.annotate(total_spent=Sum('order__total')).order_by('-total_spent')
    elif sort_by == 'revenue_asc':
        users = users.annotate(total_spent=Sum('order__total')).order_by('total_spent')

    if export_format == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="analytics_export_{timezone.now().strftime("%Y%m%d")}.csv"'

        writer = csv.writer(response)
        writer.writerow(['ID', 'Name', 'Email', 'Join Date', 'Total Orders', 'Total Spent (KD)', 'Status'])

        for user in users:
            total_orders = 0
            total_spent = 0
            if has_orders and Order:
                total_orders = Order.objects.filter(user=user).count()
                total_spent = Order.objects.filter(user=user).aggregate(total=Sum('total'))['total'] or 0

            writer.writerow([
                user.id,
                user.get_full_name(),
                user.email,
                user.date_joined.strftime('%Y-%m-%d'),
                total_orders,
                f"{total_spent:.3f}",
                'Active' if user.is_active else 'Inactive'
            ])

        return response

    elif export_format == 'pdf':
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="analytics_report_{timezone.now().strftime("%Y%m%d")}.pdf"'

        doc = SimpleDocTemplate(response, pagesize=letter)
        elements = []

        styles = getSampleStyleSheet()
        elements.append(Paragraph("Foodplaas Analytics Report", styles['Title']))
        elements.append(Paragraph(f"Date Range: {start_date.strftime('%d/%m/%Y')} to {end_date.strftime('%d/%m/%Y')}", styles['Normal']))

        # Summary table
        total_orders_count = 0
        total_revenue_val = 0
        if has_orders and Order:
            total_orders_count = Order.objects.filter(created_at__range=[start_date, end_date]).count()
            total_revenue_val = Order.objects.filter(created_at__range=[start_date, end_date], status='completed').aggregate(total=Sum('total'))['total'] or 0
        
        summary_data = [
            ['Metric', 'Value'],
            ['Total Users', str(User.objects.count())],
            ['Active Users', str(User.objects.filter(is_active=True).count())],
            ['Total Orders', str(total_orders_count)],
            ['Total Revenue', f"KD {total_revenue_val:.3f}"]
        ]

        summary_table = Table(summary_data)
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))

        elements.append(summary_table)

        doc.build(elements)
        return response

    return redirect('users:analytics_dashboard')

# ==================== PLACEHOLDER VIEWS ====================

@login_required
def wishlist(request):
    """Placeholder wishlist view"""
    return render(request, 'users/placeholder.html', {
        'title': 'Wishlist',
        'message': 'Wishlist feature is coming soon!',
        'icon': 'fas fa-heart'
    })

@login_required
def wishlist_count(request):
    """Placeholder wishlist count for AJAX"""
    return JsonResponse({'count': 0})

@login_required
def notifications(request):
    """Placeholder notifications view"""
    return render(request, 'users/placeholder.html', {
        'title': 'Notifications',
        'message': 'Notifications feature is coming soon!',
        'icon': 'fas fa-bell'
    })

@login_required
def notification_count(request):
    """Placeholder notifications count for AJAX"""
    return JsonResponse({'count': 0})

@login_required
def sales_report(request):
    """Placeholder sales report view"""
    if not request.user.is_staff and not request.user.is_superuser:
        return redirect('users:dashboard')

    return render(request, 'users/placeholder.html', {
        'title': 'Sales Report',
        'message': 'Sales report feature is coming soon!',
        'icon': 'fas fa-chart-line'
    })

def placeholder_view(request):
    """Generic placeholder view"""
    return render(request, 'users/placeholder.html', {
        'title': 'Coming Soon',
        'message': 'This feature is under development.',
        'icon': 'fas fa-tools'
    })
