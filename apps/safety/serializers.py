"""Safety serializers."""

from rest_framework import serializers

from .models import EmergencyDrill, FieldCheckIn, FieldParty, SOSAlert, WeatherAlert


class SOSAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = SOSAlert
        fields = "__all__"


class FieldPartySerializer(serializers.ModelSerializer):
    class Meta:
        model = FieldParty
        fields = "__all__"


class FieldCheckInSerializer(serializers.ModelSerializer):
    class Meta:
        model = FieldCheckIn
        fields = "__all__"


class WeatherAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeatherAlert
        fields = "__all__"


class EmergencyDrillSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmergencyDrill
        fields = "__all__"
