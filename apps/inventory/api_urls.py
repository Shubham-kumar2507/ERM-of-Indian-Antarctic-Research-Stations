"""Inventory API URL patterns."""

from django.urls import path

from . import views

app_name = "inventory_api"

urlpatterns = [
    path("", views.InventoryListView.as_view(), name="list"),
    path("<int:pk>/", views.InventoryDetailView.as_view(), name="detail"),
    path("movement/", views.StockMovementCreateView.as_view(), name="movement-create"),
    path("expiring/", views.ExpiringItemsView.as_view(), name="expiring"),
    path("low-stock/", views.LowStockView.as_view(), name="low-stock"),
    path("barcode/", views.BarcodeSearchView.as_view(), name="barcode-search"),
]
