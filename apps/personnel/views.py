"""Personnel API views with station scoping."""

from rest_framework import generics, permissions

from apps.stations.models import _user_station_ids

from .models import DutyRoster, ExpeditionMember
from .serializers import DutyRosterSerializer, ExpeditionMemberSerializer


class RosterListView(generics.ListAPIView):
    serializer_class = ExpeditionMemberSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = ExpeditionMember.objects.for_user(self.request.user).select_related(
            "user", "station"
        )
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        team = self.request.query_params.get("team")
        if team:
            qs = qs.filter(team_type=team)
        return qs


class RosterDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = ExpeditionMemberSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ExpeditionMember.objects.for_user(self.request.user)


class DutyRosterListView(generics.ListCreateAPIView):
    serializer_class = DutyRosterSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = DutyRoster.objects.select_related("member__user", "station")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        date = self.request.query_params.get("date")
        if date:
            qs = qs.filter(date=date)
        return qs
