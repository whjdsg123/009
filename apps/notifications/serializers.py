from rest_framework import serializers
from .models import (
    NotificationTemplate, Notification, TodoItem,
    NotificationSetting, NotificationLog
)
from apps.users.serializers import UserSerializer


class NotificationTemplateSerializer(serializers.ModelSerializer):
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    default_channel_display = serializers.CharField(source='get_default_channel_display', read_only=True)
    
    class Meta:
        model = NotificationTemplate
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class NotificationListSerializer(serializers.ModelSerializer):
    recipient = UserSerializer(read_only=True)
    sender = UserSerializer(read_only=True)
    template = NotificationTemplateSerializer(read_only=True)
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    channel_display = serializers.CharField(source='get_channel_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'id', 'recipient', 'sender', 'template',
            'notification_type', 'notification_type_display',
            'channel', 'channel_display',
            'title', 'content', 'context_data',
            'related_model', 'related_id',
            'status', 'status_display',
            'scheduled_at', 'sent_at', 'read_at',
            'is_urgent', 'is_read', 'is_archived',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class NotificationDetailSerializer(serializers.ModelSerializer):
    recipient = UserSerializer(read_only=True)
    sender = UserSerializer(read_only=True)
    template = NotificationTemplateSerializer(read_only=True)
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    channel_display = serializers.CharField(source='get_channel_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class NotificationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'recipient', 'sender', 'template', 'notification_type',
            'channel', 'title', 'content', 'context_data',
            'related_model', 'related_id', 'scheduled_at', 'is_urgent'
        ]


class TodoItemListSerializer(serializers.ModelSerializer):
    assignee = UserSerializer(read_only=True)
    creator = UserSerializer(read_only=True)
    completed_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    class Meta:
        model = TodoItem
        fields = [
            'id', 'assignee', 'creator', 'completed_by',
            'title', 'description', 'todo_type',
            'status', 'status_display',
            'priority', 'priority_display',
            'related_model', 'related_id', 'related_url',
            'due_date', 'due_time',
            'started_at', 'completed_at',
            'reminder_sent', 'reminder_count', 'last_reminder_at',
            'comments', 'is_overdue',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['is_overdue', 'created_at', 'updated_at']


class TodoItemDetailSerializer(serializers.ModelSerializer):
    assignee = UserSerializer(read_only=True)
    creator = UserSerializer(read_only=True)
    completed_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    class Meta:
        model = TodoItem
        fields = '__all__'
        read_only_fields = ['is_overdue', 'created_at', 'updated_at']


class TodoItemCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TodoItem
        fields = [
            'assignee', 'title', 'description', 'todo_type',
            'priority', 'related_model', 'related_id', 'related_url',
            'due_date', 'due_time', 'comments'
        ]
    
    def create(self, validated_data):
        validated_data['creator'] = self.context['request'].user
        return super().create(validated_data)


class NotificationSettingSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = NotificationSetting
        fields = '__all__'
        read_only_fields = ['user', 'created_at', 'updated_at']


class NotificationLogSerializer(serializers.ModelSerializer):
    notification = NotificationListSerializer(read_only=True)
    recipient = UserSerializer(read_only=True)
    channel_display = serializers.CharField(source='get_channel_display', read_only=True)
    
    class Meta:
        model = NotificationLog
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class NotificationStatsSerializer(serializers.Serializer):
    total_notifications = serializers.IntegerField()
    unread_count = serializers.IntegerField()
    urgent_count = serializers.IntegerField()
    today_count = serializers.IntegerField()
    by_type = serializers.DictField(child=serializers.IntegerField())


class TodoStatsSerializer(serializers.Serializer):
    total_todos = serializers.IntegerField()
    pending_count = serializers.IntegerField()
    in_progress_count = serializers.IntegerField()
    completed_count = serializers.IntegerField()
    overdue_count = serializers.IntegerField()
    urgent_count = serializers.IntegerField()
