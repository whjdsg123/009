from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from .models import (
    NotificationTemplate, Notification, TodoItem,
    NotificationSetting, NotificationLog
)
from apps.projects.models import Project, Milestone, Task
from apps.deliverables.models import Deliverable
from apps.budgets.models import ProjectBudget, Expenditure
from apps.resources.models import ResourceReservation
from apps.users.models import User
import threading


class NotificationService:
    """
    通知服务 - 核心通知功能
    """
    
    @staticmethod
    @transaction.atomic
    def create_notification(
        recipient,
        notification_type,
        title,
        content,
        sender=None,
        related_model=None,
        related_id=None,
        context_data=None,
        is_urgent=False,
        channel=None
    ):
        """
        创建通知
        """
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
        
        notification.mark_as_sent()
        
        return notification
    
    @staticmethod
    def send_internal_notification(recipient, title, content, **kwargs):
        """
        发送站内信
        """
        return NotificationService.create_notification(
            recipient=recipient,
            notification_type=kwargs.get('notification_type', NotificationTemplate.NotificationType.SYSTEM),
            title=title,
            content=content,
            channel=Notification.Channel.INTERNAL,
            **kwargs
        )
    
    @staticmethod
    def send_email_notification(recipient, title, content, **kwargs):
        """
        发送邮件通知
        """
        notification = NotificationService.create_notification(
            recipient=recipient,
            notification_type=kwargs.get('notification_type', NotificationTemplate.NotificationType.SYSTEM),
            title=title,
            content=content,
            channel=Notification.Channel.EMAIL,
            **kwargs
        )
        
        NotificationService._send_email_async(
            recipient.email if recipient.email else recipient.username,
            title,
            content
        )
        
        return notification
    
    @staticmethod
    def _send_email_async(to_email, subject, message):
        """
        异步发送邮件
        """
        def send_email():
            try:
                from django.core.mail import send_mail
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [to_email],
                    fail_silently=True
                )
            except Exception as e:
                print(f"邮件发送失败: {e}")
        
        thread = threading.Thread(target=send_email)
        thread.start()
    
    @staticmethod
    def notify_user(recipient, title, content, notification_type='system', **kwargs):
        """
        通知用户（多渠道）
        """
        try:
            notification_setting = NotificationSetting.objects.get(user=recipient)
        except NotificationSetting.DoesNotExist:
            notification_setting = NotificationSetting.objects.create(user=recipient)
        
        channels = []
        
        if notification_setting.enable_internal_notifications:
            channels.append(Notification.Channel.INTERNAL)
        
        if notification_setting.enable_email_notifications and recipient.email:
            channels.append(Notification.Channel.EMAIL)
        
        notifications = []
        for channel in channels:
            if channel == Notification.Channel.INTERNAL:
                notif = NotificationService.send_internal_notification(
                    recipient=recipient,
                    title=title,
                    content=content,
                    notification_type=notification_type,
                    **kwargs
                )
            else:
                notif = NotificationService.send_email_notification(
                    recipient=recipient,
                    title=title,
                    content=content,
                    notification_type=notification_type,
                    **kwargs
                )
            notifications.append(notif)
        
        return notifications


class TodoService:
    """
    待办事项服务
    """
    
    @staticmethod
    @transaction.atomic
    def create_todo(
        assignee,
        title,
        description='',
        todo_type=None,
        priority=None,
        due_date=None,
        due_time=None,
        related_model=None,
        related_id=None,
        related_url=None,
        creator=None
    ):
        """
        创建待办事项
        """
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
    
    @staticmethod
    def start_todo(todo):
        """
        开始待办
        """
        if todo.status != TodoItem.Status.PENDING:
            raise ValueError('只有待处理的待办才能开始')
        
        todo.mark_as_in_progress()
        return todo
    
    @staticmethod
    def complete_todo(todo, user=None, comments=''):
        """
        完成待办
        """
        if todo.status not in [TodoItem.Status.PENDING, TodoItem.Status.IN_PROGRESS]:
            raise ValueError('待办状态不允许完成')
        
        todo.mark_as_completed(user=user, comments=comments)
        return todo


