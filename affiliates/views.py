from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from .models import Referral, Commission, AffiliateWithdrawal
from wallet.models import Wallet

@login_required
def affiliate_dashboard(request):
    if not request.user.is_affiliate:
        return redirect('dashboard')
    
    wallet = Wallet.objects.get(user=request.user)
    referrals = Referral.objects.filter(affiliate=request.user)
    commissions = Commission.objects.filter(affiliate=request.user)
    
    total_commission = sum(c.commission_amount for c in commissions if c.status == 'EARNED')
    
    context = {
        'wallet': wallet,
        'referrals': referrals,
        'commissions': commissions,
        'total_commission': total_commission,
    }
    return render(request, 'affiliates/dashboard.html', context)

@login_required
def referral_list(request):
    if not request.user.is_affiliate:
        return redirect('dashboard')
    
    referrals = Referral.objects.filter(affiliate=request.user)
    context = {
        'referrals': referrals,
    }
    return render(request, 'affiliates/referrals.html', context)

@login_required
def commission_list(request):
    if not request.user.is_affiliate:
        return redirect('dashboard')
    
    commissions = Commission.objects.filter(affiliate=request.user)
    context = {
        'commissions': commissions,
    }
    return render(request, 'affiliates/commissions.html', context)

@login_required
def withdraw_request(request):
    if not request.user.is_affiliate:
        return redirect('dashboard')
    
    wallet = Wallet.objects.get(user=request.user)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        payment_details = request.POST.get('payment_details')
        
        if wallet.can_withdraw and float(amount) <= wallet.available_balance:
            AffiliateWithdrawal.objects.create(
                affiliate=request.user,
                amount=amount,
                requested_amount=amount,
                payment_method=payment_method,
                payment_details=payment_details,
                status='PENDING'
            )
    
    context = {
        'wallet': wallet,
    }
    return render(request, 'affiliates/withdraw.html', context)

@login_required
def withdrawal_list(request):
    if not request.user.is_affiliate:
        return redirect('dashboard')
    
    withdrawals = AffiliateWithdrawal.objects.filter(affiliate=request.user)
    context = {
        'withdrawals': withdrawals,
    }
    return render(request, 'affiliates/withdrawals.html', context)
