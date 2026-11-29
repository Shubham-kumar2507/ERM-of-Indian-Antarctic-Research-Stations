"""Personnel admin."""

from django.contrib import admin

from .models import DutyRoster, ExpeditionMember, SkillCertification


@admin.register(ExpeditionMember)
class ExpeditionMemberAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "station",
        "designation",
        "team_type",
        "is_currently_present",
    )
    list_filter = ("station", "team_type", "is_currently_present")
    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "designation",
    )


@admin.register(DutyRoster)
class DutyRosterAdmin(admin.ModelAdmin):
    list_display = ("member", "station", "date", "shift", "duty_type")
    list_filter = ("station", "shift", "date")


@admin.register(SkillCertification)
class SkillCertificationAdmin(admin.ModelAdmin):
    list_display = ("member", "skill_name", "issued_date", "expiry_date", "is_valid")
    list_filter = ("is_valid",)
