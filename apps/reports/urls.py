"""Reports HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "reports"

urlpatterns = [
    path("", html_views.ReportArchiveView.as_view(), name="list"),
    path("generate/", html_views.ReportGeneratePageView.as_view(), name="generate"),
    path(
        "<int:pk>/download/", html_views.ReportDownloadView.as_view(), name="download"
    ),
]
