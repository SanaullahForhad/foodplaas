from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib.auth import get_user_model
from django.db import transaction
import random
import string

User = get_user_model()

def register(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        
        if password != password_confirm:
            messages.error(request, _('Passwords do not match'))
            return render(request, 'users/register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, _('Email already registered'))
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
                login(request, user)
                messages.success(request, _('Registration successful! Welcome to Foodplaas.'))
                return redirect('dashboard')
                
        except Exception as e:
            messages.error(request, _('Registration failed. Please try again.'))
    
    return render(request, 'users/register.html')

def vendor_register(request):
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
        
        if password != password_confirm:
            messages.error(request, _('Passwords do not match'))
            return render(request, 'users/vendor_register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, _('Email already registered'))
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
                    company_registration=company_registration,
                    tax_number=tax_number,
                    is_verified=False  # Admin needs to verify vendors
                )
                
                messages.success(request, _('Vendor registration submitted! Our team will review your application.'))
                return redirect('home')
                
        except Exception as e:
            messages.error(request, _('Registration failed. Please try again.'))
    
    return render(request, 'users/vendor_register.html')

def affiliate_register(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        referral_code = request.POST.get('referral_code', '')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        
        if password != password_confirm:
            messages.error(request, _('Passwords do not match'))
            return render(request, 'users/affiliate_register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, _('Email already registered'))
            return render(request, 'users/affiliate_register.html')
        
        try:
            with transaction.atomic():
                # Generate unique affiliate code
                affiliate_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
                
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
                if referral_code:
                    try:
                        referrer = User.objects.get(affiliate_code=referral_code)
                        from affiliates.models import Referral
                        Referral.objects.create(
                            affiliate=referrer,
                            referred_user=user,
                            referral_code=referral_code
                        )
                    except User.DoesNotExist:
                        pass
                
                messages.success(request, _('Affiliate registration successful! Your affiliate code is: ') + affiliate_code)
                return redirect('login')
                
        except Exception as e:
            messages.error(request, _('Registration failed. Please try again.'))
    
    return render(request, 'users/affiliate_register.html')

@login_required
def profile(request):
    return render(request, 'users/profile.html')

@login_required
def dashboard(request):
    user = request.user
    context = {
        'user': user,
    }
    
    if user.is_vendor:
        template = 'users/vendor_dashboard.html'
    elif user.is_affiliate:
        template = 'users/affiliate_dashboard.html'
    elif user.is_customer:
        template = 'users/customer_dashboard.html'
    else:
        template = 'users/admin_dashboard.html'
    
    return render(request, template, context)
