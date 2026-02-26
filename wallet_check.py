from wallet.models import Wallet, Transaction
from orders.models import Order, OrderItem
from users.models import User
from django.db.models import Sum
from decimal import Decimal
from django.utils import timezone

print("=" * 60)
print("VENDOR WALLET VERIFICATION SYSTEM")
print("=" * 60)

# 1. Specify vendor email
vendor_email = "foodplaas@gmail.com"
try:
    vendor = User.objects.get(email=vendor_email, role='VENDOR')
except User.DoesNotExist:
    print(f"Vendor not found: {vendor_email}")
    print("\nAll vendors in system:")
    for v in User.objects.filter(role='VENDOR'):
        print(f"  - {v.email} | {v.company_name or 'No company'}")
    exit()

print(f"\n📌 Vendor: {vendor.email} | {vendor.company_name or 'No company'}")

# 2. Check vendor's wallet
wallet = Wallet.objects.filter(user=vendor).first()
if wallet:
    print(f"💰 Wallet Balance: {wallet.balance} KD")
    # Check if these attributes exist
    if hasattr(wallet, 'pending_balance'):
        print(f"⏳ Pending Balance: {wallet.pending_balance} KD")
    if hasattr(wallet, 'total_earned'):
        print(f"🏦 Total Earned: {wallet.total_earned} KD")
else:
    print("⚠️ No wallet found! Creating one...")
    wallet = Wallet.objects.create(user=vendor, balance=0)
    print("✅ Wallet created")

# 3. Check all order items for this vendor
order_items = OrderItem.objects.filter(vendor=vendor).select_related('order')

print(f"\n📦 Total Order Items: {order_items.count()}")

# 4. Group by order status
pending_items = order_items.filter(order__status__in=['PENDING', 'PROCESSING', 'SHIPPED'])
completed_items = order_items.filter(order__status='DELIVERED')
cancelled_items = order_items.filter(order__status='CANCELLED')

print(f"⏳ Pending Items: {pending_items.count()}")
print(f"✅ Delivered Items: {completed_items.count()}")
print(f"❌ Cancelled Items: {cancelled_items.count()}")

# 5. Calculate total from delivered orders
total_delivered = completed_items.aggregate(Sum('total_price'))['total_price__sum'] or 0
print(f"\n💰 Total from Delivered Orders: {total_delivered} KD")

# 6. List all delivered orders
print("\n📋 Delivered Order Details:")
print("-" * 50)
if completed_items.exists():
    for item in completed_items:
        print(f"Order #{item.order.order_number} | {item.product_name} | {item.quantity} x {item.unit_price} = {item.total_price} KD")
else:
    print("No delivered orders found")

# 7. Check transactions if wallet exists
if wallet:
    # Check Transaction model fields first
    print("\n🔍 Transaction Model Fields:")
    print("-" * 30)
    transaction_fields = [f.name for f in Transaction._meta.get_fields()]
    print(f"Available fields: {', '.join(transaction_fields)}")
    
    # Try different possible field names for order relation
    transactions = Transaction.objects.filter(wallet=wallet).order_by('-created_at')[:20]
    
    print(f"\n📊 Last {transactions.count()} Transactions:")
    print("-" * 50)
    if transactions.exists():
        for t in transactions:
            # Try to get order info if available
            order_info = ""
            if hasattr(t, 'order') and t.order:
                order_info = f" | Order: {t.order.order_number}"
            elif hasattr(t, 'order_item') and t.order_item:
                order_info = f" | Item: {t.order_item.product_name}"
            elif hasattr(t, 'reference_id') and t.reference_id:
                order_info = f" | Ref: {t.reference_id}"
                
            print(f"{t.created_at.strftime('%Y-%m-%d %H:%M')} | {t.transaction_type} | {t.amount} KD | {t.status} {order_info}")
    else:
        print("No transactions found")

# 8. Verification
print("\n" + "=" * 60)
print("VERIFICATION RESULT:")
print("=" * 60)

if wallet:
    if wallet.balance == total_delivered:
        print("✅ Wallet balance matches delivered orders!")
    else:
        print("❌ Wallet balance MISMATCH!")
        print(f"   Wallet: {wallet.balance} KD")
        print(f"   Should be: {total_delivered} KD")
        print(f"   Difference: {total_delivered - wallet.balance} KD")

# 9. Calculate platform commission (if applicable)
platform_commission = total_delivered * Decimal('0.10')  # 10% platform fee
vendor_payout = total_delivered * Decimal('0.90')  # 90% to vendor

print(f"\n💼 Platform Commission (10%): {platform_commission} KD")
print(f"👨‍🍳 Vendor Payout (90%): {vendor_payout} KD")

# 10. Fix: Create missing transactions for delivered orders
print("\n" + "=" * 60)
print("FIXING MISSING TRANSACTIONS")
print("=" * 60)

if completed_items.exists():
    created_count = 0
    for item in completed_items:
        # Check if transaction already exists for this order item
        existing = Transaction.objects.filter(
            wallet=wallet,
            amount=item.total_price,
            transaction_type='CREDIT',
            status='COMPLETED'
        ).first()
        
        if not existing:
            # Create transaction
            transaction = Transaction.objects.create(
                wallet=wallet,
                amount=item.total_price,
                transaction_type='CREDIT',
                status='COMPLETED',
                description=f"Payment for order #{item.order.order_number} - {item.product_name}",
                created_at=item.order.delivered_at or timezone.now()
            )
            created_count += 1
            print(f"✅ Created transaction for Order #{item.order.order_number} | {item.product_name} | {item.total_price} KD")
    
    # Update wallet balance
    if created_count > 0:
        wallet.balance += total_delivered
        wallet.save()
        print(f"\n💰 Updated wallet balance to: {wallet.balance} KD")
else:
    print("No delivered orders to fix")

print("\n" + "=" * 60)
print("VERIFICATION COMPLETE")
print("=" * 60)
