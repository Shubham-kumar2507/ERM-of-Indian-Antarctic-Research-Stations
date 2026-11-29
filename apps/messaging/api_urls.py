"""Messaging API URL patterns."""

from django.urls import path

from . import views

app_name = "messaging_api"

urlpatterns = [
    path("messages/", views.MessageListView.as_view(), name="message-list"),
    path(
        "announcements/", views.AnnouncementListView.as_view(), name="announcement-list"
    ),
    path("boards/", views.TaskBoardListView.as_view(), name="board-list"),
    path("tasks/", views.TaskItemListView.as_view(), name="task-list"),
    path("tasks/<int:pk>/", views.TaskItemDetailView.as_view(), name="task-detail"),
    path("sync-logs/", views.SyncLogListView.as_view(), name="sync-logs"),
    path("sync/trigger/", views.DeltaSyncTriggerView.as_view(), name="sync-trigger"),
]
