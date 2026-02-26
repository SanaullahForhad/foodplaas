from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.utils import timezone
import uuid

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('The Email field must be set'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', 'ADMIN')

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))

        return self.create_user(email, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', _('Admin')
        VENDOR = 'VENDOR', _('Vendor')
        AFFILIATE = 'AFFILIATE', _('Affiliate')
        CUSTOMER = 'CUSTOMER', _('Customer')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_('email address'), unique=True)
    phone = models.CharField(_('phone number'), max_length=20, blank=True)
    first_name = models.CharField(_('first name'), max_length=30)
    last_name = models.CharField(_('last name'), max_length=30)

    # New avatar field added
    avatar = models.ImageField(
        upload_to='users/avatars/',
        null=True,
        blank=True,
        verbose_name=_('Profile Picture')
    )

    role = models.CharField(
        _('role'),
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER
    )

    # Status flags
    is_active = models.BooleanField(_('active'), default=True)
    is_staff = models.BooleanField(_('staff status'), default=False)
    is_verified = models.BooleanField(_('verified'), default=False)

    # Vendor specific fields
    company_name = models.CharField(_('company name'), max_length=200, blank=True)
    company_registration = models.CharField(_('company registration'), max_length=100, blank=True)
    tax_number = models.CharField(_('tax number'), max_length=50, blank=True)

    # Affiliate specific fields
    affiliate_code = models.CharField(_('affiliate code'), max_length=20, unique=True, blank=True, null=True)
    referral_code = models.CharField(_('referral code'), max_length=20, blank=True)

    # Timestamps
    date_joined = models.DateTimeField(_('date joined'), default=timezone.now)
    last_login = models.DateTimeField(_('last login'), auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        verbose_name = _('user')
        verbose_name_plural = _('users')
        ordering = ['-date_joined']

    def __str__(self):
        return f"{self.email} ({self.get_role_display()})"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def get_short_name(self):
        return self.first_name

    @property
    def is_vendor(self):
        return self.role == self.Role.VENDOR

    @property
    def is_affiliate(self):
        return self.role == self.Role.AFFILIATE

    @property
    def is_customer(self):
        return self.role == self.Role.CUSTOMER

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(_('avatar'), upload_to='users/avatars/', blank=True, null=True)
    address = models.TextField(_('address'), blank=True)
    city = models.CharField(_('city'), max_length=100, blank=True)
    country = models.CharField(_('country'), max_length=100, default='Kuwait')
    language = models.CharField(_('language'), max_length=10, choices=[('en', 'English'), ('ar', 'Arabic')], default='en')

    # Additional fields
    date_of_birth = models.DateField(_('date of birth'), null=True, blank=True)
    gender = models.CharField(_('gender'), max_length=10, choices=[
        ('M', _('Male')),
        ('F', _('Female')),
        ('O', _('Other'))
    ], blank=True)

    # Communication preferences
    receive_email_notifications = models.BooleanField(_('email notifications'), default=True)
    receive_sms_notifications = models.BooleanField(_('SMS notifications'), default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('user profile')
        verbose_name_plural = _('user profiles')

    def __str__(self):
        return f"Profile of {self.user.email}"

class Address(models.Model):
    """User address model for Kuwait"""
    GOVERNORATE_CHOICES = [
        ('Al Asimah', 'Al Asimah (Capital)'),
        ('Hawalli', 'Hawalli'),
        ('Mubarak Al-Kabeer', 'Mubarak Al-Kabeer'),
        ('Al Ahmadi', 'Al Ahmadi'),
        ('Al Farwaniya', 'Al Farwaniya'),
        ('Al Jahra', 'Al Jahra'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='addresses')
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)

    # Kuwait specific address fields
    governorate = models.CharField(max_length=50, choices=GOVERNORATE_CHOICES)
    area = models.CharField(max_length=100)  # Area name (Salmiya, Hawalli, etc.)
    block = models.CharField(max_length=10)  # Block number
    street = models.CharField(max_length=100)
    house = models.CharField(max_length=50)  # House/Villa number
    building = models.CharField(max_length=100, blank=True)  # Building name
    floor = models.CharField(max_length=10, blank=True)  # Floor number
    apartment = models.CharField(max_length=10, blank=True)  # Apartment number

    additional_info = models.TextField(blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_default', '-created_at']
        verbose_name_plural = 'Addresses'

    def __str__(self):
        return f"{self.full_name} - {self.area}, {self.governorate}"

    def get_full_address(self):
        """Get formatted Kuwaiti address"""
        parts = []
        if self.house:
            parts.append(f"House/Villa: {self.house}")
        if self.building:
            parts.append(f"Building: {self.building}")
        if self.floor:
            parts.append(f"Floor: {self.floor}")
        if self.apartment:
            parts.append(f"Apartment: {self.apartment}")
        if self.street:
            parts.append(f"Street: {self.street}")
        if self.block:
            parts.append(f"Block: {self.block}")
        if self.area:
            parts.append(f"Area: {self.area}")
        if self.governorate:
            parts.append(f"Governorate: {self.governorate}")

        return ", ".join(parts)

class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    message_ar = models.TextField(blank=True)
    is_read = models.BooleanField(default=False)
    notification_type = models.CharField(
        max_length=50,
        choices=[
            ('ORDER', 'Order Update'),
            ('PRODUCT', 'Product Status'),
            ('WALLET', 'Wallet Transaction'),
            ('WITHDRAWAL', 'Withdrawal Request'),
            ('SYSTEM', 'System Notification'),
        ],
        default='SYSTEM'
    )
    related_object_id = models.UUIDField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} - {self.title}"

    def get_title(self, lang='en'):
        if lang == 'ar' and self.title_ar:
            return self.title_ar
        return self.title

    def get_message(self, lang='en'):
        if lang == 'ar' and self.message_ar:
            return self.message_ar
        return self.message
