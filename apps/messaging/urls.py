"""Messaging HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "messaging"

urlpatterns = [
    path("", html_views.InboxView.as_view(), name="inbox"),
    path("task-board/", html_views.TaskBoardView.as_view(), name="task_board"),
]
