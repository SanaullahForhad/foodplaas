from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from .models import Wallet, Transaction, WithdrawalRequest

@login_required
def wallet_dashboard(request):
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    recent_transactions = Transaction.objects.filter(wallet=wallet)[:10]
    
    context = {
        'wallet': wallet,
        'recent_transactions': recent_transactions,
    }
    return render(request, 'wallet/dashboard.html', context)

@login_required
def transaction_list(request):
    wallet = Wallet.objects.get(user=request.user)
    transactions = Transaction.objects.filter(wallet=wallet).order_by('-created_at')
    
    context = {
        'transactions': transactions,
    }
    return render(request, 'wallet/transactions.html', context)

@login_required
def withdraw_request(request):
    wallet = Wallet.objects.get(user=request.user)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        payment_details = request.POST.get('payment_details')
        
        if wallet.can_withdraw and float(amount) <= wallet.available_balance:
            WithdrawalRequest.objects.create(
                wallet=wallet,
                amount=amount,
                requested_amount=amount,
                payment_method=payment_method,
                payment_details=payment_details,
                status='PENDING'
            )
    
    context = {
        'wallet': wallet,
    }
    return render(request, 'wallet/withdraw.html', context)

@login_required
def withdrawal_list(request):
    wallet = Wallet.objects.get(user=request.user)
    withdrawals = WithdrawalRequest.objects.filter(wallet=wallet)
    
    context = {
        'withdrawals': withdrawals,
    }
    return render(request, 'wallet/withdrawals.html', context)
