# wallet/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext as _
from django.contrib import messages
from django.db.models import Sum
from .models import Wallet, Transaction
from datetime import datetime, timedelta

@login_required
def wallet_detail(request):
    """Wallet detail view"""
    # Get or create wallet for user
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    
    # Get transactions
    transactions = Transaction.objects.filter(wallet=wallet).order_by('-created_at')[:10]
    
    # Get statistics
    today = datetime.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    weekly_income = Transaction.objects.filter(
        wallet=wallet,
        transaction_type='credit',
        created_at__date__gte=week_ago
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    monthly_income = Transaction.objects.filter(
        wallet=wallet,
        transaction_type='credit',
        created_at__date__gte=month_ago
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    context = {
        'wallet': wallet,
        'transactions': transactions,
        'weekly_income': weekly_income,
        'monthly_income': monthly_income,
        'today': today,
    }
    
    return render(request, 'wallet/dashboard.html', context)

@login_required
def transaction_list(request):
    """Transaction history"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    
    # Filter transactions
    transactions = Transaction.objects.filter(wallet=wallet)
    
    # Filter by type
    transaction_type = request.GET.get('type')
    if transaction_type in ['credit', 'debit']:
        transactions = transactions.filter(transaction_type=transaction_type)
    
    # Filter by date
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        transactions = transactions.filter(created_at__date__gte=date_from)
    if date_to:
        transactions = transactions.filter(created_at__date__lte=date_to)
    
    # Order by date
    transactions = transactions.order_by('-created_at')
    
    # Pagination (simple version)
    page = int(request.GET.get('page', 1))
    per_page = 20
    start = (page - 1) * per_page
    end = start + per_page
    paginated_transactions = transactions[start:end]
    
    context = {
        'transactions': paginated_transactions,
        'total_transactions': transactions.count(),
        'page': page,
        'transaction_type': transaction_type,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'wallet/transactions.html', context)

@login_required
def withdraw_request(request):
    """Withdraw funds from wallet"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        account_details = request.POST.get('account_details')
        
        try:
            amount = float(amount)
            
            # Validate amount
            if amount <= 0:
                messages.error(request, _('Amount must be greater than zero.'))
                return redirect('wallet:withdraw_request')
            
            if amount > wallet.balance:
                messages.error(request, _('Insufficient balance.'))
                return redirect('wallet:withdraw_request')
            
            if amount < 10:  # Minimum withdrawal
                messages.error(request, _('Minimum withdrawal amount is 10 KD.'))
                return redirect('wallet:withdraw_request')
            
            # Create withdrawal transaction
            transaction = Transaction.objects.create(
                wallet=wallet,
                amount=amount,
                transaction_type='debit',
                transaction_method=payment_method,
                description=_('Withdrawal request'),
                status='pending'
            )
            
            # Update wallet balance
            wallet.balance -= amount
            wallet.save()
            
            messages.success(request, _('Withdrawal request submitted successfully!'))
            messages.info(request, _('Your request will be processed within 3-5 business days.'))
            
            return redirect('wallet:wallet_detail')
            
        except ValueError:
            messages.error(request, _('Invalid amount specified.'))
            return redirect('wallet:withdraw_request')
    
    context = {
        'wallet': wallet,
        'min_withdrawal': 10.000,
    }
    
    return render(request, 'wallet/withdraw.html', context)

@login_required
def deposit_funds(request):
    """Deposit funds to wallet"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        
        try:
            amount = float(amount)
            
            # Validate amount
            if amount <= 0:
                messages.error(request, _('Amount must be greater than zero.'))
                return redirect('wallet:deposit_funds')
            
            if amount < 5:  # Minimum deposit
                messages.error(request, _('Minimum deposit amount is 5 KD.'))
                return redirect('wallet:deposit_funds')
            
            # Create deposit transaction
            transaction = Transaction.objects.create(
                wallet=wallet,
                amount=amount,
                transaction_type='credit',
                transaction_method=payment_method,
                description=_('Deposit'),
                status='pending'  # Will be approved when payment is confirmed
            )
            
            messages.success(request, _('Deposit request created!'))
            messages.info(request, _('Please complete the payment to add funds to your wallet.'))
            
            # Here you would typically redirect to payment gateway
            # For now, we'll just show a message
            
            return redirect('wallet:wallet_detail')
            
        except ValueError:
            messages.error(request, _('Invalid amount specified.'))
            return redirect('wallet:deposit_funds')
    
    context = {
        'wallet': wallet,
        'min_deposit': 5.000,
    }
    
    return render(request, 'wallet/deposit.html', context)

@login_required
def wallet_settings(request):
    """Wallet settings"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # Update wallet settings
        auto_withdraw = request.POST.get('auto_withdraw') == 'on'
        withdraw_threshold = request.POST.get('withdraw_threshold', 100)
        default_payment_method = request.POST.get('default_payment_method')
        
        try:
            withdraw_threshold = float(withdraw_threshold)
            
            wallet.auto_withdraw = auto_withdraw
            wallet.withdraw_threshold = withdraw_threshold
            wallet.default_payment_method = default_payment_method
            wallet.save()
            
            messages.success(request, _('Wallet settings updated successfully!'))
            
        except ValueError:
            messages.error(request, _('Invalid threshold amount.'))
    
    context = {
        'wallet': wallet,
    }
    
    return render(request, 'wallet/settings.html', context)
