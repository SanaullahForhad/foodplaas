from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.utils.translation import gettext as _
from django.contrib.auth import get_user_model
from django.db import transaction, IntegrityError
from django.contrib.auth import authenticate, login
from django.db.models import Sum, Count, Q
from django.contrib.auth import update_session_auth_hash
import random
import string
import csv
from django.db.models import F
from django.db import models
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from django.utils import timezone
from datetime import timedelta
from django.views.decorators.csrf import csrf_protect
from products.models import Product
from django.contrib.auth.decorators import user_passes_test
from django.db import IntegrityError, transaction
from django.urls import reverse
from .models import User
from django.shortcuts import render, redirect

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

@csrf_protect
def custom_login(request):
    if request.method == 'POST':
        email = request.POST.get('username')
        password = request.POST.get('password')
        remember_me = request.POST.get('remember_me')
        
        # Authenticate user
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            login(request, user)
            
            # Session expiry based on remember me
            if not remember_me:
                # Session expires when browser closes
                request.session.set_expiry(0)
            else:
                # Session lasts for 2 weeks (1209600 seconds)
                request.session.set_expiry(1209600)
            
            messages.success(request, _('Login successful! Welcome back.'))
            
            # Get next parameter if exists
            next_url = request.POST.get('next') or request.GET.get('next')
            
            # Role-based redirect
            if next_url:
                return redirect(next_url)
            elif user.is_superuser or user.is_staff:
                return redirect('admin:index')
            elif hasattr(user, 'role') and user.role == 'VENDOR':
                return redirect('users:vendor_dashboard')
            elif hasattr(user, 'role') and user.role == 'AFFILIATE':
                return redirect('users:affiliate_dashboard')
            else:
                return redirect('users:customer_dashboard')
        else:
            messages.error(request, _('Invalid email or password. Please try again.'))
    
    return render(request, 'users/login.html')

def register(request):
    """Customer registration with affiliate tracking"""
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        
        # অ্যাফিলিয়েট কোড যোগ করুন
        referral_code = request.POST.get('referral_code')  # নতুন ফিল্ড
        affiliate_code_from_cookie = request.COOKIES.get('referral_code') or request.session.get('referral_code')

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
                
                # ============ অ্যাফিলিয়েট ট্র্যাকিং ============
                # 1. ফর্ম থেকে রেফারেল কোড নিন
                final_referral_code = referral_code or affiliate_code_from_cookie
                
                if final_referral_code:
                    try:
                        # অ্যাফিলিয়েট খুঁজুন
                        affiliate = User.objects.get(
                            affiliate_code=final_referral_code,
                            role='AFFILIATE',
                            is_active=True
                        )
                        
                        # Referral তৈরি করুন
                        from affiliates.models import Referral
                        Referral.objects.create(
                            affiliate=affiliate,
                            referred_user=user,
                            referral_code=final_referral_code,
                            has_made_purchase=False
                        )
                        
                        # কুকি থেকে কোড রিমুভ করুন
                        response = redirect('users:dashboard')
                        response.delete_cookie('referral_code')
                        
                        # সেশন থেকে রিমুভ করুন
                        if 'referral_code' in request.session:
                            del request.session['referral_code']
                            
                        messages.success(request, _(f'You were referred by affiliate: {affiliate.email}'))
                        
                    except User.DoesNotExist:
                        # ভুল অ্যাফিলিয়েট কোড, ইগনোর করুন
                        pass
                
                # ============ অটো লগইন ============
                user = authenticate(request, email=email, password=password)
                if user is not None:
                    login(request, user)
                    messages.success(request, _('Registration successful! Welcome to Foodplaas.'))
                    
                    # রেসপন্সে কুকি ক্লিয়ার করুন
                    response = redirect('users:dashboard')
                    response.delete_cookie('referral_code')
                    return response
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

