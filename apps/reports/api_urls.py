"""Reports API URL patterns."""

from django.urls import path

from . import views

app_name = "reports_api"

urlpatterns = [
    path("templates/", views.ReportTemplateListView.as_view(), name="template-list"),
    path("list/", views.ReportListView.as_view(), name="report-list"),
    path("generate/", views.ReportGenerateView.as_view(), name="report-generate"),
    path("export/", views.ExportView.as_view(), name="export"),
    path("widgets/", views.DashboardConfigView.as_view(), name="widget-list"),
]
