"""Login, profile, and security administration views."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.views.generic import TemplateView

from apps.accounts.models import AccountProfile, AuditEvent, Role
from apps.accounts.permissions import user_has_role
from apps.stations.models import Station


class AccountLoginView(LoginView):
    """Render the low-bandwidth account login page."""

    template_name = "accounts/login.html"


class AccountLogoutView(LogoutView):
    """Log out using Django's POST-only logout flow."""


class ProfileView(LoginRequiredMixin, TemplateView):
    """User account profile, role, and assigned station."""

    template_name = "accounts/profile.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        profile = getattr(self.request.user, "profile", None)
        ctx["profile"] = profile
        ctx["recent_audits"] = AuditEvent.objects.filter(actor=self.request.user)[:15]
        return ctx


class SecurityAdminView(LoginRequiredMixin, TemplateView):
    """RBAC user matrix, audit logs, and security posture overview."""

    template_name = "accounts/security_admin.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not user_has_role(
            request.user, Role.HQ_ADMIN, Role.STATION_LEADER, Role.VIEWER
        ):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        profiles = AccountProfile.objects.select_related("user", "station").order_by(
            "role", "user__username"
        )
        audits = AuditEvent.objects.select_related("actor", "station")
        if not user_has_role(self.request.user, Role.HQ_ADMIN):
            station_ids = list(
                Station.objects.for_user(self.request.user).values_list("pk", flat=True)
            )
            profiles = profiles.filter(station_id__in=station_ids)
            audits = audits.filter(station_id__in=station_ids)
        ctx["profiles"] = profiles
        ctx["audit_events"] = audits[:50]
        ctx["roles"] = Role.choices
        ctx["stations"] = Station.objects.for_user(self.request.user)
        ctx["is_hq_admin"] = user_has_role(self.request.user, Role.HQ_ADMIN)
        return ctx

    def post(self, request: HttpRequest) -> HttpResponse:
        if not user_has_role(request.user, Role.HQ_ADMIN):
            raise PermissionDenied
        action = request.POST.get("action")
        if action == "update_role":
            user_id = request.POST.get("user_id")
            role = request.POST.get("role")
            station_id = request.POST.get("station_id") or None
            user_obj = get_user_model().objects.filter(pk=user_id).first()
            if user_obj and role in Role.values:
                station = (
                    Station.objects.filter(pk=station_id).first()
                    if station_id
                    else None
                )
                profile, _ = AccountProfile.objects.update_or_create(
                    user=user_obj,
                    defaults={"role": role, "station": station},
                )
                profile.full_clean()
                messages.success(
                    request,
                    f"Updated {user_obj.username} to {profile.get_role_display()}.",
                )
        return redirect("accounts:security_admin")
