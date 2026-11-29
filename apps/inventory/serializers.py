"""Inventory serializers."""

from rest_framework import serializers

from .models import ExpiryAlert, InventoryItem, ItemCategory, StockMovement


class ItemCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemCategory
        fields = "__all__"


class InventoryItemSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = InventoryItem
        fields = "__all__"


class StockMovementSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockMovement
        fields = "__all__"


class ExpiryAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpiryAlert
        fields = "__all__"
