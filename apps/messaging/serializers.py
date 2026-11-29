"""Messaging serializers."""

from rest_framework import serializers

from .models import Announcement, Message, SyncLog, TaskBoard, TaskItem


class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source="sender.username", read_only=True)
    compression_ratio = serializers.FloatField(read_only=True)

    class Meta:
        model = Message
        exclude = ("compressed_body",)


class AnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Announcement
        fields = "__all__"


class TaskBoardSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskBoard
        fields = "__all__"


class TaskItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskItem
        fields = "__all__"


class SyncLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncLog
        fields = "__all__"
