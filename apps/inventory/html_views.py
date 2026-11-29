"""Server-rendered HTML views for inventory management."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import InventoryItem, ItemCategory, StockMovement


class InventoryCatalogView(LoginRequiredMixin, TemplateView):
    """Inventory catalog with search, barcode/QR lookup, and stock movement POST."""

    template_name = "inventory/list.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        items = InventoryItem.objects.filter(station__in=stations).select_related(
            "station", "category"
        )
        q = self.request.GET.get("q", "").strip()
        if q:
            items = items.filter(
                Q(name__icontains=q)
                | Q(sku__icontains=q)
                | Q(barcode__iexact=q)
                | Q(qr_code__iexact=q)
            )
        cat = self.request.GET.get("category")
        if cat:
            items = items.filter(category_id=cat)

        low_count = items.filter(current_quantity__lte=F("minimum_quantity")).count()
        ctx.update(
            {
                "items": items,
                "categories": ItemCategory.objects.all(),
                "stations": stations,
                "search_query": q,
                "low_count": low_count,
                "recent_movements": StockMovement.objects.filter(
                    item__station__in=stations
                ).select_related("item", "performed_by")[:12],
            }
        )
        return ctx

    def post(self, request):
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        item = get_object_or_404(
            InventoryItem, pk=request.POST.get("item_id"), station_id__in=station_ids
        )
        mtype = request.POST.get("movement_type", "out")
        try:
            qty = Decimal(request.POST.get("quantity", "0"))
        except Exception:
            qty = Decimal("0")
        if qty <= 0:
            messages.error(request, "Quantity must be positive.")
            return redirect("inventory:list")

        StockMovement.objects.create(
            item=item,
            movement_type=mtype,
            quantity=qty,
            reference=request.POST.get("reference", "HUD-OPS"),
            performed_by=request.user,
            notes=request.POST.get("notes", ""),
        )
        if mtype == StockMovement.MovementType.IN:
            item.current_quantity += qty
        elif mtype in (
            StockMovement.MovementType.OUT,
            StockMovement.MovementType.DISPOSED,
        ):
            item.current_quantity = max(Decimal("0"), item.current_quantity - qty)
        elif mtype == StockMovement.MovementType.ADJUSTMENT:
            item.current_quantity = qty
        item.save(update_fields=["current_quantity", "updated_at"])
        messages.success(
            request, f"Recorded {mtype} of {qty} {item.unit} for {item.name}."
        )
        return redirect("inventory:list")


class ExpiringInventoryView(LoginRequiredMixin, TemplateView):
    """Items approaching expiry and low-stock reorder alerts."""

    template_name = "inventory/expiring.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        today = timezone.now().date()
        cutoff = today + timedelta(days=60)
        expiring = (
            InventoryItem.objects.filter(
                station__in=stations,
                expiry_date__isnull=False,
                expiry_date__lte=cutoff,
            )
            .select_related("station", "category")
            .order_by("expiry_date")
        )
        enriched = [
            {"item": i, "days_left": (i.expiry_date - today).days} for i in expiring
        ]
        low_stock = InventoryItem.objects.filter(
            station__in=stations, current_quantity__lte=F("minimum_quantity")
        ).select_related("station", "category")
        ctx.update({"expiring_items": enriched, "low_stock_items": low_stock})
        return ctx
