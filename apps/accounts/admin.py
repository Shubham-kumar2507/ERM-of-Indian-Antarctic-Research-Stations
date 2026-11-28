"""Administrative views for accounts and audit metadata."""

from django.contrib import admin

from apps.accounts.models import AccountProfile, AuditEvent, Role
from apps.accounts.permissions import user_has_role


class HQAdminOnlyMixin:
    """Limit account configuration to HQ administrators."""

    def has_module_permission(self, request):
        return user_has_role(request.user, Role.HQ_ADMIN)

    def has_view_permission(self, request, obj=None):
        return user_has_role(request.user, Role.HQ_ADMIN)

    def has_add_permission(self, request):
        return user_has_role(request.user, Role.HQ_ADMIN)

    def has_change_permission(self, request, obj=None):
        return user_has_role(request.user, Role.HQ_ADMIN)

    def has_delete_permission(self, request, obj=None):
        return user_has_role(request.user, Role.HQ_ADMIN)


@admin.register(AccountProfile)
class AccountProfileAdmin(HQAdminOnlyMixin, admin.ModelAdmin):
    list_display = ("user", "role", "station")
    list_filter = ("role", "station")
    search_fields = ("user__username", "user__email")


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "actor",
        "station",
        "action",
        "model_label",
        "object_id",
    )
    list_filter = ("action", "model_label", "station")
    readonly_fields = (
        "actor",
        "station",
        "action",
        "model_label",
        "object_id",
        "created_at",
    )

    def has_module_permission(self, request):
        return user_has_role(request.user, Role.HQ_ADMIN, Role.VIEWER)

    def has_view_permission(self, request, obj=None):
        return user_has_role(request.user, Role.HQ_ADMIN, Role.VIEWER)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if user_has_role(request.user, Role.HQ_ADMIN):
            return queryset
        try:
            profile = request.user.profile
        except AttributeError:
            return queryset.none()
        if profile.role == Role.VIEWER and profile.station_id is None:
            return queryset
        return queryset.filter(station_id=profile.station_id)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return user_has_role(request.user, Role.HQ_ADMIN, Role.VIEWER)

    def has_delete_permission(self, request, obj=None):
        return False
