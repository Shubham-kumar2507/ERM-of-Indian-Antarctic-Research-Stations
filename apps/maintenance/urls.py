"""Maintenance HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "maintenance"

urlpatterns = [
    path("", html_views.AssetsRegistryView.as_view(), name="assets"),
    path("work-orders/", html_views.WorkOrderBoardView.as_view(), name="work_orders"),
]
