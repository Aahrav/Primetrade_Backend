from django.contrib import admin

from apps.accounts.models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    ordering = ('-created_at',)
    list_display = ('email', 'name', 'role', 'is_staff', 'is_active', 'created_at')
    search_fields = ('email', 'name')
    readonly_fields = ('created_at',)
    list_filter = ('role', 'is_staff', 'is_active')
