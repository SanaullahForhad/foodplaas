# affiliates/views.py
import uuid
import random
import string
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext as _
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django.http import JsonResponse
from decimal import Decimal
from .models import Referral, Commission, Withdrawal, AffiliateSettings

@login_required
def affiliate_dashboard(request):
    """Main affiliate dashboard"""
    print(f"User: {request.user.email}, Role: {request.user.role}")
    
    # Check if user is affiliate
    if request.user.role != 'AFFILIATE':
        messages.warning(request, _('You need to be registered as an affiliate to access this page.'))
        messages.info(request, _('Please register as an affiliate first or contact admin.'))
        return redirect('affiliates:register')  # যদি register page থাকে
    
    # Generate affiliate code if not exists
    if not request.user.affiliate_code:
        import random
        import string
        request.user.affiliate_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        request.user.save()
        print(f"Generated new affiliate code: {request.user.affiliate_code}")
    
    # Get stats
    total_referrals = Referral.objects.filter(affiliate=request.user).count()
    pending_referrals = Referral.objects.filter(
        affiliate=request.user,
        has_made_purchase=False
    ).count()
    converted_referrals = Referral.objects.filter(
        affiliate=request.user,
        has_made_purchase=True
    ).count()
    
    # Commission stats
    commissions = Commission.objects.filter(affiliate=request.user)
    total_commission = commissions.aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    pending_commission = commissions.filter(status='pending').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    approved_commission = commissions.filter(status='approved').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    paid_commission = commissions.filter(status='paid').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    
    # Recent referrals
    recent_referrals = Referral.objects.filter(affiliate=request.user).order_by('-created_at')[:10]
    
    # Recent commissions
    recent_commissions = Commission.objects.filter(affiliate=request.user).order_by('-created_at')[:10]
    
    # Recent withdrawals
    recent_withdrawals = Withdrawal.objects.filter(affiliate=request.user).order_by('-created_at')[:5]
    withdrawals_count = Withdrawal.objects.filter(affiliate=request.user).count()
    
    # Monthly commission data for chart
    from django.db.models.functions import TruncMonth
    import calendar
    
    monthly_commissions = Commission.objects.filter(
        affiliate=request.user,
        status__in=['approved', 'paid']
    ).annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        total=Sum('commission_amount')
    ).order_by('-month')[:6]
    
    # Format monthly data for template
    monthly_data = []
    for item in monthly_commissions:
        if item['month']:
            monthly_data.append({
                'year': item['month'].year,
                'month': item['month'].month,
                'month_name': calendar.month_name[item['month'].month],
                'total': item['total']
            })
    
    # Settings
    try:
        settings = AffiliateSettings.objects.first()
        if not settings:
            # Create settings if not exists
            settings = AffiliateSettings.objects.create(
                commission_rate=10.00,
                min_withdrawal_amount=10.000,
                cookie_duration=30,
                is_active=True
            )
            print("Created new settings automatically")
    except Exception as e:
        print(f"Settings error: {e}")
        settings = None
    
    # Calculate conversion rate
    conversion_rate = 0
    if total_referrals > 0:
        conversion_rate = (converted_referrals / total_referrals) * 100
    
    context = {
        # Stats
        'total_referrals': total_referrals,
        'pending_referrals': pending_referrals,
        'converted_referrals': converted_referrals,
        'conversion_rate': conversion_rate,
        
        # Commission
        'total_commission': total_commission,
        'pending_commission': pending_commission,
        'approved_commission': approved_commission,
        'paid_commission': paid_commission,
        'available_balance': approved_commission,
        
        # Recent items
        'recent_referrals': recent_referrals,
        'recent_commissions': recent_commissions,
        'recent_withdrawals': recent_withdrawals,
        'withdrawals_count': withdrawals_count,
        
        # Monthly data
        'monthly_commissions': monthly_data,
        
        # Settings
        'settings': settings,
        
        # Referral link
        'referral_link': request.build_absolute_uri('/') + f'?ref={request.user.affiliate_code}',
        
        # User info
        'user': request.user,
    }
    
    return render(request, 'affiliates/dashboard.html', context)

