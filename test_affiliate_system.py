#!/usr/bin/env python
"""
Affiliate System Test Script
Run this script to test if affiliate commissions are working correctly
"""

import os
import sys
import django
import random
import string
from decimal import Decimal
from datetime import datetime, timedelta

# Setup Django environment - এই লাইনগুলো আগে বসাতে হবে
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

# এখন Django ইম্পোর্ট করবেন
from django.contrib.auth import get_user_model
from affiliates.models import Referral, Commission, AffiliateSettings
from orders.models import Order, OrderItem
from products.models import Product, Category
from wallet.models import Wallet, Transaction

User = get_user_model()

print("=" * 60)
print("AFFILIATE SYSTEM TEST")
print("=" * 60)

# Step 1: Create or get affiliate settings
print("\n📋 Step 1: Checking Affiliate Settings...")
settings = AffiliateSettings.objects.first()
if not settings:
    settings = AffiliateSettings.objects.create(
        commission_rate=Decimal('10.00'),
        min_withdrawal_amount=Decimal('10.000'),
        cookie_duration=30,
        is_active=True
    )
    print("✅ Created new affiliate settings")
else:
    print(f"✅ Affiliate settings found: {settings.commission_rate}% commission")

# Step 2: Create test affiliate
print("\n📋 Step 2: Creating test affiliate...")
affiliate_email = f"affiliate_{random.randint(1000, 9999)}@test.com"
affiliate_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

affiliate, created = User.objects.get_or_create(
    email=affiliate_email,
    defaults={
        'first_name': 'Test',
        'last_name': 'Affiliate',
        'phone': '12345678',
        'role': 'AFFILIATE',
        'affiliate_code': affiliate_code,
        'is_active': True
    }
)

if created:
    print(f"✅ Created affiliate: {affiliate.email}")
    print(f"   Affiliate Code: {affiliate.affiliate_code}")
else:
    print(f"✅ Using existing affiliate: {affiliate.email}")
    print(f"   Affiliate Code: {affiliate.affiliate_code}")

# Step 3: Create test customer (referred)
print("\n📋 Step 3: Creating test customer (with referral)...")
customer_email = f"customer_{random.randint(1000, 9999)}@test.com"

customer, created = User.objects.get_or_create(
    email=customer_email,
    defaults={
        'first_name': 'Test',
        'last_name': 'Customer',
        'phone': '87654321',
        'role': 'CUSTOMER',
        'is_active': True
    }
)

if created:
    print(f"✅ Created customer: {customer.email}")
else:
    print(f"✅ Using existing customer: {customer.email}")

# Step 4: Create referral record
print("\n📋 Step 4: Creating referral record...")
referral, created = Referral.objects.get_or_create(
    affiliate=affiliate,
    referred_user=customer,
    defaults={
        'referral_code': affiliate.affiliate_code,
        'has_made_purchase': False
    }
)

if created:
    print(f"✅ Created referral: {affiliate.email} → {customer.email}")
else:
    print(f"✅ Using existing referral (status: {referral.has_made_purchase})")

# Step 5: Create test category and product
print("\n📋 Step 5: Creating test product...")
category, _ = Category.objects.get_or_create(
    name="Test Category",
    defaults={'slug': 'test-category', 'is_active': True}
)

product, created = Product.objects.get_or_create(
    name="Test Product",
    defaults={
        'vendor': affiliate,
        'category': category,
        'price': Decimal('25.000'),
        'stock': 100,
        'status': 'APPROVED',
        'is_active': True
    }
)

if created:
    print(f"✅ Created test product: {product.name} - {product.price} KD")
else:
    print(f"✅ Using existing product: {product.name}")

# Step 6: Create test order
print("\n📋 Step 6: Creating test order...")
import uuid

order = Order.objects.create(
    id=uuid.uuid4(),
    user=customer,
    order_number=f"TEST-{random.randint(10000, 99999)}",
    status='PENDING',
    payment_status='UNPAID',
    total=Decimal('25.000'),
    subtotal=Decimal('25.000'),
    shipping_cost=Decimal('2.500'),
    tax_amount=Decimal('0.000'),
    email=customer.email,
    phone=customer.phone,
    shipping_name=customer.get_full_name(),
    shipping_address="123 Test Street",
    shipping_city="Kuwait City",
    shipping_country="KW"
)

