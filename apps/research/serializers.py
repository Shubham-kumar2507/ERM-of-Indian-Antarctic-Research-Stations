"""Research serializers."""

from rest_framework import serializers

from .models import Dataset, InstrumentBooking, Publication, ResearchProject, SampleLog


class ResearchProjectSerializer(serializers.ModelSerializer):
    station_code = serializers.CharField(source="station.code", read_only=True)
    pi_name = serializers.SerializerMethodField()

    class Meta:
        model = ResearchProject
        fields = "__all__"

    def get_pi_name(self, obj: ResearchProject) -> str:
        return (
            obj.principal_investigator.get_full_name()
            or obj.principal_investigator.username
        )


class InstrumentBookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstrumentBooking
        fields = "__all__"


class SampleLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SampleLog
        fields = "__all__"


class DatasetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dataset
        fields = "__all__"


class PublicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Publication
        fields = "__all__"
