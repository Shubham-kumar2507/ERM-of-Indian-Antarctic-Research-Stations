"""Health serializers."""

from rest_framework import serializers

from .models import MedicalEvacuation, MedicalRecord, MedicineStock, TeleConsultation


class MedicalRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalRecord
        fields = "__all__"


class MedicineStockSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicineStock
        fields = "__all__"


class TeleConsultationSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeleConsultation
        fields = "__all__"


class MedicalEvacuationSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalEvacuation
        fields = "__all__"