@login_required
def affiliate_register(request):
    """Register as an affiliate"""
    if request.method == 'POST':
        # Update user role
        request.user.role = 'AFFILIATE'
        
        # Generate affiliate code
        import random
        import string
        request.user.affiliate_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        request.user.save()
        
        messages.success(request, _('You are now registered as an affiliate!'))
        return redirect('affiliates:dashboard')
    
    return render(request, 'affiliates/register.html')

@login_required
def generate_referral_link(request):
    """Generate a new referral link"""
    # GET request - show the form/page
    if request.method == 'GET':
        context = {
            'referral_link': request.build_absolute_uri('/') + f'?ref={request.user.affiliate_code}' if request.user.affiliate_code else None,
            'affiliate_code': request.user.affiliate_code,
        }
        return render(request, 'affiliates/generate_link.html', context)
    
    # POST request - generate new code
    elif request.method == 'POST':
        # Generate a unique code if not exists
        if not request.user.affiliate_code:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            # Check if code is unique
            while User.objects.filter(affiliate_code=code).exists():
                code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            request.user.affiliate_code = code
            request.user.save()
        
        # Check if this is an AJAX request
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'referral_link': request.build_absolute_uri('/') + f'?ref={request.user.affiliate_code}',
                'affiliate_code': request.user.affiliate_code
            })
        else:
            messages.success(request, _('Referral link generated successfully!'))
            return redirect('affiliates:dashboard')

@login_required
def my_referral_links(request):
    """Show all referral links for the affiliate"""
    if request.user.role != 'AFFILIATE':
        messages.error(request, _('You are not registered as an affiliate.'))
        return redirect('home')
    
    # Generate affiliate code if not exists
    if not request.user.affiliate_code:
        request.user.affiliate_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        request.user.save()
    
    # Get all referrals
    referrals = Referral.objects.filter(affiliate=request.user).order_by('-created_at')
    
    # Generate different types of links
    base_url = request.build_absolute_uri('/')
    referral_links = [
        {
            'name': _('Homepage Link'),
            'code': request.user.affiliate_code,
            'url': f"{base_url}?ref={request.user.affiliate_code}",
            'clicks': 0,  # You can implement click tracking later
            'conversions': referrals.filter(has_made_purchase=True).count(),
        }
    ]
    
    context = {
        'referral_links': referral_links,
        'total_links': len(referral_links),
        'total_clicks': 0,
        'total_conversions': referrals.filter(has_made_purchase=True).count(),
    }
    
    return render(request, 'affiliates/referral_links.html', context)


@login_required
def referral_list(request):
    """List all referrals"""
    referrals = Referral.objects.filter(affiliate=request.user).order_by('-created_at')
    
    # Calculate commission for each referral
    total_commission = 0
    for referral in referrals:
        referral.commission_total = referral.get_total_commission()
        total_commission += referral.commission_total
    
    context = {
        'referrals': referrals,
        'total_referrals': referrals.count(),
        'converted': referrals.filter(has_made_purchase=True).count(),
        'conversion_rate': (referrals.filter(has_made_purchase=True).count() / referrals.count() * 100) if referrals.exists() else 0,
        'total_commission': total_commission,
    }
    
    return render(request, 'affiliates/referral_list.html', context)


@login_required
def referral_detail(request, referral_id):
    """Show details of a specific referral"""
    referral = get_object_or_404(Referral, id=referral_id, affiliate=request.user)
    
    context = {
        'referral': referral,
        'commissions': referral.commissions.all(),
    }
    
    return render(request, 'affiliates/referral_detail.html', context)


@login_required
def commission_list(request):
    """List all commissions"""
    commissions = Commission.objects.filter(affiliate=request.user).order_by('-created_at')
    
    # Calculate totals
    total = commissions.aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    pending = commissions.filter(status='pending').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    approved = commissions.filter(status='approved').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    paid = commissions.filter(status='paid').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    
    context = {
        'commissions': commissions,
        'total_commission': total,
        'pending_total': pending,
        'approved_total': approved,
        'paid_total': paid,
        'available': approved,
    }
    
    return render(request, 'affiliates/commission_list.html', context)


@login_required
def commission_detail(request, commission_id):
    """Show details of a specific commission"""
    commission = get_object_or_404(Commission, id=commission_id, affiliate=request.user)
    
    context = {
        'commission': commission,
    }
    
    return render(request, 'affiliates/commission_detail.html', context)


