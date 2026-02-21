from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, UserProfile

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'

class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'first_name', 'last_name', 'role', 'is_staff', 'is_active', 'is_verified')
    list_filter = ('role', 'is_staff', 'is_active', 'is_verified')
    search_fields = ('email', 'first_name', 'last_name', 'phone')
    ordering = ('-date_joined',)

    # Add Bulk Actions
    actions = ['approve_vendors', 'reject_vendors']

    # 🔥 FIXED: Removed 'last_login' from fieldsets since it's non-editable
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal Info'), {'fields': ('first_name', 'last_name', 'phone')}),
        (_('Role & Status'), {'fields': ('role', 'is_active', 'is_staff', 'is_verified')}),
        (_('Vendor Info'), {'fields': ('company_name', 'company_registration', 'tax_number')}),
        (_('Affiliate Info'), {'fields': ('affiliate_code', 'referral_code')}),
        (_('Permissions'), {'fields': ('groups', 'user_permissions')}),
        (_('Important dates'), {'fields': ('date_joined',)}),  # Removed 'last_login'
    )

    # 🔥 ADDED: Make date_joined readonly
    readonly_fields = ('date_joined',)

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'phone', 'role', 'password1', 'password2'),
        }),
    )

    inlines = (UserProfileInline,)

    # Action functions
    @admin.action(description=_('Approve selected users/vendors'))
    def approve_vendors(self, request, queryset):
        """Approve and activate selected users/vendors"""
        updated = queryset.update(is_active=True, is_verified=True)
        self.message_user(request, f"Successfully approved {updated} users.")

    @admin.action(description=_('Reject selected users/vendors'))
    def reject_vendors(self, request, queryset):
        """Reject and deactivate selected users/vendors"""
        updated = queryset.update(is_active=False, is_verified=False)
        self.message_user(request, f"Successfully deactivated {updated} users.")

    def get_form(self, request, obj=None, **kwargs):
        """Customize form based on user permissions"""
        form = super().get_form(request, obj, **kwargs)
        is_superuser = request.user.is_superuser

        if not is_superuser:
            if 'is_superuser' in form.base_fields:
                form.base_fields['is_superuser'].disabled = True
            if 'user_permissions' in form.base_fields:
                form.base_fields['user_permissions'].disabled = True

        return form

admin.site.register(User, UserAdmin)
admin.site.register(UserProfile)
