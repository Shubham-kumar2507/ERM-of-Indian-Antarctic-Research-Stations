"""Inventory API views with station scoping."""

from datetime import timedelta

from django.db.models import F
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.stations.models import _user_station_ids

from .models import InventoryItem
from .serializers import InventoryItemSerializer, StockMovementSerializer


class InventoryListView(generics.ListAPIView):
    serializer_class = InventoryItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = InventoryItem.objects.select_related("station", "category")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        cat = self.request.query_params.get("category")
        if cat:
            qs = qs.filter(category__name__icontains=cat)
        return qs


class InventoryDetailView(generics.RetrieveAPIView):
    serializer_class = InventoryItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = InventoryItem.objects.all()
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        return qs


class StockMovementCreateView(generics.CreateAPIView):
    serializer_class = StockMovementSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        movement = serializer.save(performed_by=self.request.user)
        item = movement.item
        if movement.movement_type in ("in",):
            item.current_quantity += movement.quantity
        elif movement.movement_type in ("out", "disposed"):
            item.current_quantity -= movement.quantity
        item.save(update_fields=["current_quantity"])


class ExpiringItemsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        cutoff = timezone.now().date() + timedelta(days=days)
        items = InventoryItem.objects.filter(
            expiry_date__lte=cutoff, expiry_date__isnull=False
        ).select_related("station", "category")
        station_ids = _user_station_ids(request.user)
        if station_ids is not None:
            items = items.filter(station_id__in=station_ids)
        return Response(InventoryItemSerializer(items, many=True).data)


class LowStockView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = InventoryItem.objects.filter(
            current_quantity__lte=F("minimum_quantity")
        ).select_related("station", "category")
        station_ids = _user_station_ids(request.user)
        if station_ids is not None:
            items = items.filter(station_id__in=station_ids)
        return Response(InventoryItemSerializer(items, many=True).data)


class BarcodeSearchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        code = request.query_params.get("code", "")
        items = InventoryItem.objects.filter(
            barcode=code
        ) | InventoryItem.objects.filter(qr_code=code)
        station_ids = _user_station_ids(request.user)
        if station_ids is not None:
            items = items.filter(station_id__in=station_ids)
        return Response(InventoryItemSerializer(items, many=True).data)