class ReminderService:
    """
    提醒服务 - 定时催办核心功能
    """
    
    @staticmethod
    def check_milestone_reminders():
        """
        检查里程碑提醒
        """
        today = timezone.now().date()
        reminder_days = [1, 3, 7]
        
        results = []
        
        for days in reminder_days:
            target_date = today + timedelta(days=days)
            
            milestones = Milestone.objects.filter(
                is_deleted=False,
                is_completed=False,
                planned_date=target_date,
                notified=False
            ).select_related('project', 'project__project_manager')
            
            for milestone in milestones:
                title = f'里程碑提醒: {milestone.name}'
                content = (
                    f'里程碑 "{milestone.name}" 将于 {days} 天后截止。\n'
                    f'项目: {milestone.project.name}\n'
                    f'计划完成日期: {milestone.planned_date}'
                )
                
                if milestone.project.project_manager:
                    NotificationService.notify_user(
                        recipient=milestone.project.project_manager,
                        title=title,
                        content=content,
                        notification_type=NotificationTemplate.NotificationType.MILESTONE,
                        related_model='Milestone',
                        related_id=milestone.id,
                        is_urgent=True
                    )
                    
                    TodoService.create_todo(
                        assignee=milestone.project.project_manager,
                        title=f'关注里程碑: {milestone.name}',
                        description=f'里程碑 "{milestone.name}" 将于 {days} 天后截止',
                        todo_type='milestone_reminder',
                        priority=TodoItem.Priority.HIGH,
                        due_date=milestone.planned_date,
                        related_model='Milestone',
                        related_id=milestone.id,
                        creator=None
                    )
                
                milestone.notified = True
                milestone.save()
                
                results.append({
                    'type': 'milestone',
                    'milestone_id': milestone.id,
                    'days_before': days,
                    'notified': True
                })
        
        return results
    
    @staticmethod
    def check_task_overdue():
        """
        检查任务逾期
        """
        today = timezone.now().date()
        
        overdue_tasks = Task.objects.filter(
            is_deleted=False,
            status__in=['todo', 'in_progress', 'review'],
            planned_end_date__lt=today
        ).select_related('assignee', 'project')
        
        results = []
        
        for task in overdue_tasks:
            if not task.assignee:
                continue
            
            title = f'任务逾期提醒: {task.name}'
            content = (
                f'任务 "{task.name}" 已逾期。\n'
                f'项目: {task.project.name}\n'
                f'计划完成日期: {task.planned_end_date}\n'
                f'当前进度: {task.progress}%'
            )
            
            NotificationService.notify_user(
                recipient=task.assignee,
                title=title,
                content=content,
                notification_type=NotificationTemplate.NotificationType.TASK,
                related_model='Task',
                related_id=task.id,
                is_urgent=True
            )
            
            if task.project.project_manager:
                pm_title = f'成员任务逾期: {task.name}'
                pm_content = (
                    f'成员 {task.assignee.username} 的任务 "{task.name}" 已逾期。\n'
                    f'项目: {task.project.name}\n'
                    f'计划完成日期: {task.planned_end_date}'
                )
                
                NotificationService.notify_user(
                    recipient=task.project.project_manager,
                    title=pm_title,
                    content=pm_content,
                    notification_type=NotificationTemplate.NotificationType.TASK,
                    related_model='Task',
                    related_id=task.id,
                    is_urgent=True
                )
            
            results.append({
                'type': 'task_overdue',
                'task_id': task.id,
                'assignee_id': task.assignee.id if task.assignee else None,
                'overdue_days': (today - task.planned_end_date).days
            })
        
        return results
    
    @staticmethod
    def check_deliverable_review():
        """
        检查交付物待审
        """
        pending_deliverables = Deliverable.objects.filter(
            is_deleted=False,
            status='reviewing'
        ).select_related('project', 'project__project_manager')
        
        results = []
        
        for deliverable in pending_deliverables:
            if not deliverable.project.project_manager:
                continue
            
            waiting_hours = 0
            if deliverable.reviewed_at:
                waiting_hours = (timezone.now() - deliverable.reviewed_at).total_seconds() / 3600
            elif deliverable.submitted_at:
                waiting_hours = (timezone.now() - deliverable.submitted_at).total_seconds() / 3600
            
            if waiting_hours >= 24:
                title = f'交付物待审提醒: {deliverable.name}'
                content = (
                    f'交付物 "{deliverable.name}" 等待审核已超过 24 小时。\n'
                    f'项目: {deliverable.project.name}\n'
                    f'交付物编号: {deliverable.code}\n'
                    f'查重相似度: {deliverable.plagiarism_score}%'
                )
                
                NotificationService.notify_user(
                    recipient=deliverable.project.project_manager,
                    title=title,
                    content=content,
                    notification_type=NotificationTemplate.NotificationType.DELIVERABLE,
                    related_model='Deliverable',
                    related_id=deliverable.id,
                    is_urgent=True
                )
                
                TodoService.create_todo(
                    assignee=deliverable.project.project_manager,
                    title=f'审核交付物: {deliverable.name}',
                    description=f'交付物 "{deliverable.name}" 等待审核已超过 24 小时',
                    todo_type='deliverable_review',
                    priority=TodoItem.Priority.HIGH,
                    due_date=timezone.now().date() + timedelta(days=1),
                    related_model='Deliverable',
                    related_id=deliverable.id,
                    creator=None
                )
                
                results.append({
                    'type': 'deliverable_review',
                    'deliverable_id': deliverable.id,
                    'waiting_hours': round(waiting_hours, 2)
                })
        
        return results
    
    @staticmethod
    def check_budget_alerts():
        """
        检查预算预警
        """
        from apps.budgets.services import BudgetService
        
        projects = Project.objects.filter(
            is_deleted=False,
            status__in=['planning', 'executing', 'closing'],
            budget_total__gt=0
        )
        
        results = []
        
        for project in projects:
            alert_level, message = BudgetService.check_budget_alert(project)
            
            if alert_level:
                recipients = []
                if project.project_manager:
                    recipients.append(project.project_manager)
                if project.sponsor:
                    recipients.append(project.sponsor)
                
                for recipient in recipients:
                    title = f'预算预警: {project.name}'
                    
                    NotificationService.notify_user(
                        recipient=recipient,
                        title=title,
                        content=message,
                        notification_type=NotificationTemplate.NotificationType.BUDGET,
                        related_model='Project',
                        related_id=project.id,
                        is_urgent=(alert_level == 'critical')
                    )
                    
                    TodoService.create_todo(
                        assignee=recipient,
                        title=f'关注预算: {project.name}',
                        description=message,
                        todo_type='budget_alert',
                        priority=TodoItem.Priority.CRITICAL if alert_level == 'critical' else TodoItem.Priority.HIGH,
                        related_model='Project',
                        related_id=project.id,
                        creator=None
                    )
                
                results.append({
                    'type': 'budget_alert',
                    'project_id': project.id,
                    'alert_level': alert_level,
                    'usage_rate': round((project.budget_used / project.budget_total * 100), 2)
                })
        
        return results
    
    @staticmethod
    def check_resource_reservation_reminder():
        """
        检查资源预约提醒
        """
        now = timezone.now()
        one_hour_later = now + timedelta(hours=1)
        
        upcoming_reservations = ResourceReservation.objects.filter(
            is_deleted=False,
            status='confirmed',
            start_time__gte=now,
            start_time__lte=one_hour_later
        ).select_related('requester', 'resource')
        
        results = []
        
        for reservation in upcoming_reservations:
            title = f'资源预约提醒: {resource.name}'
            content = (
                f'您预约的资源 "{resource.name}" 将于 1 小时后开始使用。\n'
                f'预约开始时间: {reservation.start_time}\n'
                f'预约结束时间: {reservation.end_time}\n'
                f'请提前准备，使用前请扫描二维码开机。'
            )
            
            NotificationService.notify_user(
                recipient=reservation.requester,
                title=title,
                content=content,
                notification_type=NotificationTemplate.NotificationType.RESOURCE,
                related_model='ResourceReservation',
                related_id=reservation.id,
                is_urgent=False
            )
            
            results.append({
                'type': 'resource_reminder',
                'reservation_id': reservation.id,
                'resource_id': reservation.resource.id,
                'minutes_before': round((reservation.start_time - now).total_seconds() / 60)
            })
        
        return results
    
    @staticmethod
    def run_all_reminders():
        """
        执行所有提醒检查
        """
        results = {
            'milestone_reminders': ReminderService.check_milestone_reminders(),
            'task_overdue': ReminderService.check_task_overdue(),
            'deliverable_review': ReminderService.check_deliverable_review(),
            'budget_alerts': ReminderService.check_budget_alerts(),
            'resource_reminders': ReminderService.check_resource_reservation_reminder(),
            'run_at': timezone.now().isoformat()
        }
        
        return results


