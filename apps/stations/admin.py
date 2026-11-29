"""Restrict station configuration changes to HQ administrators."""

from django.contrib import admin

from apps.accounts.models import Role
from apps.accounts.permissions import user_has_role

from .models import Building, Station, Zone


@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "station_type",
        "operational_status",
        "is_active",
        "updated_at",
    )
    search_fields = ("code", "name")
    list_filter = ("is_active", "station_type", "operational_status")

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


@admin.register(Building)
class BuildingAdmin(admin.ModelAdmin):
    list_display = ("name", "station", "building_type", "status", "has_heating")
    list_filter = ("station", "building_type", "status")


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "station", "zone_type", "is_restricted")
    list_filter = ("station", "zone_type", "is_restricted")
