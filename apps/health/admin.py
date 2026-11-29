"""Health admin — confidential records restricted to doctors and HQ admins."""

from django.contrib import admin

from apps.accounts.models import Role
from apps.accounts.permissions import user_has_role

from .models import (
    MedicalEvacuation,
    MedicalRecord,
    MedicineStock,
    TeleConsultation,
)


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ("member", "medical_fitness_status", "last_medical_exam_date")

    def has_module_permission(self, request):
        return user_has_role(request.user, Role.DOCTOR, Role.HQ_ADMIN)

    def has_view_permission(self, request, obj=None):
        return user_has_role(request.user, Role.DOCTOR, Role.HQ_ADMIN)


@admin.register(MedicineStock)
class MedicineStockAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "station",
        "category",
        "quantity",
        "expiry_date",
        "is_controlled",
    )
    list_filter = ("station", "category", "is_controlled")
    search_fields = ("name", "generic_name")


@admin.register(TeleConsultation)
class TeleConsultationAdmin(admin.ModelAdmin):
    list_display = ("patient", "station", "priority", "status", "created_at")
    list_filter = ("station", "status", "priority")

    def has_module_permission(self, request):
        return user_has_role(
            request.user, Role.DOCTOR, Role.STATION_LEADER, Role.HQ_ADMIN
        )


@admin.register(MedicalEvacuation)
class MedicalEvacuationAdmin(admin.ModelAdmin):
    list_display = ("patient", "station", "severity", "status", "requested_at")
    list_filter = ("status", "severity")
