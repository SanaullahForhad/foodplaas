#!/usr/bin/env python
import os
import django
import random
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth import get_user_model
from products.models import Category, Product, ProductImage
from affiliates.models import AffiliateSettings
from wallet.models import Wallet

User = get_user_model()

def create_sample_data():
    print("Creating sample data...")
    
    # Create sample vendor
    vendor, created = User.objects.get_or_create(
        email='vendor@example.com',
        defaults={
            'first_name': 'John',
            'last_name': 'Vendor',
            'phone': '+965 1111 1111',
            'role': User.Role.VENDOR,
            'company_name': 'Fresh Foods Co.',
            'is_verified': True,
            'is_active': True,
        }
    )
    if created:
        vendor.set_password('vendor123')
        vendor.save()
        print(f"Created vendor: {vendor.email}")
    
    # Create sample customer
    customer, created = User.objects.get_or_create(
        email='customer@example.com',
        defaults={
            'first_name': 'Ali',
            'last_name': 'Customer',
            'phone': '+965 2222 2222',
            'role': User.Role.CUSTOMER,
            'is_verified': True,
            'is_active': True,
        }
    )
    if created:
        customer.set_password('customer123')
        customer.save()
        print(f"Created customer: {customer.email}")
    
    # Create sample affiliate
    affiliate, created = User.objects.get_or_create(
        email='affiliate@example.com',
        defaults={
            'first_name': 'Sarah',
            'last_name': 'Affiliate',
            'phone': '+965 3333 3333',
            'role': User.Role.AFFILIATE,
            'affiliate_code': 'AFF123',
            'is_verified': True,
            'is_active': True,
        }
    )
    if created:
        affiliate.set_password('affiliate123')
        affiliate.save()
        print(f"Created affiliate: {affiliate.email}")
    
    # Get or create categories
    categories_data = [
        ('grocery', 'Grocery', 'Rice, Pasta, Oil, Spices'),
        ('vegetables', 'Vegetables', 'Fresh Vegetables'),
        ('fruits', 'Fruits', 'Fresh Fruits'),
        ('dry-fruits', 'Dry Fruits', 'Nuts, Dates, Raisins'),
        ('fish-meat', 'Fish & Meat', 'Fresh Fish and Meat'),
        ('bakery', 'Bakery', 'Bread, Pastries, Cakes'),
    ]
    
    categories = {}
    for slug, name, desc in categories_data:
        cat, created = Category.objects.get_or_create(
            slug=slug,
            defaults={
                'name': name,
                'name_ar': name,
                'description': desc,
                'category_type': slug.upper().replace('-', '_'),
                'is_active': True
            }
        )
        categories[slug] = cat
        if created:
            print(f"Created category: {name}")
    
    # Create sample products
    products_data = [
        ('BR001', 'Basmati Rice', 'grocery', 2.500, 3.000, 'Premium quality basmati rice from India'),
        ('PS002', 'Pasta Spaghetti', 'grocery', 1.200, 1.500, 'Italian style spaghetti'),
        ('OL003', 'Olive Oil', 'grocery', 4.000, 5.000, 'Extra virgin olive oil'),
        ('TO004', 'Tomatoes', 'vegetables', 0.500, 0.750, 'Fresh red tomatoes'),
        ('PO005', 'Potatoes', 'vegetables', 0.400, 0.600, 'Fresh potatoes'),
        ('AP006', 'Apples', 'fruits', 0.800, 1.000, 'Red delicious apples'),
        ('BN007', 'Bananas', 'fruits', 0.300, 0.500, 'Fresh yellow bananas'),
        ('AL008', 'Almonds', 'dry-fruits', 8.000, 10.000, 'California almonds'),
        ('WS009', 'Walnuts', 'dry-fruits', 6.000, 8.000, 'Premium walnuts'),
        ('FS010', 'Fresh Salmon', 'fish-meat', 12.000, 15.000, 'Norwegian salmon fillet'),
        ('CH011', 'Chicken Breast', 'fish-meat', 3.500, 4.500, 'Boneless chicken breast'),
        ('BR012', 'French Baguette', 'bakery', 0.800, 1.000, 'Freshly baked baguette'),
        ('CK013', 'Chocolate Cake', 'bakery', 15.000, 20.000, 'Delicious chocolate cake'),
    ]
    
    for sku, name, category_slug, price, compare_price, desc in products_data:
        product, created = Product.objects.get_or_create(
            sku=sku,
            defaults={
                'name': name,
                'name_ar': name,
                'slug': sku.lower(),
                'description': desc,
                'description_ar': desc,
                'price': Decimal(str(price)),
                'compare_price': Decimal(str(compare_price)),
                'cost_price': Decimal(str(price * 0.7)),
                'stock_quantity': random.randint(50, 200),
                'low_stock_threshold': 10,
                'unit': Product.Unit.KILOGRAM if category_slug in ['grocery', 'dry-fruits'] else Product.Unit.PIECE,
                'category': categories[category_slug],
                'vendor': vendor,
                'status': Product.Status.APPROVED,
                'is_active': True,
                'is_featured': random.choice([True, False]),
            }
        )
        if created:
            print(f"Created product: {name}")
    
    # Create wallets for all users
    for user in User.objects.all():
        wallet, created = Wallet.objects.get_or_create(user=user)
        if created:
            print(f"Created wallet for: {user.email}")
    
    print("Sample data created successfully!")

if __name__ == '__main__':
    create_sample_data()
