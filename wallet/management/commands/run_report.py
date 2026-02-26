from django.core.management.base import BaseCommand
from wallet.models import Wallet, Transaction
from users.models import User
from django.db.models import Sum
from django.utils import timezone
from datetime import datetime
from calendar import monthrange
from decimal import Decimal

class Command(BaseCommand):
    help = 'Generate monthly wallet reports'

    def add_arguments(self, parser):
        parser.add_argument('--year', type=int, help='Year for report')
        parser.add_argument('--month', type=int, help='Month for report')
        parser.add_argument('--vendor', type=str, help='Vendor email for specific report')

    def handle(self, *args, **options):
        # Get year and month
        now = timezone.now()
        year = options.get('year') or now.year
        month = options.get('month') or now.month
        
        # Calculate date range with timezone awareness
        start_date = timezone.make_aware(datetime(year, month, 1))
        end_date = timezone.make_aware(
            datetime(year, month, monthrange(year, month)[1], 23, 59, 59)
        )
        
        self.stdout.write(self.style.SUCCESS(f"\n📊 Monthly Report: {start_date.strftime('%B %Y')}"))
        self.stdout.write("=" * 50)
        
        # Get vendors
        vendors = User.objects.filter(role='VENDOR', is_active=True)
        if options.get('vendor'):
            vendors = vendors.filter(email=options['vendor'])
        
        total_payout = Decimal('0')
        active_vendors = 0
        
        for vendor in vendors:
            wallet = Wallet.objects.filter(user=vendor).first()
            if wallet:
                monthly_transactions = Transaction.objects.filter(
                    wallet=wallet,
                    created_at__range=[start_date, end_date],
                    transaction_type='CREDIT'
                ).order_by('created_at')
                
                monthly_total = monthly_transactions.aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
                
                if monthly_total > 0:
                    active_vendors += 1
                    total_payout += monthly_total
                    
                    self.stdout.write(f"\n👨‍🍳 {vendor.company_name or vendor.email}")
                    self.stdout.write(f"   Monthly Earnings: {monthly_total:.3f} KD")
                    self.stdout.write(f"   Transactions: {monthly_transactions.count()}")
                    
                    # Show recent transactions
                    for trans in monthly_transactions[:5]:
                        # Extract order number from description
                        order_num = "N/A"
                        if '#' in trans.description:
                            try:
                                order_num = trans.description.split('#')[1].split()[0][:15]
                            except:
                                order_num = trans.description[:20]
                        
                        self.stdout.write(f"     • {trans.created_at.strftime('%Y-%m-%d')} | {order_num} | {trans.amount:.3f} KD")
        
        # Calculate commissions
        platform_commission = total_payout * Decimal('0.10')
        vendor_payout = total_payout * Decimal('0.90')
        
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write(f"💰 Total Payout for {start_date.strftime('%B %Y')}: {total_payout:.3f} KD")
        self.stdout.write(f"📊 Active Vendors: {active_vendors}")
        self.stdout.write(f"💼 Platform Commission (10%): {platform_commission:.3f} KD")
        self.stdout.write(f"👨‍🍳 Vendor Total (90%): {vendor_payout:.3f} KD")
        
        # Summary
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write(self.style.SUCCESS("✅ REPORT GENERATED SUCCESSFULLY"))
