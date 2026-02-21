# affiliates/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse

from .models import Referral, Commission, Withdrawal, AffiliateSettings
from wallet.models import Wallet
from orders.models import Order
from users.models import User


@login_required
def dashboard(request):
    """Affiliate dashboard"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to access affiliate dashboard.'))
        return redirect('home')

    # Get or create wallet
    wallet, created = Wallet.objects.get_or_create(user=request.user)

    # Get affiliate settings
    settings = AffiliateSettings.get_settings()

    # Get user referrals
    referrals = Referral.objects.filter(affiliate=request.user).order_by('-created_at')

    # Get commissions
    commissions = Commission.objects.filter(affiliate=request.user).order_by('-created_at')

    # Calculate statistics
    total_referrals = referrals.count()
    active_referrals = referrals.filter(referred_user__is_active=True).count()
    converted_referrals = referrals.filter(has_made_purchase=True).count()

    total_commission = commissions.aggregate(total=Sum('commission_amount'))['total'] or 0
    pending_commission = commissions.filter(status='pending').aggregate(total=Sum('commission_amount'))['total'] or 0
    earned_commission = commissions.filter(status='earned').aggregate(total=Sum('commission_amount'))['total'] or 0
    paid_commission = commissions.filter(status='paid').aggregate(total=Sum('commission_amount'))['total'] or 0

    # Recent activity
    recent_referrals = referrals[:5]
    recent_commissions = commissions[:5]

    # ✅ FIXED: Commission by month (last 6 months) - SQLite compatible
    six_months_ago = timezone.now() - timedelta(days=180)
    
    # Get commissions in the last 6 months and group manually
    recent_commissions_data = Commission.objects.filter(
        affiliate=request.user,
        created_at__gte=six_months_ago
    ).order_by('-created_at')
    
    # Manually group by month
    monthly_data = {}
    for commission in recent_commissions_data:
        month_key = commission.created_at.strftime('%Y-%m')
        if month_key in monthly_data:
            monthly_data[month_key] += commission.commission_amount
        else:
            monthly_data[month_key] = commission.commission_amount
    
    # Convert to list of dictionaries for template
    monthly_commissions = []
    for month_key, total in monthly_data.items():
        year, month = month_key.split('-')
        monthly_commissions.append({
            'year': year,
            'month': month,
            'total': total
        })
    
    # Sort by year and month (descending)
    monthly_commissions.sort(key=lambda x: (x['year'], x['month']), reverse=True)

    context = {
        'wallet': wallet,
        'settings': settings,
        'referrals': referrals,
        'commissions': commissions,
        'total_referrals': total_referrals,
        'active_referrals': active_referrals,
        'converted_referrals': converted_referrals,
        'total_commission': total_commission,
        'pending_commission': pending_commission,
        'earned_commission': earned_commission,
        'paid_commission': paid_commission,
        'recent_referrals': recent_referrals,
        'recent_commissions': recent_commissions,
        'monthly_commissions': monthly_commissions,
        'user': request.user,
    }

    return render(request, 'affiliates/dashboard.html', context)

@login_required
def referral_list(request):
    """List all referrals for the affiliate"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to view referrals.'))
        return redirect('dashboard')

    referrals = Referral.objects.filter(affiliate=request.user).order_by('-created_at')

    # Search filter
    search_query = request.GET.get('q')
    if search_query:
        referrals = referrals.filter(
            Q(referred_user__email__icontains=search_query) |
            Q(referred_user__first_name__icontains=search_query) |
            Q(referred_user__last_name__icontains=search_query)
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
def referral_detail(request, referral_id):
    """View details of a specific referral"""
    if not request.user.is_affiliate:
        return redirect('home')
    
    referral = get_object_or_404(Referral, id=referral_id, affiliate=request.user)
    
    context = {
        'referral': referral,
    }
    return render(request, 'affiliates/referral_detail.html', context)


@login_required
def commission_list(request):
    """List all commissions for the affiliate"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to view commissions.'))
        return redirect('dashboard')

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
def commission_detail(request, commission_id):
    """View details of a specific commission"""
    if not request.user.is_affiliate:
        return redirect('home')
    
    commission = get_object_or_404(Commission, id=commission_id, affiliate=request.user)
    
    return render(request, 'affiliates/commission_detail.html', {'commission': commission})


@login_required
def withdraw_funds(request):
    """Request a withdrawal from affiliate earnings"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to make withdrawal requests.'))
        return redirect('home')

    # Get wallet
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    
    # Get affiliate settings
    settings = AffiliateSettings.get_settings()

    # Get available balance (earned commissions)
    available_balance = Commission.objects.filter(
        affiliate=request.user,
        status='earned'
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

            if amount < float(settings.min_withdrawal_amount):
                messages.error(request, _(f'Minimum withdrawal amount is KD {settings.min_withdrawal_amount}'))
                return redirect('affiliates:withdraw_funds')

            # Create withdrawal request
            withdrawal = Withdrawal.objects.create(
                affiliate=request.user,
                amount=amount,
                requested_amount=amount,
                payment_method=payment_method,
                account_details=account_details,
                status='pending'
            )

            # Update wallet pending balance
            wallet.pending_balance += amount
            wallet.save()

            messages.success(request, _('Withdrawal request submitted successfully!'))
            messages.info(request, _('Your request will be processed within 3-5 business days.'))

            return redirect('affiliates:withdrawal_list')

        except ValueError:
            messages.error(request, _('Invalid amount specified.'))
            return redirect('affiliates:withdraw_funds')

    context = {
        'wallet': wallet,
        'available_balance': available_balance,
        'pending_withdrawals': pending_withdrawals,
        'min_withdrawal': settings.min_withdrawal_amount,
    }

    return render(request, 'affiliates/withdraw_funds.html', context)


@login_required
def withdrawal_list(request):
    """List all withdrawal requests"""
    if not request.user.is_affiliate:
        messages.error(request, _('You are not authorized to view withdrawals.'))
        return redirect('dashboard')

    withdrawals = Withdrawal.objects.filter(affiliate=request.user).order_by('-created_at')

    # Status filter
    status_filter = request.GET.get('status')
    if status_filter:
        withdrawals = withdrawals.filter(status=status_filter)

    context = {
        'withdrawals': withdrawals,
        'status_filter': status_filter,
    }
    return render(request, 'affiliates/withdrawal_list.html', context)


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
    """Generate and show referral link"""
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

    context = {
        'referral_code': referral_code,
        'referral_link': referral_link,
        'user': request.user,
    }

    return render(request, 'affiliates/generate_referral_link.html', context)
