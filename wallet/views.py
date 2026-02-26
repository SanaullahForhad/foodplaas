# wallet/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.utils.translation import gettext as _
from django.db.models import Q, Sum
from django.utils import timezone
from django.http import JsonResponse
from decimal import Decimal
import uuid
from .models import Wallet, Transaction, WithdrawalRequest, CommissionPayment


@login_required
def wallet_detail(request):
    """View wallet details and transaction history"""
    wallet, created = Wallet.objects.get_or_create(user=request.user)
    transactions = wallet.get_transactions(limit=20)
    
    context = {
        'wallet': wallet,
        'transactions': transactions,
        'balance': wallet.balance,
        'total_earned': wallet.total_earned,
        'total_withdrawn': wallet.total_withdrawn,
    }
    return render(request, 'wallet/detail.html', context)


@login_required
def transaction_history(request):
    """View transaction history with filters"""
    wallet = get_object_or_404(Wallet, user=request.user)
    transactions = wallet.transactions.all()
    
    # Filter by type
    transaction_type = request.GET.get('type')
    if transaction_type:
        transactions = transactions.filter(transaction_type=transaction_type)
    
    # Filter by date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if date_from:
        transactions = transactions.filter(created_at__date__gte=date_from)
    if date_to:
        transactions = transactions.filter(created_at__date__lte=date_to)
    
    context = {
        'wallet': wallet,
        'transactions': transactions.order_by('-created_at'),
        'transaction_types': Transaction.TRANSACTION_TYPES,
        'filter_type': transaction_type,
        'date_from': date_from,
        'date_to': date_to,
    }
    return render(request, 'wallet/transactions.html', context)

@login_required
def transaction_detail(request, transaction_id):
    """View single transaction details"""
    transaction = get_object_or_404(Transaction, id=transaction_id, wallet__user=request.user)
    
    context = {
        'transaction': transaction,
    }
    return render(request, 'wallet/transaction_detail.html', context)

@login_required
def withdraw(request):
    """Create withdrawal request"""
    wallet = get_object_or_404(Wallet, user=request.user)

    if request.method == 'POST':
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        account_details = request.POST.get('account_details')

        try:
            from decimal import Decimal
            amount = Decimal(amount)

            # Validation
            if amount < Decimal('1.000'):
                messages.error(request, _('Minimum withdrawal amount is 1.000 KD'))
                return redirect('wallet:withdraw')

            if amount > wallet.balance:
                messages.error(request, _('Insufficient balance'))
                return redirect('wallet:withdraw')

            # Create withdrawal request
            from .models import WithdrawalRequest
            withdrawal = WithdrawalRequest.objects.create(
                wallet=wallet,
                amount=amount,
                payment_method=payment_method,
                account_details=account_details,
                status='pending'
            )

            # Update wallet balances
            wallet.balance -= amount
            wallet.pending_balance += amount
            wallet.save()

            messages.success(request, _('Withdrawal request submitted successfully!'))
            return redirect('wallet:wallet_detail')

        except Exception as e:
            messages.error(request, _('Error processing withdrawal request'))
            print(f"Withdrawal error: {e}")

    # PAYMENT_METHODS ঠিক করে দিন
    payment_methods = [
        ('bank_transfer', _('🏦 Bank Transfer')),
        ('knet', _('💳 KNET')),
        ('vodafone_cash', _('📱 Vodafone Cash')),
        ('zain_cash', _('📱 Zain Cash')),
        ('ooredoo_money', _('📱 Ooredoo Money')),
    ]

    context = {
        'wallet': wallet,
        'min_amount': '1.000',
        'payment_methods': payment_methods,
    }
    return render(request, 'wallet/withdraw.html', context)

@login_required
def withdrawal_list(request):
    """View user's withdrawal requests"""
    wallet = get_object_or_404(Wallet, user=request.user)
    withdrawals = wallet.withdrawal_requests.all().order_by('-created_at')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        withdrawals = withdrawals.filter(status=status)
    
    context = {
        'wallet': wallet,
        'withdrawals': withdrawals,
        'status_filter': status,
    }
    return render(request, 'wallet/withdrawal_list.html', context)


@login_required
def withdrawal_detail(request, request_id):
    """View withdrawal request details"""
    withdrawal = get_object_or_404(WithdrawalRequest, id=request_id, wallet__user=request.user)
    
    context = {
        'withdrawal': withdrawal,
    }
    return render(request, 'wallet/withdrawal_detail.html', context)


@login_required
def cancel_withdrawal(request, request_id):
    """Cancel a pending withdrawal request"""
    withdrawal = get_object_or_404(WithdrawalRequest, id=request_id, wallet__user=request.user)
    
    if request.method == 'POST':
        if withdrawal.can_cancel():
            withdrawal.cancel()
            messages.success(request, _('Withdrawal request cancelled successfully.'))
        else:
            messages.error(request, _('This withdrawal request cannot be cancelled.'))
    
    return redirect('wallet:withdrawal_list')


@login_required
def deposit_funds(request):
    """Deposit funds to wallet"""
    wallet = get_object_or_404(Wallet, user=request.user)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        
        if not amount or not payment_method:
            messages.error(request, _('Please provide amount and payment method.'))
            return redirect('wallet:deposit_funds')
        
        try:
            amount = Decimal(amount)
            if amount <= 0:
                messages.error(request, _('Amount must be positive.'))
                return redirect('wallet:deposit_funds')
            
            # Here you would integrate with payment gateway
            # For now, we'll just simulate a deposit
            transaction = Transaction.objects.create(
                wallet=wallet,
                amount=amount,
                transaction_type='deposit',
                description=f"Deposit via {payment_method}",
                status='pending',
                reference_id=f"DEP{timezone.now().timestamp()}"
            )
            
            # Redirect to payment gateway or confirmation
            messages.success(request, _('Deposit initiated. Please complete payment.'))
            return redirect('wallet:transaction_list')
            
        except Exception as e:
            messages.error(request, _('Error: ') + str(e))
            return redirect('wallet:deposit_funds')
    
    context = {
        'wallet': wallet,
    }
    return render(request, 'wallet/deposit.html', context)


