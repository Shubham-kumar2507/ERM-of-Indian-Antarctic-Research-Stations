"""Inventory HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "inventory"

urlpatterns = [
    path("", html_views.InventoryCatalogView.as_view(), name="list"),
    path("expiring/", html_views.ExpiringInventoryView.as_view(), name="expiring"),
]
