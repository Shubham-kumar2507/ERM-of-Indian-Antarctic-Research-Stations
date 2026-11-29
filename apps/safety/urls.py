"""Safety HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "safety"

urlpatterns = [
    path("", html_views.SOSCommandView.as_view(), name="sos"),
    path("field-parties/", html_views.FieldPartiesView.as_view(), name="field_parties"),
]
