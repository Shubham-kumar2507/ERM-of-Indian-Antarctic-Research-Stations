"""Research API URL patterns."""

from django.urls import path

from . import views

app_name = "research_api"

urlpatterns = [
    path("projects/", views.ResearchProjectListView.as_view(), name="project-list"),
    path(
        "projects/<int:pk>/",
        views.ResearchProjectDetailView.as_view(),
        name="project-detail",
    ),
    path("bookings/", views.InstrumentBookingListView.as_view(), name="booking-list"),
    path("samples/", views.SampleLogListView.as_view(), name="sample-list"),
    path("datasets/", views.DatasetListView.as_view(), name="dataset-list"),
    path("publications/", views.PublicationListView.as_view(), name="publication-list"),
]
