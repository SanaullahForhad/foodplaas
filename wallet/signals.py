# wallet/signals.py - অটোমেটিক ওয়ালেট আপডেট সিগন্যাল

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import transaction
from orders.models import Order
from .models import Wallet, Transaction
from users.models import Notification
import uuid

@receiver(post_save, sender=Order)
def vendor_wallet_credit_on_delivery(sender, instance, created, **kwargs):
    """
    অর্ডার ডেলিভারি হলে ভেন্ডরের ওয়ালেটে টাকা ক্রেডিট করুন
    UUID ব্যবহার করতে ভুলবেন না
    """
    # Check if order status changed to DELIVERED
    if instance.status == 'DELIVERED' and instance.is_paid:
        
        # Get all order items for this order
        order_items = instance.items.select_related('product__vendor').all()
        
        # Group by vendor
        vendor_totals = {}
        for item in order_items:
            vendor = item.product.vendor
            if vendor and vendor.is_vendor:
                if vendor.id not in vendor_totals:
                    vendor_totals[vendor.id] = {
                        'vendor': vendor,
                        'total': 0,
                        'items': []
                    }
                vendor_totals[vendor.id]['total'] += item.get_total()
                vendor_totals[vendor.id]['items'].append(item)
        
        # Process each vendor's payment
        for vendor_data in vendor_totals.values():
            vendor = vendor_data['vendor']
            amount = vendor_data['total']
            
            try:
                with transaction.atomic():
                    # Get or create wallet
                    wallet, created = Wallet.objects.get_or_create(user=vendor)
                    
                    # Create transaction
                    transaction_obj = Transaction.objects.create(
                        id=uuid.uuid4(),
                        wallet=wallet,
                        amount=amount,
                        transaction_type='CREDIT',
                        status='COMPLETED',
                        description=f"Payment for Order #{instance.order_number}",
                        related_order=instance
                    )
                    
                    # Update wallet balance
                    wallet.balance += amount
                    wallet.total_earned += amount
                    wallet.save()
                    
                    # Create notification for vendor
                    Notification.objects.create(
                        id=uuid.uuid4(),
                        user=vendor,
                        title='Payment Received',
                        title_ar='تم استلام الدفعة',
                        message=f'Your wallet has been credited with {amount:.3f} KD for Order #{instance.order_number}',
                        message_ar=f'تم إضافة {amount:.3f} د.ك إلى محفظتك للطلب #{instance.order_number}',
                        notification_type='WALLET',
                        related_object_id=instance.id
                    )
                    
            except Exception as e:
                print(f"Error processing wallet credit for vendor {vendor.email}: {e}")