@login_required
def vendor_registration_status(request):
    """Vendor registration status page"""
    user = request.user

    # Check if user is vendor
    if user.role != User.Role.VENDOR:
        messages.error(request, _('You are not registered as a vendor.'))
        return redirect('home')

    # Calculate estimated approval time
    from datetime import datetime, timedelta
    registration_date = user.date_joined
    estimated_approval = registration_date + timedelta(hours=48)  # 48 hours review time

    # Check if already approved
    is_approved = user.is_verified

    # Generate vendor ID - UUID ইস্যু ফিক্স
    # user.id যদি UUID হয়, তাহলে integer-এ কনভার্ট করে নিন
    if hasattr(user.id, 'int'):  # UUID objects have int attribute
        user_id_int = user.id.int
    else:
        user_id_int = int(user.id)  # try to convert to int
    
    vendor_id = f"VENDOR-{user_id_int:06d}-{user.date_joined.strftime('%Y%m')}"

    context = {
        'user': user,
        'vendor_id': vendor_id,
        'registration_date': registration_date,
        'estimated_approval': estimated_approval,
        'is_approved': is_approved,
        'status': 'approved' if is_approved else 'pending',
        'status_color': 'success' if is_approved else 'warning',
        'status_text': _('Approved') if is_approved else _('Pending Review'),
        'business_id': 'HKO-001',
    }

    return render(request, 'users/vendor_status.html', context)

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

                # Auto login the user
                from django.contrib.auth import login
                login(request, user)

                # সেশন থেকে পুরোনো কার্ট ইউজারের সাথে লিংক করুন (যদি থাকে)
                session_key = request.session.session_key
                if session_key:
                    try:
                        from orders.models import Cart
                        anonymous_cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
                        if anonymous_cart:
                            anonymous_cart.user = user
                            anonymous_cart.session_key = None
                            anonymous_cart.save()
                            print(f"Anonymous cart {anonymous_cart.id} linked to user {user.id}")
                    except Exception as e:
                        print(f"Error linking cart: {e}")

                messages.success(request, _('Welcome to Foodplaas! Your vendor registration has been submitted successfully.'))
                messages.info(request, _('Our team will review your application within 24-48 hours.'))

                # Redirect to vendor status page
                return redirect('users:vendor_status')

        except IntegrityError as e:
            messages.error(request, _('Registration failed due to database error. Please try again.'))
            return render(request, 'users/vendor_register.html')
        except Exception as e:
            print(f"Registration error: {e}")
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

def test_image(request):
    from users.models import User
    users = User.objects.all()
    return render(request, 'users/test_image.html', {'users': users})

