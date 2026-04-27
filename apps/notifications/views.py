from django.db import models, transaction
from django.utils import timezone
from datetime import datetime, timedelta
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
import json

from .models import (
    NotificationTemplate, Notification, TodoItem,
    NotificationSetting, NotificationLog
)
from .serializers import (
    NotificationTemplateSerializer,
    NotificationListSerializer, NotificationDetailSerializer, NotificationCreateSerializer,
    TodoItemListSerializer, TodoItemDetailSerializer, TodoItemCreateSerializer,
    NotificationSettingSerializer, NotificationLogSerializer,
    NotificationStatsSerializer, TodoStatsSerializer
)


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    queryset = NotificationTemplate.objects.filter(is_deleted=False)
    serializer_class = NotificationTemplateSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        notification_type = self.request.query_params.get('notification_type')
        is_active = self.request.query_params.get('is_active')
        
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('sort_order', 'code')


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return NotificationListSerializer
        elif self.action == 'retrieve':
            return NotificationDetailSerializer
        elif self.action == 'create':
            return NotificationCreateSerializer
        return NotificationListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        recipient = self.request.user
        
        queryset = queryset.filter(recipient=recipient)
        
        notification_type = self.request.query_params.get('notification_type')
        status = self.request.query_params.get('status')
        is_read = self.request.query_params.get('is_read')
        is_urgent = self.request.query_params.get('is_urgent')
        is_archived = self.request.query_params.get('is_archived')
        
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)
        if status:
            queryset = queryset.filter(status=status)
        if is_read is not None:
            queryset = queryset.filter(is_read=is_read.lower() == 'true')
        if is_urgent is not None:
            queryset = queryset.filter(is_urgent=is_urgent.lower() == 'true')
        if is_archived is not None:
            queryset = queryset.filter(is_archived=is_archived.lower() == 'true')
        else:
            queryset = queryset.filter(is_archived=False)
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_as_read(self, request, pk=None):
        notification = self.get_object()
        
        if notification.is_read:
            return Response(
                {'detail': '通知已经阅读'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        notification.mark_as_read()
        
        serializer = NotificationDetailSerializer(notification)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'], url_path='mark-all-read')
    def mark_all_as_read(self, request):
        notifications = Notification.objects.filter(
            recipient=request.user,
            is_read=False,
            is_deleted=False
        )
        
        count = notifications.update(is_read=True, read_at=timezone.now(), status=Notification.Status.READ)
        
        return Response({
            'message': f'已标记 {count} 条通知为已读',
            'count': count
        })
    
    @action(detail=True, methods=['post'], url_path='archive')
    def archive(self, request, pk=None):
        notification = self.get_object()
        
        notification.is_archived = True
        notification.save()
        
        serializer = NotificationDetailSerializer(notification)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='stats')
    def get_stats(self, request):
        user = request.user
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        total_notifications = Notification.objects.filter(
            recipient=user,
            is_deleted=False,
            is_archived=False
        ).count()
        
        unread_count = Notification.objects.filter(
            recipient=user,
            is_deleted=False,
            is_archived=False,
            is_read=False
        ).count()
        
        urgent_count = Notification.objects.filter(
            recipient=user,
            is_deleted=False,
            is_archived=False,
            is_urgent=True
        ).count()
        
        today_count = Notification.objects.filter(
            recipient=user,
            is_deleted=False,
            created_at__gte=today_start
        ).count()
        
        type_counts = {}
        for nt in NotificationTemplate.NotificationType.values:
            type_counts[nt] = Notification.objects.filter(
                recipient=user,
                is_deleted=False,
                is_archived=False,
                notification_type=nt
            ).count()
        
        stats = {
            'total_notifications': total_notifications,
            'unread_count': unread_count,
            'urgent_count': urgent_count,
            'today_count': today_count,
            'by_type': type_counts
        }
        
        return Response(stats)
    
    def send_notification(self, recipient, notification_type, title, content, context_data=None,
                          related_model=None, related_id=None, sender=None,
                          is_urgent=False, channel=None):
        if channel is None:
            channel = Notification.Channel.INTERNAL
        
        notification = Notification.objects.create(
            recipient=recipient,
            sender=sender,
            notification_type=notification_type,
            channel=channel,
            title=title,
            content=content,
            context_data=context_data or {},
            related_model=related_model,
            related_id=related_id,
            is_urgent=is_urgent,
            status=Notification.Status.PENDING
        )
        
        return notification


class TodoItemViewSet(viewsets.ModelViewSet):
    queryset = TodoItem.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return TodoItemListSerializer
        elif self.action == 'retrieve':
            return TodoItemDetailSerializer
        elif self.action == 'create':
            return TodoItemCreateSerializer
        return TodoItemListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        queryset = queryset.filter(assignee=user)
        
        status = self.request.query_params.get('status')
        priority = self.request.query_params.get('priority')
        todo_type = self.request.query_params.get('todo_type')
        related_model = self.request.query_params.get('related_model')
        is_overdue = self.request.query_params.get('is_overdue')
        
        if status:
            queryset = queryset.filter(status=status)
        if priority:
            queryset = queryset.filter(priority=priority)
        if todo_type:
            queryset = queryset.filter(todo_type__icontains=todo_type)
        if related_model:
            queryset = queryset.filter(related_model=related_model)
        if is_overdue is not None:
            if is_overdue.lower() == 'true':
                today = timezone.now().date()
                queryset = queryset.filter(
                    due_date__lt=today,
                    status__in=['pending', 'in_progress']
                )
            else:
                today = timezone.now().date()
                queryset = queryset.exclude(
                    due_date__lt=today,
                    status__in=['pending', 'in_progress']
                )
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'], url_path='start')
    def start_todo(self, request, pk=None):
        todo = self.get_object()
        
        if todo.status != TodoItem.Status.PENDING:
            return Response(
                {'detail': '只有待处理的待办才能开始'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        todo.mark_as_in_progress()
        
        serializer = TodoItemDetailSerializer(todo)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='complete')
    def complete_todo(self, request, pk=None):
        todo = self.get_object()
        
        if todo.status not in [TodoItem.Status.PENDING, TodoItem.Status.IN_PROGRESS]:
            return Response(
                {'detail': '待办状态不允许完成'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        comments = request.data.get('comments', '')
        
        todo.mark_as_completed(user=request.user, comments=comments)
        
        serializer = TodoItemDetailSerializer(todo)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel_todo(self, request, pk=None):
        todo = self.get_object()
        
        if todo.status not in [TodoItem.Status.PENDING, TodoItem.Status.IN_PROGRESS]:
            return Response(
                {'detail': '待办状态不允许取消'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        todo.status = TodoItem.Status.CANCELLED
        todo.save()
        
        serializer = TodoItemDetailSerializer(todo)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='stats')
    def get_stats(self, request):
        user = request.user
        today = timezone.now().date()
        
        total_todos = TodoItem.objects.filter(
            assignee=user,
            is_deleted=False
        ).count()
        
        pending_count = TodoItem.objects.filter(
            assignee=user,
            is_deleted=False,
            status=TodoItem.Status.PENDING
        ).count()
        
        in_progress_count = TodoItem.objects.filter(
            assignee=user,
            is_deleted=False,
            status=TodoItem.Status.IN_PROGRESS
        ).count()
        
        completed_count = TodoItem.objects.filter(
            assignee=user,
            is_deleted=False,
            status=TodoItem.Status.COMPLETED
        ).count()
        
        overdue_count = TodoItem.objects.filter(
            assignee=user,
            is_deleted=False,
            status__in=['pending', 'in_progress'],
            due_date__lt=today
        ).count()
        
        urgent_count = TodoItem.objects.filter(
            assignee=user,
            is_deleted=False,
            status__in=['pending', 'in_progress'],
            priority__in=['high', 'critical']
        ).count()
        
        stats = {
            'total_todos': total_todos,
            'pending_count': pending_count,
            'in_progress_count': in_progress_count,
            'completed_count': completed_count,
            'overdue_count': overdue_count,
            'urgent_count': urgent_count
        }
        
        return Response(stats)
    
    def create_todo(self, assignee, title, description=None, todo_type=None,
                    priority=None, due_date=None, due_time=None,
                    related_model=None, related_id=None, related_url=None,
                    creator=None):
        if priority is None:
            priority = TodoItem.Priority.MEDIUM
        
        todo = TodoItem.objects.create(
            assignee=assignee,
            creator=creator,
            title=title,
            description=description,
            todo_type=todo_type,
            priority=priority,
            due_date=due_date,
            due_time=due_time,
            related_model=related_model,
            related_id=related_id,
            related_url=related_url,
            status=TodoItem.Status.PENDING
        )
        
        return todo


class NotificationSettingViewSet(viewsets.ModelViewSet):
    queryset = NotificationSetting.objects.filter(is_deleted=False)
    serializer_class = NotificationSettingSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'put', 'patch', 'head']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(user=self.request.user)
    
    def list(self, request, *args, **kwargs):
        setting, created = NotificationSetting.objects.get_or_create(
            user=request.user
        )
        serializer = self.get_serializer(setting)
        return Response(serializer.data)
    
    def retrieve(self, request, *args, **kwargs):
        setting, created = NotificationSetting.objects.get_or_create(
            user=request.user
        )
        serializer = self.get_serializer(setting)
        return Response(serializer.data)


class NotificationLogViewSet(viewsets.ModelViewSet):
    queryset = NotificationLog.objects.filter(is_deleted=False)
    serializer_class = NotificationLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'head']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        notification_id = self.request.query_params.get('notification')
        recipient_id = self.request.query_params.get('recipient')
        channel = self.request.query_params.get('channel')
        is_success = self.request.query_params.get('is_success')
        
        if notification_id:
            queryset = queryset.filter(notification_id=notification_id)
        if recipient_id:
            queryset = queryset.filter(recipient_id=recipient_id)
        if channel:
            queryset = queryset.filter(channel=channel)
        if is_success is not None:
            queryset = queryset.filter(is_success=is_success.lower() == 'true')
        
        return queryset.order_by('-sent_at')


class NotificationService:
    @staticmethod
    def send_milestone_reminder(milestone, days_before=1):
        from apps.projects.models import Milestone
        
        notification_view = NotificationViewSet()
        
        title = f'里程碑提醒: {milestone.name}'
        content = f'里程碑 "{milestone.name}" 将于 {days_before} 天后截止。\n计划完成日期: {milestone.planned_date}'
        
        if milestone.project.project_manager:
            notification_view.send_notification(
                recipient=milestone.project.project_manager,
                notification_type=NotificationTemplate.NotificationType.MILESTONE,
                title=title,
                content=content,
                related_model='Milestone',
                related_id=milestone.id,
                is_urgent=True
            )
        
        for member in milestone.project.members.filter(is_active=True):
            notification_view.send_notification(
                recipient=member.user,
                notification_type=NotificationTemplate.NotificationType.MILESTONE,
                title=title,
                content=content,
                related_model='Milestone',
                related_id=milestone.id,
                is_urgent=False
            )
    
    @staticmethod
    def send_task_overdue_reminder(task):
        from apps.projects.models import Task
        
        notification_view = NotificationViewSet()
        
        title = f'任务逾期提醒: {task.name}'
        content = f'任务 "{task.name}" 已逾期。\n计划完成日期: {task.planned_end_date}'
        
        if task.assignee:
            notification_view.send_notification(
                recipient=task.assignee,
                notification_type=NotificationTemplate.NotificationType.TASK,
                title=title,
                content=content,
                related_model='Task',
                related_id=task.id,
                is_urgent=True
            )
        
        if task.project.project_manager:
            notification_view.send_notification(
                recipient=task.project.project_manager,
                notification_type=NotificationTemplate.NotificationType.TASK,
                title=f'任务逾期通知: {task.name}',
                content=f'成员 {task.assignee.username if task.assignee else "未知"} 的任务 "{task.name}" 已逾期。',
                related_model='Task',
                related_id=task.id,
                is_urgent=True
            )
    
    @staticmethod
    def send_deliverable_review_notification(deliverable):
        from apps.deliverables.models import Deliverable
        
        notification_view = NotificationViewSet()
        todo_view = TodoItemViewSet()
        
        title = f'交付物待审核: {deliverable.name}'
        content = f'交付物 "{deliverable.name}" (编号: {deliverable.code}) 等待您的审核。'
        
        if deliverable.project.project_manager:
            notification_view.send_notification(
                recipient=deliverable.project.project_manager,
                notification_type=NotificationTemplate.NotificationType.DELIVERABLE,
                title=title,
                content=content,
                related_model='Deliverable',
                related_id=deliverable.id,
                is_urgent=True
            )
            
            todo_view.create_todo(
                assignee=deliverable.project.project_manager,
                title=f'审核交付物: {deliverable.name}',
                description=f'请审核交付物 "{deliverable.name}"',
                todo_type='deliverable_review',
                priority=TodoItem.Priority.HIGH,
                due_date=timezone.now().date() + timedelta(days=3),
                related_model='Deliverable',
                related_id=deliverable.id
            )
    
    @staticmethod
    def send_budget_alert(project, budget, alert_type='warning'):
        from apps.budgets.models import ProjectBudget
        
        notification_view = NotificationViewSet()
        
        if alert_type == 'warning':
            title = f'预算预警: {project.name}'
            content = f'项目 "{project.name}" 的预算使用率已超过 80%。\n当前已使用: {project.budget_used}\n总预算: {project.budget_total}'
        else:
            title = f'预算超支警告: {project.name}'
            content = f'项目 "{project.name}" 的预算已超支！\n当前已使用: {project.budget_used}\n总预算: {project.budget_total}'
        
        if project.project_manager:
            notification_view.send_notification(
                recipient=project.project_manager,
                notification_type=NotificationTemplate.NotificationType.BUDGET,
                title=title,
                content=content,
                related_model='Project',
                related_id=project.id,
                is_urgent=(alert_type == 'critical')
            )
        
        if project.sponsor:
            notification_view.send_notification(
                recipient=project.sponsor,
                notification_type=NotificationTemplate.NotificationType.BUDGET,
                title=title,
                content=content,
                related_model='Project',
                related_id=project.id,
                is_urgent=True
            )
