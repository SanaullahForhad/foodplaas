from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Referral, Commission, AffiliateSettings
from orders.models import Order
from wallet.models import Wallet, Transaction
import logging

logger = logging.getLogger(__name__)
User = get_user_model()

@receiver(post_save, sender=User)
def handle_new_user_referral(sender, instance, created, **kwargs):
    if created:
        logger.info(f"New user registered: {instance.email}")
        
        # Get request from thread locals (simplified)
        from django.contrib.sessions.models import Session
        import threading
        
        # Try to get referral code from session
        ref_code = None
        try:
            from django.contrib.sessions.backends.db import SessionStore
            s = SessionStore()
            # This is simplified - in practice, you'd need to pass request
            pass
        except:
            pass
        
        # For now, just log
        logger.info("Referral tracking needs request object")

@receiver(post_save, sender=Order)
def handle_order_commission(sender, instance, **kwargs):
    logger.info(f"Order signal: {instance.order_number} - Status: {instance.status}")
    
    # Process only when order becomes DELIVERED
    if instance.status == 'DELIVERED':
        logger.info(f"Order delivered: {instance.order_number}")
        
        # Check if commission already exists
        if Commission.objects.filter(order=instance).exists():
            logger.info("Commission already exists")
            return
        
        # Find referral for this user
        try:
            referral = Referral.objects.get(
                referred_user=instance.user,
                has_made_purchase=False
            )
            logger.info(f"Found referral: {referral.id}")
            
            # Update referral
            referral.has_made_purchase = True
            referral.first_purchase_date = timezone.now()
            referral.save()
            
            # Calculate commission
            settings = AffiliateSettings.get_settings()
            commission_amount = instance.total * (settings.commission_rate / 100)
            
            # Create commission
            commission = Commission.objects.create(
                affiliate=referral.affiliate,
                referral=referral,
                order=instance,
                commission_amount=commission_amount,
                commission_rate=settings.commission_rate,
                status='approved',
                description=f"Commission for order #{instance.order_number}"
            )
            logger.info(f"Commission created: {commission_amount} KD")
            
            # Update wallet
            wallet, _ = Wallet.objects.get_or_create(
                user=referral.affiliate,
                defaults={'balance': 0, 'total_earned': 0, 'total_withdrawn': 0}
            )
            
            wallet.balance += commission_amount
            wallet.total_earned += commission_amount
            wallet.save()
            
            Transaction.objects.create(
                wallet=wallet,
                amount=commission_amount,
                transaction_type='commission',
                description=f"Commission from order #{instance.order_number}",
                status='completed',
                reference_id=str(instance.id)
            )
            logger.info(f"Wallet updated: {wallet.balance} KD")
            
        except Referral.DoesNotExist:
            logger.info(f"No pending referral for user {instance.user.email}")
        except Exception as e:
            logger.error(f"Error creating commission: {e}")