@login_required
def referral_list(request):
    """Display user's referrals"""
    if not request.user.is_affiliate and not request.user.is_staff:
        messages.error(request, _('You are not authorized to view referrals.'))
        return redirect('home')
    
    from affiliates.models import Referral
    
    if request.user.is_staff:
        referrals = Referral.objects.all().select_related('affiliate', 'referred_user').order_by('-created_at')
    else:
        referrals = Referral.objects.filter(affiliate=request.user).select_related('referred_user').order_by('-created_at')
    
    # Statistics
    total_referrals = referrals.count()
    active_referrals = referrals.filter(has_made_purchase=True).count()
    pending_referrals = referrals.filter(has_made_purchase=False).count()
    
    context = {
        'referrals': referrals,
        'total_referrals': total_referrals,
        'active_referrals': active_referrals,
        'pending_referrals': pending_referrals,
    }
    
    return render(request, 'users/referral_list.html', context)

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
    """Edit user profile and its associated UserProfile model"""
    user = request.user

    # প্রোফাইল অবজেক্টটি নিশ্চিত করুন (যদি না থাকে তবে তৈরি হবে)
    from .models import UserProfile
    profile, created = UserProfile.objects.get_or_create(user=user)

    if request.method == 'POST':
        try:
            # ১. বেসিক ইউজার ইনফো আপডেট
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            user.phone = request.POST.get('phone', user.phone)
            
            # ✅ এভাটার আপলোড হ্যান্ডলিং (এটা ঠিক করুন)
            if 'avatar' in request.FILES:
                # পুরাতন এভাটার ডিলিট করুন (যদি থাকে)
                if user.avatar:
                    user.avatar.delete(save=False)
                
                # নতুন এভাটার সেভ করুন
                user.avatar = request.FILES['avatar']
                print(f"Avatar uploaded via form: {user.avatar.name}")
            
            user.save()

            # ২. প্রোফাইল ইনফো আপডেট
            profile.address = request.POST.get('address', profile.address)
            profile.city = request.POST.get('city', profile.city)
            profile.country = request.POST.get('country', profile.country)

            # অন্যান্য ফিল্ড (যদি থাকে)
            if hasattr(profile, 'state'):
                profile.state = request.POST.get('state', profile.state)
            if hasattr(profile, 'postal_code'):
                profile.postal_code = request.POST.get('postal_code', profile.postal_code)
            if hasattr(profile, 'date_of_birth'):
                profile.date_of_birth = request.POST.get('date_of_birth', profile.date_of_birth)

            profile.save()
            
            messages.success(request, _('Profile updated successfully!'))
            return redirect('users:profile')

        except Exception as e:
            messages.error(request, _('Error updating profile: ') + str(e))
            print(f"Profile update error: {e}")
            import traceback
            traceback.print_exc()

    # GET রিকোয়েস্টের জন্য
    context = {
        'user': user,
        'profile': profile,
    }
    return render(request, 'users/edit_profile.html', context)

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
@user_passes_test(lambda u: u.is_vendor)
def vendor_dashboard(request):
    """Complete vendor dashboard with all statistics"""
    from django.db.models import Sum, Count, Q, F
    from django.utils import timezone
    from datetime import timedelta
    from products.models import Product
    from orders.models import OrderItem, Order
    from wallet.models import Wallet, Transaction
    from users.models import Notification
    from products.models import ProductReview
    from django.db.models import Avg

    user = request.user

    # ============ WALLET INFORMATION ============
    wallet, created = Wallet.objects.get_or_create(user=user)
    transactions = Transaction.objects.filter(wallet=wallet).order_by('-created_at')[:10]

    pending_withdrawals = Transaction.objects.filter(
        wallet=wallet,
        transaction_type='DEBIT',
        status='PENDING'
    ).aggregate(total=Sum('amount'))['total'] or 0

    # ============ PRODUCT STATISTICS ============
    products = Product.objects.filter(vendor=user)

    product_stats = {
        'total': products.count(),
        'active': products.filter(is_active=True, status='APPROVED').count(),
        'pending': products.filter(status='PENDING').count(),
        'rejected': products.filter(status='REJECTED').count(),
        'draft': products.filter(status='DRAFT').count(),
        'out_of_stock': products.filter(stock=0).count(),
        'low_stock': products.filter(stock__lte=F('low_stock_threshold')).exclude(stock=0).count(),
    }

    # Recent products
    recent_products = products.order_by('-created_at')[:5]

    # ============ ORDER STATISTICS ============
    order_items = OrderItem.objects.filter(vendor=user)

    order_stats = {
        'total': order_items.count(),
        'pending': order_items.filter(order__status='PENDING').count(),
        'confirmed': order_items.filter(order__status='CONFIRMED').count(),
        'processing': order_items.filter(order__status='PROCESSING').count(),
        'shipped': order_items.filter(order__status='SHIPPED').count(),
        'delivered': order_items.filter(order__status='DELIVERED').count(),
        'cancelled': order_items.filter(order__status='CANCELLED').count(),
    }

    # ============ TODAY'S ORDERS ============
    # ✅ প্রথমে today ডিফাইন করুন, তারপর ব্যবহার করুন
    today = timezone.now().date()
    todays_orders = order_items.filter(order__created_at__date=today)[:10]

    # ============ REVENUE STATISTICS ============
    total_revenue = order_items.filter(
        order__status='DELIVERED'
    ).aggregate(total=Sum('total_price'))['total'] or 0

    # Monthly revenue
    last_30_days = timezone.now() - timedelta(days=30)
    monthly_revenue = order_items.filter(
        order__status='DELIVERED',
        order__created_at__gte=last_30_days
    ).aggregate(total=Sum('total_price'))['total'] or 0

    # ============ NOTIFICATIONS ============
    unread_notifications = Notification.objects.filter(
        user=user,
        is_read=False
    )[:5]

    # ============ PERFORMANCE METRICS ============
    # Average rating for vendor's products
    avg_rating = ProductReview.objects.filter(
        product__in=products
    ).aggregate(Avg('rating'))['rating__avg'] or 0

    # Top selling products
    top_products = order_items.values(
        'product__id', 'product__name', 'product__image'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum('total_price')
    ).order_by('-total_sold')[:5]

    context = {
        'vendor': user,
        'wallet': wallet,
        'transactions': transactions,
        'pending_withdrawals': pending_withdrawals,
        'product_stats': product_stats,
        'recent_products': recent_products,
        'order_stats': order_stats,
        'todays_orders': todays_orders,
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'unread_notifications': unread_notifications,
        'avg_rating': round(avg_rating, 1),
        'top_products': top_products,
    }

    return render(request, 'users/vendor_dashboard.html', context)
    
    # ============ WALLET INFORMATION ============
    wallet, created = Wallet.objects.get_or_create(user=user)
    transactions = Transaction.objects.filter(wallet=wallet).order_by('-created_at')[:10]


from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect

