"""Account login, logout, profile, security admin, and two-factor URL patterns."""

from django.contrib.auth.decorators import login_required
from django.urls import path

from .views import (
    AccountLoginView,
    AccountLogoutView,
    ProfileView,
    SecurityAdminView,
    two_factor_view,
)

app_name = "accounts"

urlpatterns = [
    path("login/", AccountLoginView.as_view(), name="login"),
    path("logout/", AccountLogoutView.as_view(), name="logout"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("security/", SecurityAdminView.as_view(), name="security_admin"),
    path(
        "two-factor/",
        login_required(two_factor_view),
        name="two_factor",
    ),
]
