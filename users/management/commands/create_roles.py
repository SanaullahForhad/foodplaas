from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()

class Command(BaseCommand):
    help = 'Create default user roles'

    def handle(self, *args, **kwargs):
        # Create admin user if not exists
        if not User.objects.filter(email='admin@foodplaas.com').exists():
            User.objects.create_superuser(
                email='admin@foodplaas.com',
                first_name='Admin',
                last_name='Foodplaas',
                password='admin123',
                phone='+965 0000 0000'
            )
            self.stdout.write(self.style.SUCCESS('Admin user created'))
        
        self.stdout.write(self.style.SUCCESS('Default roles check completed'))