@login_required
def withdraw_request(request):
    """Handle withdrawal requests for affiliates"""
    if request.user.role != 'AFFILIATE':
        messages.error(request, _('Access denied. Affiliates only.'))
        return redirect('users:profile')
    
    if request.method == 'POST':
        # Process withdrawal request
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        account_details = request.POST.get('account_details')
        
        # Validate
        if not amount or not payment_method or not account_details:
            messages.error(request, _('All fields are required.'))
            return redirect('users:withdraw')
        
        try:
            amount = float(amount)
            if amount <= 0:
                raise ValueError(_('Amount must be positive'))
                
            # Check if user has wallet and sufficient balance
            if hasattr(request.user, 'wallet'):
                wallet = request.user.wallet
                if wallet.balance < amount:
                    messages.error(request, _('Insufficient balance.'))
                    return redirect('users:withdraw')
                
                # Create withdrawal request (you may need to import WithdrawalRequest model)
                from wallet.models import WithdrawalRequest
                withdrawal = WithdrawalRequest.objects.create(
                    wallet=wallet,
                    amount=amount,
                    payment_method=payment_method,
                    account_details=account_details
                )
                
                messages.success(request, _('Withdrawal request submitted successfully.'))
                return redirect('users:affiliate_dashboard')
            else:
                messages.error(request, _('No wallet found for your account.'))
                
        except ValueError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, _('Error processing withdrawal request.'))
    
    # GET request - show form
    context = {
        'wallet_balance': request.user.wallet.balance if hasattr(request.user, 'wallet') else 0,
        'payment_methods': [
            ('bank_transfer', _('Bank Transfer')),
            ('paypal', _('PayPal')),
            ('vodafone_cash', _('Vodafone Cash')),
            ('zain_cash', _('Zain Cash')),
        ]
    }
    return render(request, 'users/withdraw_request.html', context)

# ============ URL আপডেট করুন ============
# users/urls.py - এ এই পাথ যোগ করুন
# path('vendor/dashboard/', views.vendor_dashboard, name='vendor_dashboard'),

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

@login_required
def deactivate_account(request):
    """Deactivate user account"""
    if request.method == 'POST':
        user = request.user
        # Confirm password before deactivating
        password = request.POST.get('password')
        if user.check_password(password):
            user.is_active = False
            user.save()
            
            # Logout the user
            from django.contrib.auth import logout
            logout(request)
            
            messages.success(request, _('Your account has been deactivated successfully.'))
            return redirect('home')
        else:
            messages.error(request, _('Incorrect password. Account not deactivated.'))
            return redirect('users:edit_profile')
    
    # If GET request, show confirmation page
    return render(request, 'users/deactivate_confirm.html')

@login_required
def dashboard_redirect(request):
    """Redirect user to appropriate dashboard based on role"""
    if request.user.is_admin:
        return redirect('admin:index')
    elif request.user.is_vendor:
        return redirect('users:vendor_dashboard')
    elif request.user.is_affiliate:
        return redirect('users:affiliate_dashboard')
    else:
        return redirect('users:customer_dashboard')

@login_required
def vendor_dashboard(request):
    """Vendor dashboard view"""
    user = request.user
    context = {
        'user': user,
    }
    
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

    return render(request, 'users/vendor_dashboard.html', context)

@login_required
def affiliate_dashboard(request):
    """Affiliate dashboard view"""
    user = request.user
    context = {'user': user}
    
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
    
    return render(request, 'users/affiliate_dashboard.html', context)

@login_required
def customer_dashboard(request):
    """Customer dashboard view"""
    user = request.user
    context = {'user': user}
    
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
    
    return render(request, 'users/customer_dashboard.html', context)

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
def sales_report(request):
    """Placeholder sales report view"""
    if not request.user.is_staff and not request.user.is_superuser:
        return redirect('users:dashboard')

    return render(request, 'users/placeholder.html', {
        'title': 'Sales Report',
        'message': 'Sales report feature is coming soon!',
        'icon': 'fas fa-chart-line'
    })

@login_required
def notification_list(request):
    """Display all notifications for the user"""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    
    # Mark as read when viewed
    unread_count = notifications.filter(is_read=False).count()
    
    context = {
        'notifications': notifications,
        'unread_count': unread_count,
    }
    return render(request, 'users/notifications.html', context)

@login_required
def notification_detail(request, notification_id):
    """View single notification"""
    try:
        notification = Notification.objects.get(id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()
        
        context = {
            'notification': notification
        }
        return render(request, 'users/notification_detail.html', context)
    except Notification.DoesNotExist:
        messages.error(request, _('Notification not found'))
        return redirect('users:notifications')

@login_required
def mark_notification_read(request, notification_id):
    """Mark a notification as read (AJAX)"""
    try:
        notification = Notification.objects.get(id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()
        return JsonResponse({'success': True})
    except Notification.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Not found'}, status=404)

@login_required
def mark_all_read(request):
    """Mark all notifications as read"""
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    messages.success(request, _('All notifications marked as read'))
    return redirect('users:notifications')

@login_required
def notification_count(request):
    """Get unread notification count (AJAX)"""
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'count': count})

def placeholder_view(request):
    """Generic placeholder view"""
    return render(request, 'users/placeholder.html', {
        'title': 'Coming Soon',
        'message': 'This feature is under development.',
        'icon': 'fas fa-tools'
    })
