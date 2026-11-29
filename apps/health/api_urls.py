"""Health API URL patterns."""

from django.urls import path

from . import views

app_name = "health_api"

urlpatterns = [
    path("records/", views.MedicalRecordListView.as_view(), name="record-list"),
    path("medicine/", views.MedicineStockListView.as_view(), name="medicine-list"),
    path(
        "consultations/",
        views.TeleConsultationListView.as_view(),
        name="consultation-list",
    ),
    path(
        "consultations/<int:pk>/",
        views.TeleConsultationDetailView.as_view(),
        name="consultation-detail",
    ),
    path(
        "evacuations/",
        views.MedicalEvacuationListView.as_view(),
        name="evacuation-list",
    ),
]