class ProjectNotificationService:
    """
    项目状态变更通知服务
    """
    
    @staticmethod
    def notify_project_status_change(project, old_status, new_status, user=None):
        """
        通知项目状态变更
        """
        status_names = {
            'draft': '草稿',
            'initiating': '立项中',
            'approved': '已批准',
            'planning': '计划中',
            'executing': '执行中',
            'closing': '收尾中',
            'completed': '已完成',
            'cancelled': '已取消'
        }
        
        title = f'项目状态变更: {project.name}'
        content = (
            f'项目 "{project.name}" 状态已从 "{status_names.get(old_status, old_status)}" 变更为 "{status_names.get(new_status, new_status)}"。\n'
            f'变更操作人: {user.username if user else "系统"}'
        )
        
        recipients = []
        if project.project_manager:
            recipients.append(project.project_manager)
        if project.sponsor:
            recipients.append(project.sponsor)
        
        for member in project.members.filter(is_active=True):
            if member.user not in recipients:
                recipients.append(member.user)
        
        for recipient in recipients:
            NotificationService.notify_user(
                recipient=recipient,
                title=title,
                content=content,
                notification_type=NotificationTemplate.NotificationType.PROJECT,
                related_model='Project',
                related_id=project.id,
                sender=user
            )
    
    @staticmethod
    def notify_task_assignment(task, assignee, assigner=None):
        """
        通知任务分配
        """
        title = f'新任务分配: {task.name}'
        content = (
            f'您被分配了新任务 "{task.name}"。\n'
            f'项目: {task.project.name}\n'
            f'计划开始日期: {task.planned_start_date}\n'
            f'计划完成日期: {task.planned_end_date}\n'
            f'预估工时: {task.estimated_hours} 小时\n'
            f'分配人: {assigner.username if assigner else "系统"}'
        )
        
        NotificationService.notify_user(
            recipient=assignee,
            title=title,
            content=content,
            notification_type=NotificationTemplate.NotificationType.TASK,
            related_model='Task',
            related_id=task.id,
            sender=assigner
        )
        
        TodoService.create_todo(
            assignee=assignee,
            title=f'处理任务: {task.name}',
            description=f'新任务分配: {task.name}',
            todo_type='task_assignment',
            priority=TodoItem.Priority.MEDIUM,
            due_date=task.planned_end_date,
            related_model='Task',
            related_id=task.id,
            creator=assigner
        )
    
    @staticmethod
    def notify_approval_request(instance, approver, request_type, requester=None):
        """
        通知审批请求
        """
        type_names = {
            'budget': '预算',
            'expenditure': '支出',
            'reservation': '资源预约',
            'deliverable': '交付物'
        }
        
        title = f'新审批请求: {type_names.get(request_type, request_type)}'
        content = (
            f'您有新的 {type_names.get(request_type, request_type)} 审批请求。\n'
            f'申请人: {requester.username if requester else "系统"}\n'
            f'请及时处理。'
        )
        
        NotificationService.notify_user(
            recipient=approver,
            title=title,
            content=content,
            notification_type=NotificationTemplate.NotificationType.APPROVAL,
            is_urgent=True,
            sender=requester
        )
        
        TodoService.create_todo(
            assignee=approver,
            title=f'审批请求: {type_names.get(request_type, request_type)}',
            description=content,
            todo_type='approval_request',
            priority=TodoItem.Priority.HIGH,
            due_date=timezone.now().date() + timedelta(days=3),
            creator=requester
        )