@login_required
def deposit_callback(request):
    """Callback from payment gateway"""
    # This would handle payment gateway callback
    # For now, just redirect to wallet
    messages.success(request, _('Deposit completed successfully.'))
    return redirect('wallet:wallet_detail')


@login_required
def commission_list(request):
    """View commission payments"""
    if not request.user.is_affiliate and not request.user.is_staff:
        messages.error(request, _('Access denied.'))
        return redirect('home')
    
    commissions = CommissionPayment.objects.filter(affiliate=request.user).order_by('-created_at')
    
    context = {
        'commissions': commissions,
        'total_commission': commissions.aggregate(total=Sum('amount'))['total'] or 0,
    }
    return render(request, 'wallet/commission_list.html', context)


@login_required
def get_balance(request):
    """API endpoint to get current balance"""
    try:
        wallet = Wallet.objects.get(user=request.user)
        return JsonResponse({
            'success': True,
            'balance': float(wallet.balance),
            'formatted_balance': f"{wallet.balance:.3f} KD"
        })
    except Wallet.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Wallet not found'
        }, status=404)


@login_required
def get_transactions_json(request):
    """API endpoint to get recent transactions"""
    try:
        wallet = Wallet.objects.get(user=request.user)
        transactions = wallet.get_transactions(limit=10)
        
        data = []
        for t in transactions:
            data.append({
                'id': str(t.id),
                'type': t.get_transaction_type_display(),
                'amount': float(t.amount),
                'formatted_amount': f"{t.amount:.3f} KD",
                'status': t.status,
                'description': t.description,
                'created_at': t.created_at.isoformat(),
            })
        
        return JsonResponse({
            'success': True,
            'transactions': data
        })
    except Wallet.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Wallet not found'
        }, status=404)


# ============ Admin Views ============

@staff_member_required
def admin_withdrawal_list(request):
    """Admin view to manage withdrawal requests"""
    withdrawals = WithdrawalRequest.objects.all().select_related('wallet__user').order_by('-created_at')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        withdrawals = withdrawals.filter(status=status)
    
    context = {
        'withdrawals': withdrawals,
        'status_choices': WithdrawalRequest.STATUS_CHOICES,
        'current_status': status,
    }
    return render(request, 'wallet/admin/withdrawal_list.html', context)


@staff_member_required
def process_withdrawal(request, request_id):
    """Process a withdrawal request"""
    withdrawal = get_object_or_404(WithdrawalRequest, id=request_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'approve':
            try:
                withdrawal.approve(admin_user=request.user)
                messages.success(request, _('Withdrawal request approved.'))
            except Exception as e:
                messages.error(request, str(e))
        
        elif action == 'reject':
            reason = request.POST.get('rejection_reason', '')
            withdrawal.reject(reason)
            messages.success(request, _('Withdrawal request rejected.'))
        
        elif action == 'complete':
            transaction_id = request.POST.get('transaction_id', '')
            withdrawal.complete(transaction_id)
            messages.success(request, _('Withdrawal marked as completed.'))
        
        elif action == 'process':
            withdrawal.process()
            messages.success(request, _('Withdrawal marked as processing.'))
        
        return redirect('wallet:admin_withdrawal_list')
    
    context = {
        'withdrawal': withdrawal,
    }
    return render(request, 'wallet/admin/process_withdrawal.html', context)


@staff_member_required
def approve_withdrawal(request, request_id):
    """Approve withdrawal request (alternative endpoint)"""
    withdrawal = get_object_or_404(WithdrawalRequest, id=request_id)
    
    try:
        withdrawal.approve(admin_user=request.user)
        messages.success(request, _('Withdrawal request approved.'))
    except Exception as e:
        messages.error(request, str(e))
    
    return redirect('wallet:admin_withdrawal_list')


@staff_member_required
def reject_withdrawal(request, request_id):
    """Reject withdrawal request"""
    withdrawal = get_object_or_404(WithdrawalRequest, id=request_id)
    
    if request.method == 'POST':
        reason = request.POST.get('reason', '')
        withdrawal.reject(reason)
        messages.success(request, _('Withdrawal request rejected.'))
    
    return redirect('wallet:admin_withdrawal_list')


@staff_member_required
def admin_payout_list(request):
    """Admin view for pending payouts"""
    pending_withdrawals = WithdrawalRequest.objects.filter(
        status__in=['approved', 'processing']
    ).select_related('wallet__user').order_by('-created_at')
    
    context = {
        'pending_withdrawals': pending_withdrawals,
        'total_amount': pending_withdrawals.aggregate(total=Sum('amount'))['total'] or 0,
    }
    return render(request, 'wallet/admin/payout_list.html', context)


@staff_member_required
def process_payouts(request):
    """Process multiple payouts at once"""
    if request.method == 'POST':
        withdrawal_ids = request.POST.getlist('withdrawal_ids')
        
        if not withdrawal_ids:
            messages.warning(request, _('No withdrawals selected.'))
            return redirect('wallet:admin_payout_list')
        
        withdrawals = WithdrawalRequest.objects.filter(id__in=withdrawal_ids, status='approved')
        success_count = 0
        
        for withdrawal in withdrawals:
            try:
                withdrawal.process()
                success_count += 1
            except:
                continue
        
        messages.success(request, _(f'{success_count} withdrawal requests marked as processing.'))
    
    return redirect('wallet:admin_payout_list')
