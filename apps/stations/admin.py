"""Restrict station configuration changes to HQ administrators."""

from django.contrib import admin

from apps.accounts.models import Role
from apps.accounts.permissions import user_has_role

from .models import Station


@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_active", "updated_at")
    search_fields = ("code", "name")
    list_filter = ("is_active",)

    def has_module_permission(self, request):
        return user_has_role(request.user, Role.HQ_ADMIN)

    def has_view_permission(self, request, obj=None):
        return user_has_role(request.user, Role.HQ_ADMIN, Role.VIEWER)

    def has_add_permission(self, request):
        return user_has_role(request.user, Role.HQ_ADMIN)

    def has_change_permission(self, request, obj=None):
        return user_has_role(request.user, Role.HQ_ADMIN)

    def has_delete_permission(self, request, obj=None):
        return user_has_role(request.user, Role.HQ_ADMIN)
