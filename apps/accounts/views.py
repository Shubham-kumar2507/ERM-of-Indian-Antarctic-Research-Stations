"""Login, HQ two-factor verification, profile, and security administration views."""

from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from django.views.generic import TemplateView
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.accounts.models import AccountProfile, AuditEvent, Role
from apps.accounts.permissions import user_has_role
from apps.stations.models import Station

from .forms import OTPTokenForm


class AccountLoginView(LoginView):
    """Render the low-bandwidth account login page."""

    template_name = "accounts/login.html"


class AccountLogoutView(LogoutView):
    """Log out using Django's POST-only logout flow."""


class ProfileView(LoginRequiredMixin, TemplateView):
    """User account profile, role, assigned station, and 2FA device status."""

    template_name = "accounts/profile.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        profile = getattr(self.request.user, "profile", None)
        ctx["profile"] = profile
        ctx["totp_device"] = TOTPDevice.objects.filter(
            user=self.request.user, name="primary"
        ).first()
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


@require_http_methods(["GET", "POST"])
def two_factor_view(request: HttpRequest) -> HttpResponse:
    """Enroll an authenticator or verify its current token in HQ mode."""
    if settings.STATION_MODE != "hq":
        from django.http import Http404

        raise Http404

    device, _ = TOTPDevice.objects.get_or_create(
        user=request.user,
        name="primary",
        defaults={"confirmed": False},
    )
    form = OTPTokenForm(request.POST or None)
    error = ""
    if request.method == "POST" and form.is_valid():
        if device.verify_token(int(form.cleaned_data["token"])):
            if not device.confirmed:
                device.confirmed = True
                device.save(update_fields=("confirmed",))
            from django_otp import login as otp_login

            otp_login(request, device)
            return redirect(settings.LOGIN_REDIRECT_URL)
        error = "That code could not be verified. Try the current code again."

    return render(
        request,
        "accounts/two_factor.html",
        {
            "form": form,
            "device": device,
            "show_secret": not device.confirmed,
            "error": error,
        },
    )
