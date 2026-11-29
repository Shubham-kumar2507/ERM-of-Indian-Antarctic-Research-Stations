"""Personnel serializers."""

from rest_framework import serializers

from .models import DutyRoster, ExpeditionMember, SkillCertification


class ExpeditionMemberSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = ExpeditionMember
        fields = "__all__"

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


class DutyRosterSerializer(serializers.ModelSerializer):
    class Meta:
        model = DutyRoster
        fields = "__all__"


class SkillCertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SkillCertification
        fields = "__all__"
