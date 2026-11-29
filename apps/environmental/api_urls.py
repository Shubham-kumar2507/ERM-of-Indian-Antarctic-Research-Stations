"""Environmental API URL patterns."""

from django.urls import path

from . import views

app_name = "environmental_api"

urlpatterns = [
    path("waste/", views.WasteRecordListView.as_view(), name="waste-list"),
    path("impacts/", views.ImpactLogListView.as_view(), name="impact-list"),
    path(
        "compliance/", views.ComplianceReportListView.as_view(), name="compliance-list"
    ),
    path(
        "compliance/auto-generate/",
        views.AutoGenerateComplianceView.as_view(),
        name="compliance-auto",
    ),
    path(
        "protected-areas/", views.ProtectedAreaListView.as_view(), name="protected-list"
    ),
]