print(f"✅ Created test order: #{order.order_number}")
print(f"   Order Total: {order.total} KD")
print(f"   Initial Status: {order.status}")

# Step 7: Create order item
print("\n📋 Step 7: Creating order item...")
order_item = OrderItem.objects.create(
    order=order,
    product=product,
    vendor=affiliate,
    product_name=product.name,
    sku=product.sku,
    unit_price=product.price,
    quantity=1,
    total_price=product.price
)

print(f"✅ Created order item: {order_item.product_name} x {order_item.quantity}")

# Step 8: Update order status to DELIVERED
print("\n📋 Step 8: Updating order status to DELIVERED...")
order.status = 'DELIVERED'
order.payment_status = 'PAID'
order.save()
print(f"✅ Order status updated to: {order.status}")

# Step 9: Check if commission was created
print("\n📋 Step 9: Checking commission...")
commissions = Commission.objects.filter(
    affiliate=affiliate,
    order=order
)

if commissions.exists():
    commission = commissions.first()
    print(f"✅ Commission found!")
    print(f"   Amount: {commission.commission_amount} KD")
    print(f"   Rate: {commission.commission_rate}%")
    print(f"   Status: {commission.status}")
    
    # Calculate expected commission
    expected_commission = order.total * (settings.commission_rate / 100)
    print(f"   Expected commission: {expected_commission} KD")
    
    if commission.commission_amount == expected_commission:
        print("   ✅ Commission amount is CORRECT!")
    else:
        print(f"   ❌ Commission amount is WRONG! Expected {expected_commission}, got {commission.commission_amount}")
else:
    print("❌ No commission found! Signal may not be working.")

# Step 10: Check referral status
print("\n📋 Step 10: Checking referral status...")
referral.refresh_from_db()
if referral.has_made_purchase:
    print(f"✅ Referral marked as converted!")
    print(f"   First purchase date: {referral.first_purchase_date}")
else:
    print(f"❌ Referral not marked as converted! Signal may not be working.")

# Step 11: Check affiliate wallet
print("\n📋 Step 11: Checking affiliate wallet...")
wallet = Wallet.objects.filter(user=affiliate).first()
if not wallet:
    wallet = Wallet.objects.create(
        user=affiliate,
        balance=Decimal('0.000'),
        total_earned=Decimal('0.000'),
        total_withdrawn=Decimal('0.000')
    )
    print(f"✅ Created new wallet for affiliate")

print(f"💰 Wallet Balance: {wallet.balance} KD")
print(f"💰 Total Earned: {wallet.total_earned} KD")

# Step 12: Check transactions
print("\n📋 Step 12: Checking wallet transactions...")
transactions = Transaction.objects.filter(wallet=wallet).order_by('-created_at')
if transactions.exists():
    print(f"✅ Found {transactions.count()} transactions:")
    for t in transactions[:5]:
        print(f"   • {t.created_at.strftime('%Y-%m-%d %H:%M')} | {t.transaction_type} | {t.amount} KD | {t.status}")
else:
    print("❌ No transactions found!")

# Step 13: Summary
print("\n" + "=" * 60)
print("TEST SUMMARY")
print("=" * 60)
print(f"""
🔹 Affiliate: {affiliate.email}
🔹 Affiliate Code: {affiliate.affiliate_code}
🔹 Customer: {customer.email}
🔹 Order: #{order.order_number}
🔹 Order Total: {order.total} KD
🔹 Commission Rate: {settings.commission_rate}%
🔹 Expected Commission: {order.total * (settings.commission_rate / 100)} KD
🔹 Actual Commission: {commission.commission_amount if commissions.exists() else 0} KD
🔹 Referral Converted: {referral.has_made_purchase}
🔹 Wallet Balance: {wallet.balance} KD
""")

if commissions.exists() and referral.has_made_purchase and wallet.balance > 0:
    print("✅✅✅ SYSTEM WORKING PERFECTLY! ✅✅✅")
    print("\nYour affiliate system is correctly tracking referrals and commissions!")
else:
    print("❌❌❌ SYSTEM ISSUE DETECTED! ❌❌❌")
    print("\nPlease check your signals and middleware configuration.")

print("\nTest completed!")
