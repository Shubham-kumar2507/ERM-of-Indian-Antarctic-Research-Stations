"""Account login, logout, profile, and security admin URL patterns."""

from django.urls import path

from .views import (
    AccountLoginView,
    AccountLogoutView,
    ProfileView,
    SecurityAdminView,
)

app_name = "accounts"

urlpatterns = [
    path("login/", AccountLoginView.as_view(), name="login"),
    path("logout/", AccountLogoutView.as_view(), name="logout"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("security/", SecurityAdminView.as_view(), name="security_admin"),
]
