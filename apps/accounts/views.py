"""Login and HQ two-factor verification views."""

from __future__ import annotations

from django.conf import settings
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from django_otp.plugins.otp_totp.models import TOTPDevice

from .forms import OTPTokenForm


class AccountLoginView(LoginView):
    """Render the low-bandwidth account login page."""

    template_name = "accounts/login.html"


class AccountLogoutView(LogoutView):
    """Log out using Django's POST-only logout flow."""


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