@login_required
def withdraw_funds(request):
    """Withdraw funds from affiliate earnings"""
    if request.method == 'POST':
        amount = Decimal(request.POST.get('amount', 0))
        payment_method = request.POST.get('payment_method')
        account_details = request.POST.get('account_details')
        
        # Check minimum withdrawal
        settings = AffiliateSettings.get_settings()
        if amount < settings.min_withdrawal_amount:
            messages.error(request, _(f'Minimum withdrawal amount is {settings.min_withdrawal_amount} KD'))
            return redirect('affiliates:withdraw_funds')
        
        # Check available balance
        available = Commission.objects.filter(
            affiliate=request.user,
            status='approved'
        ).aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
        
        if amount > available:
            messages.error(request, _('Insufficient balance'))
            return redirect('affiliates:withdraw_funds')
        
        # Create withdrawal request
        withdrawal = Withdrawal.objects.create(
            affiliate=request.user,
            amount=amount,
            payment_method=payment_method,
            account_details=account_details,
            status='pending'
        )
        
        messages.success(request, _('Withdrawal request submitted successfully'))
        return redirect('affiliates:withdrawal_list')
    
    # Calculate available balance
    available = Commission.objects.filter(
        affiliate=request.user,
        status='approved'
    ).aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    
    settings = AffiliateSettings.get_settings()
    
    context = {
        'available_balance': available,
        'min_withdrawal': settings.min_withdrawal_amount,
        'payment_methods': Withdrawal.PAYMENT_METHODS,
    }
    
    return render(request, 'affiliates/withdraw_funds.html', context)


@login_required
def withdrawal_list(request):
    """List all withdrawal requests"""
    withdrawals = Withdrawal.objects.filter(affiliate=request.user).order_by('-created_at')
    
    context = {
        'withdrawals': withdrawals,
    }
    
    return render(request, 'affiliates/withdrawal_list.html', context)


@login_required
def withdrawal_detail(request, withdrawal_id):
    """Show details of a specific withdrawal"""
    withdrawal = get_object_or_404(Withdrawal, id=withdrawal_id, affiliate=request.user)
    
    context = {
        'withdrawal': withdrawal,
    }
    
    return render(request, 'affiliates/withdrawal_detail.html', context)


@login_required
def affiliate_stats(request):
    """Affiliate statistics page"""
    from django.db.models.functions import TruncMonth
    
    # Monthly commissions
    monthly_data = Commission.objects.filter(
        affiliate=request.user
    ).annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        total=Sum('commission_amount'),
        count=Count('id')
    ).order_by('month')
    
    # Referral sources
    referral_sources = Referral.objects.filter(
        affiliate=request.user
    ).values('referral_code').annotate(
        count=Count('id'),
        converted=Count('id', filter=Q(has_made_purchase=True))
    )
    
    context = {
        'monthly_data': list(monthly_data),
        'referral_sources': referral_sources,
    }
    
    return render(request, 'affiliates/referral_stats.html', context)


# API endpoints
@login_required
def get_affiliate_stats(request):
    """Get affiliate stats as JSON"""
    total_referrals = Referral.objects.filter(affiliate=request.user).count()
    converted = Referral.objects.filter(affiliate=request.user, has_made_purchase=True).count()
    
    commissions = Commission.objects.filter(affiliate=request.user)
    total_commission = commissions.aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    pending = commissions.filter(status='pending').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    approved = commissions.filter(status='approved').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    paid = commissions.filter(status='paid').aggregate(Sum('commission_amount'))['commission_amount__sum'] or 0
    
    return JsonResponse({
        'total_referrals': total_referrals,
        'converted': converted,
        'conversion_rate': (converted / total_referrals * 100) if total_referrals > 0 else 0,
        'total_commission': float(total_commission),
        'pending': float(pending),
        'approved': float(approved),
        'paid': float(paid),
        'available': float(approved),
    })


@login_required
def get_commissions_json(request):
    """Get commissions as JSON for charts"""
    commissions = Commission.objects.filter(affiliate=request.user).order_by('-created_at')[:50]
    
    data = [{
        'date': c.created_at.strftime('%Y-%m-%d'),
        'amount': float(c.commission_amount),
        'status': c.status,
        'order': c.order.order_number if c.order else 'N/A',
    } for c in commissions]
    
    return JsonResponse({'data': data})

@login_required
def referral_stats(request):
    """Render the referral statistics page"""
    return render(request, 'affiliates/stats.html')

