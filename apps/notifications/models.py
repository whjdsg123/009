from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel
from apps.users.models import User


class NotificationTemplate(BaseModel):
    class NotificationType(models.TextChoices):
        SYSTEM = 'system', '系统通知'
        PROJECT = 'project', '项目通知'
        TASK = 'task', '任务通知'
        MILESTONE = 'milestone', '里程碑通知'
        DELIVERABLE = 'deliverable', '交付物通知'
        BUDGET = 'budget', '预算通知'
        RESOURCE = 'resource', '资源通知'
        APPROVAL = 'approval', '审批通知'
        REMINDER = 'reminder', '提醒通知'

    class Channel(models.TextChoices):
        INTERNAL = 'internal', '站内信'
        EMAIL = 'email', '邮件'
        SMS = 'sms', '短信'
        ALL = 'all', '全部渠道'

    name = models.CharField(max_length=100, verbose_name='模板名称')
    code = models.CharField(max_length=50, unique=True, verbose_name='模板编码')
    notification_type = models.CharField(
        max_length=20,
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM,
        verbose_name='通知类型'
    )
    
    title_template = models.CharField(max_length=255, verbose_name='标题模板')
    content_template = models.TextField(verbose_name='内容模板')
    variables = models.JSONField(default=list, verbose_name='可用变量列表')
    
    default_channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
        default=Channel.INTERNAL,
        verbose_name='默认发送渠道'
    )
    
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    is_urgent = models.BooleanField(default=False, verbose_name='是否紧急')
    sort_order = models.IntegerField(default=0, verbose_name='排序')

    class Meta:
        db_table = 'notification_template'
        verbose_name = '通知模板'
        verbose_name_plural = '通知模板管理'
        ordering = ['sort_order', 'code']

    def __str__(self):
        return f'{self.code} - {self.name}'

    def render_title(self, context: dict):
        title = self.title_template
        for key, value in context.items():
            placeholder = f'{{{key}}}'
            if placeholder in title:
                title = title.replace(placeholder, str(value))
        return title

    def render_content(self, context: dict):
        content = self.content_template
        for key, value in context.items():
            placeholder = f'{{{key}}}'
            if placeholder in content:
                content = content.replace(placeholder, str(value))
        return content


class Notification(BaseModel):
    class Status(models.TextChoices):
        PENDING = 'pending', '待发送'
        SENT = 'sent', '已发送'
        READ = 'read', '已读'
        FAILED = 'failed', '发送失败'
        CANCELLED = 'cancelled', '已取消'

    class Channel(models.TextChoices):
        INTERNAL = 'internal', '站内信'
        EMAIL = 'email', '邮件'
        SMS = 'sms', '短信'

    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='接收人'
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        verbose_name='发送人'
    )
    
    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
        verbose_name='关联模板'
    )
    
    notification_type = models.CharField(
        max_length=20,
        choices=NotificationTemplate.NotificationType.choices,
        default=NotificationTemplate.NotificationType.SYSTEM,
        verbose_name='通知类型'
    )
    channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
        default=Channel.INTERNAL,
        verbose_name='发送渠道'
    )
    
    title = models.CharField(max_length=255, verbose_name='通知标题')
    content = models.TextField(verbose_name='通知内容')
    context_data = models.JSONField(default=dict, verbose_name='上下文数据')
    
    related_model = models.CharField(max_length=100, blank=True, null=True, verbose_name='关联模型')
    related_id = models.BigIntegerField(null=True, blank=True, verbose_name='关联记录ID')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='状态'
    )
    
    scheduled_at = models.DateTimeField(null=True, blank=True, verbose_name='计划发送时间')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='发送时间')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='阅读时间')
    
    is_urgent = models.BooleanField(default=False, verbose_name='是否紧急')
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    is_archived = models.BooleanField(default=False, verbose_name='是否已归档')
    
    error_message = models.TextField(blank=True, null=True, verbose_name='错误信息')
    retry_count = models.IntegerField(default=0, verbose_name='重试次数')

    class Meta:
        db_table = 'notification'
        verbose_name = '通知'
        verbose_name_plural = '通知管理'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.recipient.username} - {self.title}'

    def mark_as_read(self):
        self.is_read = True
        self.read_at = timezone.now()
        self.status = self.Status.READ
        self.save()

    def mark_as_sent(self):
        self.status = self.Status.SENT
        self.sent_at = timezone.now()
        self.save()

    def mark_as_failed(self, error_message):
        self.status = self.Status.FAILED
        self.error_message = error_message
        self.retry_count += 1
        self.save()


