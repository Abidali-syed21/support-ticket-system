from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "is_active", "is_active_agent", "date_joined")
    list_filter = ("role", "is_active", "is_active_agent")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Support Role Info", {"fields": ("role", "phone_number", "department", "is_active_agent")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Support Role Info", {"fields": ("role", "phone_number", "department")}),
    )
