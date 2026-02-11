# affiliates/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib import messages
from django.db.models import Sum, Count
from django.utils import timezone
from datetime import timedelta
from .models import Referral, Commission, Withdrawal
from users.models import User

@login_required
def dashboard(request):
    """Affiliate dashboard"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to access affiliate dashboard.'))
        return redirect('home')
    
    # Get user referrals
    referrals = Referral.objects.filter(affiliate=request.user).order_by('-created_at')
    
    # Get commissions
    commissions = Commission.objects.filter(affiliate=request.user).order_by('-created_at')
    
    # Calculate statistics
    total_referrals = referrals.count()
    active_referrals = referrals.filter(referred_user__is_active=True).count()
    
    total_commission = commissions.aggregate(total=Sum('commission_amount'))['total'] or 0
    pending_commission = commissions.filter(status='pending').aggregate(total=Sum('commission_amount'))['total'] or 0
    paid_commission = commissions.filter(status='paid').aggregate(total=Sum('commission_amount'))['total'] or 0
    
    # Recent activity
    recent_referrals = referrals[:5]
    recent_commissions = commissions[:5]
    
    # Commission by month (last 6 months)
    six_months_ago = timezone.now() - timedelta(days=180)
    monthly_commissions = Commission.objects.filter(
        affiliate=request.user,
        created_at__gte=six_months_ago
    ).extra({
        'month': "EXTRACT(month FROM created_at)",
        'year': "EXTRACT(year FROM created_at)"
    }).values('month', 'year').annotate(
        total=Sum('commission_amount')
    ).order_by('-year', '-month')
    
    context = {
        'referrals': referrals,
        'commissions': commissions,
        'total_referrals': total_referrals,
        'active_referrals': active_referrals,
        'total_commission': total_commission,
        'pending_commission': pending_commission,
        'paid_commission': paid_commission,
        'recent_referrals': recent_referrals,
        'recent_commissions': recent_commissions,
        'monthly_commissions': monthly_commissions,
        'user': request.user,
    }
    
    return render(request, 'affiliates/dashboard.html', context)

@login_required
def referral_list(request):
    """List all referrals"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to access this page.'))
        return redirect('home')
    
    referrals = Referral.objects.filter(affiliate=request.user).order_by('-created_at')
    
    # Search filter
    search_query = request.GET.get('q')
    if search_query:
        referrals = referrals.filter(
            referred_user__email__icontains=search_query
        ) | referrals.filter(
            referred_user__first_name__icontains=search_query
        ) | referrals.filter(
            referred_user__last_name__icontains=search_query
        )
    
    # Status filter
    status_filter = request.GET.get('status')
    if status_filter:
        if status_filter == 'active':
            referrals = referrals.filter(referred_user__is_active=True)
        elif status_filter == 'inactive':
            referrals = referrals.filter(referred_user__is_active=False)
        elif status_filter == 'converted':
            referrals = referrals.filter(has_made_purchase=True)
    
    context = {
        'referrals': referrals,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    
    return render(request, 'affiliates/referral_list.html', context)

@login_required
def commission_list(request):
    """List all commissions"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to access this page.'))
        return redirect('home')
    
    commissions = Commission.objects.filter(affiliate=request.user).order_by('-created_at')
    
    # Status filter
    status_filter = request.GET.get('status')
    if status_filter:
        commissions = commissions.filter(status=status_filter)
    
    # Date filter
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        commissions = commissions.filter(created_at__date__gte=date_from)
    if date_to:
        commissions = commissions.filter(created_at__date__lte=date_to)
    
    # Calculate totals
    totals = commissions.aggregate(
        total_amount=Sum('commission_amount'),
        total_count=Count('id')
    )
    
    context = {
        'commissions': commissions,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'totals': totals,
    }
    
    return render(request, 'affiliates/commission_list.html', context)

@login_required
def withdraw_funds(request):
    """Withdraw commission funds"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to access this page.'))
        return redirect('home')
    
    # Get available balance (paid commissions)
    available_balance = Commission.objects.filter(
        affiliate=request.user,
        status='paid'
    ).aggregate(total=Sum('commission_amount'))['total'] or 0
    
    # Get pending withdrawals
    pending_withdrawals = Withdrawal.objects.filter(
        affiliate=request.user,
        status='pending'
    ).order_by('-created_at')
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        account_details = request.POST.get('account_details')
        
        try:
            amount = float(amount)
            
            # Validate amount
            if amount <= 0:
                messages.error(request, _('Amount must be greater than zero.'))
                return redirect('affiliates:withdraw_funds')
            
            if amount > available_balance:
                messages.error(request, _('Insufficient balance.'))
                return redirect('affiliates:withdraw_funds')
            
            if amount < 10:  # Minimum withdrawal amount
                messages.error(request, _('Minimum withdrawal amount is 10 KD.'))
                return redirect('affiliates:withdraw_funds')
            
            # Create withdrawal request
            withdrawal = Withdrawal.objects.create(
                affiliate=request.user,
                amount=amount,
                payment_method=payment_method,
                account_details=account_details,
                status='pending'
            )
            
            messages.success(request, _('Withdrawal request submitted successfully!'))
            messages.info(request, _('Your request will be processed within 3-5 business days.'))
            
            return redirect('affiliates:dashboard')
            
        except ValueError:
            messages.error(request, _('Invalid amount specified.'))
            return redirect('affiliates:withdraw_funds')
    
    context = {
        'available_balance': available_balance,
        'pending_withdrawals': pending_withdrawals,
    }
    
    return render(request, 'affiliates/withdraw_funds.html', context)

@login_required
def referral_stats(request):
    """Referral statistics"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to access this page.'))
        return redirect('home')
    
    # Time period filter
    period = request.GET.get('period', 'month')
    
    now = timezone.now()
    if period == 'week':
        start_date = now - timedelta(days=7)
    elif period == 'month':
        start_date = now - timedelta(days=30)
    elif period == 'quarter':
        start_date = now - timedelta(days=90)
    elif period == 'year':
        start_date = now - timedelta(days=365)
    else:
        start_date = now - timedelta(days=30)
    
    # Get referrals in period
    period_referrals = Referral.objects.filter(
        affiliate=request.user,
        created_at__gte=start_date
    )
    
    # Get conversions in period
    period_conversions = period_referrals.filter(has_made_purchase=True)
    
    # Get commissions in period
    period_commissions = Commission.objects.filter(
        affiliate=request.user,
        created_at__gte=start_date
    )
    
    # Calculate conversion rate
    total_referrals = period_referrals.count()
    conversions = period_conversions.count()
    conversion_rate = (conversions / total_referrals * 100) if total_referrals > 0 else 0
    
    # Commission summary
    commission_summary = period_commissions.aggregate(
        total=Sum('commission_amount'),
        count=Count('id')
    )
    
    context = {
        'period': period,
        'start_date': start_date,
        'total_referrals': total_referrals,
        'conversions': conversions,
        'conversion_rate': conversion_rate,
        'commission_total': commission_summary['total'] or 0,
        'commission_count': commission_summary['count'] or 0,
        'period_referrals': period_referrals[:10],  # Recent referrals
    }
    
    return render(request, 'affiliates/referral_stats.html', context)

@login_required
def generate_referral_link(request):
    """Generate and copy referral link"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to access this page.'))
        return redirect('home')
    
    referral_code = request.user.affiliate_code
    if not referral_code:
        messages.error(request, _('You need an affiliate code to generate referral links.'))
        return redirect('affiliates:dashboard')
    
    # Generate referral link
    base_url = request.build_absolute_uri('/')
    referral_link = f"{base_url}register/?ref={referral_code}"
    
    if request.method == 'POST':
        # Copy to clipboard functionality (handled by JavaScript)
        pass
    
    context = {
        'referral_code': referral_code,
        'referral_link': referral_link,
        'user': request.user,
    }
    
    return render(request, 'affiliates/generate_referral_link.html', context)
