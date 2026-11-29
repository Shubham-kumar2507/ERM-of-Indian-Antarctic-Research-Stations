"""Maintenance API URL patterns."""

from django.urls import path

from . import views

app_name = "maintenance_api"

urlpatterns = [
    path("assets/", views.AssetListView.as_view(), name="asset-list"),
    path("assets/<int:pk>/", views.AssetDetailView.as_view(), name="asset-detail"),
    path("work-orders/", views.WorkOrderListView.as_view(), name="workorder-list"),
    path(
        "work-orders/<int:pk>/",
        views.WorkOrderDetailView.as_view(),
        name="workorder-detail",
    ),
    path(
        "schedules/", views.MaintenanceScheduleListView.as_view(), name="schedule-list"
    ),
    path("predictive-flags/", views.PredictiveFlagListView.as_view(), name="flag-list"),
    path(
        "predictive-flags/<int:pk>/address/",
        views.PredictiveFlagAddressView.as_view(),
        name="flag-address",
    ),
]
