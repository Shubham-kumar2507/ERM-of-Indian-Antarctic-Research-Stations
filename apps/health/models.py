"""Health models — medical records, medicine stock, telemedicine, evacuation."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.fields import EncryptedTextField


class MedicalRecord(models.Model):
    class FitnessStatus(models.TextChoices):
        FIT = "fit", "Fit"
        CONDITIONAL = "conditional", "Conditional"
        UNFIT = "unfit", "Unfit"

    member = models.OneToOneField(
        "personnel.ExpeditionMember",
        on_delete=models.CASCADE,
        related_name="medical_record",
    )
    blood_group = models.CharField(max_length=4, blank=True, default="")
    allergies = models.JSONField(default=list, blank=True)
    chronic_conditions = models.JSONField(default=list, blank=True)
    current_medications = models.JSONField(default=list, blank=True)
    medical_fitness_status = models.CharField(
        max_length=12, choices=FitnessStatus.choices, default=FitnessStatus.FIT
    )
    last_medical_exam_date = models.DateField(null=True, blank=True)
    next_medical_exam_date = models.DateField(null=True, blank=True)
    notes = EncryptedTextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        permissions = [
            ("view_medical", "Can view medical records"),
            ("edit_medical", "Can edit medical records"),
        ]

    def __str__(self) -> str:
        return f"Medical record — {self.member}"


class MedicineStock(models.Model):
    class Category(models.TextChoices):
        ANTIBIOTIC = "antibiotic", "Antibiotic"
        ANALGESIC = "analgesic", "Analgesic"
        CARDIAC = "cardiac", "Cardiac"
        EMERGENCY = "emergency", "Emergency"
        SURGICAL = "surgical", "Surgical"
        VITAMIN = "vitamin", "Vitamin"
        OTHER = "other", "Other"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="medicine_stocks"
    )
    name = models.CharField(max_length=200)
    generic_name = models.CharField(max_length=200, blank=True, default="")
    category = models.CharField(
        max_length=12, choices=Category.choices, default=Category.OTHER
    )
    quantity = models.IntegerField(default=0)
    unit = models.CharField(max_length=20, default="units")
    batch_number = models.CharField(max_length=64, blank=True, default="")
    expiry_date = models.DateField(null=True, blank=True)
    manufacturer = models.CharField(max_length=200, blank=True, default="")
    storage_conditions = models.CharField(max_length=200, blank=True, default="")
    minimum_stock = models.IntegerField(default=0)
    is_controlled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.station.code})"


class TeleConsultation(models.Model):
    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        SCHEDULED = "scheduled", "Scheduled"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class Priority(models.TextChoices):
        ROUTINE = "routine", "Routine"
        URGENT = "urgent", "Urgent"
        EMERGENCY = "emergency", "Emergency"

    patient = models.ForeignKey(
        "personnel.ExpeditionMember",
        on_delete=models.CASCADE,
        related_name="consultations",
    )
    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="consultations"
    )
    requesting_doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requested_consultations",
    )
    chief_complaint = models.TextField()
    symptoms = models.JSONField(default=list, blank=True)
    vitals = models.JSONField(default=dict, blank=True)
    preliminary_diagnosis = EncryptedTextField(blank=True, default="")
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.REQUESTED
    )
    scheduled_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    mainland_doctor_name = models.CharField(max_length=200, blank=True, default="")
    mainland_doctor_notes = EncryptedTextField(blank=True, default="")
    prescription = EncryptedTextField(blank=True, default="")
    follow_up_date = models.DateField(null=True, blank=True)
    priority = models.CharField(
        max_length=10, choices=Priority.choices, default=Priority.ROUTINE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Consult: {self.patient} — {self.chief_complaint[:50]}"


class MedicalEvacuation(models.Model):
    class Severity(models.TextChoices):
        URGENT = "urgent", "Urgent"
        CRITICAL = "critical", "Critical"
        LIFE_THREATENING = "life_threatening", "Life Threatening"

    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        APPROVED = "approved", "Approved"
        COORDINATING = "coordinating_transport", "Coordinating Transport"
        IN_TRANSIT = "in_transit", "In Transit"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    patient = models.ForeignKey(
        "personnel.ExpeditionMember",
        on_delete=models.CASCADE,
        related_name="evacuations",
    )
    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="evacuations"
    )
    reason = models.TextField()
    severity = models.CharField(max_length=20, choices=Severity.choices)
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.REQUESTED
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="evac_requests",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evac_approvals",
    )
    transport_details = models.TextField(blank=True, default="")
    destination_hospital = models.CharField(max_length=200, blank=True, default="")
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    departed_at = models.DateTimeField(null=True, blank=True)
    arrived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-requested_at"]

    def __str__(self) -> str:
        return f"Evac: {self.patient} — {self.severity}"