class TodoItem(BaseModel):
    class Status(models.TextChoices):
        PENDING = 'pending', '待处理'
        IN_PROGRESS = 'in_progress', '处理中'
        COMPLETED = 'completed', '已完成'
        CANCELLED = 'cancelled', '已取消'
        EXPIRED = 'expired', '已过期'

    class Priority(models.TextChoices):
        LOW = 'low', '低'
        MEDIUM = 'medium', '中'
        HIGH = 'high', '高'
        CRITICAL = 'critical', '紧急'

    assignee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='todo_items',
        verbose_name='负责人'
    )
    creator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_todos',
        verbose_name='创建人'
    )
    
    title = models.CharField(max_length=200, verbose_name='待办标题')
    description = models.TextField(blank=True, null=True, verbose_name='待办描述')
    
    todo_type = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='待办类型'
    )
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='状态'
    )
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name='优先级'
    )
    
    related_model = models.CharField(max_length=100, blank=True, null=True, verbose_name='关联模型')
    related_id = models.BigIntegerField(null=True, blank=True, verbose_name='关联记录ID')
    related_url = models.CharField(max_length=500, blank=True, null=True, verbose_name='关联页面URL')
    
    due_date = models.DateField(null=True, blank=True, verbose_name='截止日期')
    due_time = models.TimeField(null=True, blank=True, verbose_name='截止时间')
    
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始处理时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    completed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='completed_todos',
        verbose_name='完成人'
    )
    
    reminder_sent = models.BooleanField(default=False, verbose_name='是否已发送提醒')
    reminder_count = models.IntegerField(default=0, verbose_name='提醒次数')
    last_reminder_at = models.DateTimeField(null=True, blank=True, verbose_name='上次提醒时间')
    
    comments = models.TextField(blank=True, null=True, verbose_name='备注')

    class Meta:
        db_table = 'todo_item'
        verbose_name = '待办事项'
        verbose_name_plural = '待办事项管理'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.assignee.username} - {self.title}'

    @property
    def is_overdue(self):
        if self.due_date and self.status not in [self.Status.COMPLETED, self.Status.CANCELLED]:
            if self.due_time:
                due_datetime = timezone.datetime.combine(self.due_date, self.due_time)
            else:
                due_datetime = timezone.datetime.combine(self.due_date, timezone.datetime.min.time())
            
            due_datetime = timezone.make_aware(due_datetime)
            return timezone.now() > due_datetime
        return False

    def mark_as_in_progress(self):
        self.status = self.Status.IN_PROGRESS
        self.started_at = timezone.now()
        self.save()

    def mark_as_completed(self, user=None, comments=None):
        self.status = self.Status.COMPLETED
        self.completed_at = timezone.now()
        if user:
            self.completed_by = user
        if comments:
            self.comments = comments
        self.save()


class NotificationSetting(BaseModel):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='notification_settings',
        verbose_name='用户'
    )
    
    enable_internal_notifications = models.BooleanField(default=True, verbose_name='启用站内信通知')
    enable_email_notifications = models.BooleanField(default=True, verbose_name='启用邮件通知')
    enable_sms_notifications = models.BooleanField(default=False, verbose_name='启用短信通知')
    
    enable_project_updates = models.BooleanField(default=True, verbose_name='项目更新通知')
    enable_task_updates = models.BooleanField(default=True, verbose_name='任务更新通知')
    enable_milestone_reminders = models.BooleanField(default=True, verbose_name='里程碑提醒')
    enable_deliverable_alerts = models.BooleanField(default=True, verbose_name='交付物审核通知')
    enable_budget_alerts = models.BooleanField(default=True, verbose_name='预算预警通知')
    enable_resource_alerts = models.BooleanField(default=True, verbose_name='资源预约通知')
    enable_approval_requests = models.BooleanField(default=True, verbose_name='审批请求通知')
    
    work_hours_start = models.TimeField(default='09:00', verbose_name='工作开始时间')
    work_hours_end = models.TimeField(default='18:00', verbose_name='工作结束时间')
    only_work_hours = models.BooleanField(default=False, verbose_name='仅工作时间发送')
    
    do_not_disturb_start = models.TimeField(default='22:00', verbose_name='免打扰开始时间')
    do_not_disturb_end = models.TimeField(default='07:00', verbose_name='免打扰结束时间')
    enable_do_not_disturb = models.BooleanField(default=False, verbose_name='启用免打扰')
    
    reminder_days_before = models.JSONField(
        default=list,
        verbose_name='提前提醒天数'
    )

    class Meta:
        db_table = 'notification_setting'
        verbose_name = '通知设置'
        verbose_name_plural = '通知设置管理'

    def __str__(self):
        return f'{self.user.username} 的通知设置'


class NotificationLog(BaseModel):
    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name='send_logs',
        verbose_name='关联通知'
    )
    
    channel = models.CharField(
        max_length=20,
        choices=Notification.Channel.choices,
        verbose_name='发送渠道'
    )
    
    sent_at = models.DateTimeField(default=timezone.now, verbose_name='发送时间')
    recipient = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='notification_logs',
        verbose_name='接收人'
    )
    recipient_email = models.CharField(max_length=255, blank=True, null=True, verbose_name='接收邮箱')
    recipient_phone = models.CharField(max_length=50, blank=True, null=True, verbose_name='接收手机号')
    
    is_success = models.BooleanField(default=True, verbose_name='是否发送成功')
    error_message = models.TextField(blank=True, null=True, verbose_name='错误信息')
    
    provider_response = models.TextField(blank=True, null=True, verbose_name='服务商响应')
    message_id = models.CharField(max_length=255, blank=True, null=True, verbose_name='消息ID')

    class Meta:
        db_table = 'notification_log'
        verbose_name = '通知发送日志'
        verbose_name_plural = '通知发送日志'
        ordering = ['-sent_at']

    def __str__(self):
        return f'{self.get_channel_display()} - {"成功" if self.is_success else "失败"}'
