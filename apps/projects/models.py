from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel, SoftDeleteManager
from apps.users.models import User


class Project(BaseModel):
    class Status(models.TextChoices):
        DRAFT = 'draft', '草稿'
        INITIATING = 'initiating', '立项中'
        APPROVED = 'approved', '已批准'
        PLANNING = 'planning', '计划中'
        EXECUTING = 'executing', '执行中'
        CLOSING = 'closing', '收尾中'
        COMPLETED = 'completed', '已完成'
        CANCELLED = 'cancelled', '已取消'
        SUSPENDED = 'suspended', '已暂停'

    class Priority(models.TextChoices):
        LOW = 'low', '低'
        MEDIUM = 'medium', '中'
        HIGH = 'high', '高'
        CRITICAL = 'critical', '紧急'

    name = models.CharField(max_length=200, verbose_name='项目名称')
    code = models.CharField(max_length=50, unique=True, verbose_name='项目编号')
    description = models.TextField(blank=True, null=True, verbose_name='项目描述')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='项目状态'
    )
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name='优先级'
    )
    
    project_manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='managed_projects',
        verbose_name='项目经理'
    )
    sponsor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sponsored_projects',
        verbose_name='项目发起人'
    )
    
    planned_start_date = models.DateField(null=True, blank=True, verbose_name='计划开始日期')
    planned_end_date = models.DateField(null=True, blank=True, verbose_name='计划结束日期')
    actual_start_date = models.DateField(null=True, blank=True, verbose_name='实际开始日期')
    actual_end_date = models.DateField(null=True, blank=True, verbose_name='实际结束日期')
    
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name='所属部门')
    category = models.CharField(max_length=50, blank=True, null=True, verbose_name='项目分类')
    tags = models.JSONField(default=list, verbose_name='标签')
    budget_total = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='项目总预算'
    )
    budget_used = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='已使用预算'
    )
    progress = models.IntegerField(default=0, verbose_name='进度百分比')
    risk_level = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='风险等级'
    )
    
    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        db_table = 'project'
        verbose_name = '项目'
        verbose_name_plural = '项目管理'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.code} - {self.name}'

    @property
    def is_overdue(self):
        if self.planned_end_date and not self.actual_end_date:
            return timezone.now().date() > self.planned_end_date
        return False

    @property
    def budget_remaining(self):
        return self.budget_total - self.budget_used


class ProjectPhase(BaseModel):
    class PhaseType(models.TextChoices):
        INITIATION = 'initiation', '立项阶段'
        PLANNING = 'planning', '计划阶段'
        EXECUTION = 'execution', '执行阶段'
        CLOSING = 'closing', '收尾阶段'

    class Status(models.TextChoices):
        PENDING = 'pending', '待开始'
        IN_PROGRESS = 'in_progress', '进行中'
        COMPLETED = 'completed', '已完成'
        APPROVED = 'approved', '已批准'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='phases',
        verbose_name='所属项目'
    )
    phase_type = models.CharField(
        max_length=20,
        choices=PhaseType.choices,
        verbose_name='阶段类型'
    )
    name = models.CharField(max_length=100, verbose_name='阶段名称')
    description = models.TextField(blank=True, null=True, verbose_name='阶段描述')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='阶段状态'
    )
    
    planned_start_date = models.DateField(null=True, blank=True, verbose_name='计划开始日期')
    planned_end_date = models.DateField(null=True, blank=True, verbose_name='计划结束日期')
    actual_start_date = models.DateField(null=True, blank=True, verbose_name='实际开始日期')
    actual_end_date = models.DateField(null=True, blank=True, verbose_name='实际结束日期')
    
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='approved_phases',
        verbose_name='审批人'
    )
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='审批时间')
    approval_comment = models.TextField(blank=True, null=True, verbose_name='审批意见')
    
    sequence = models.IntegerField(default=0, verbose_name='排序')

    class Meta:
        db_table = 'project_phase'
        verbose_name = '项目阶段'
        verbose_name_plural = '项目阶段'
        ordering = ['sequence', 'id']
        unique_together = ['project', 'phase_type']

    def __str__(self):
        return f'{self.project.name} - {self.name}'


class Milestone(BaseModel):
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='milestones',
        verbose_name='所属项目'
    )
    phase = models.ForeignKey(
        ProjectPhase,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='milestones',
        verbose_name='所属阶段'
    )
    name = models.CharField(max_length=100, verbose_name='里程碑名称')
    description = models.TextField(blank=True, null=True, verbose_name='描述')
    planned_date = models.DateField(verbose_name='计划完成日期')
    actual_date = models.DateField(null=True, blank=True, verbose_name='实际完成日期')
    is_completed = models.BooleanField(default=False, verbose_name='是否完成')
    completed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='completed_milestones',
        verbose_name='完成人'
    )
    notified = models.BooleanField(default=False, verbose_name='是否已通知')

    class Meta:
        db_table = 'milestone'
        verbose_name = '里程碑'
        verbose_name_plural = '里程碑管理'
        ordering = ['planned_date']

    def __str__(self):
        return f'{self.project.code} - {self.name}'

    @property
    def is_overdue(self):
        if not self.is_completed:
            return timezone.now().date() > self.planned_date
        return False


class Task(BaseModel):
    class Status(models.TextChoices):
        TODO = 'todo', '待办'
        IN_PROGRESS = 'in_progress', '进行中'
        REVIEW = 'review', '审核中'
        COMPLETED = 'completed', '已完成'
        CANCELLED = 'cancelled', '已取消'

    class Priority(models.TextChoices):
        LOW = 'low', '低'
        MEDIUM = 'medium', '中'
        HIGH = 'high', '高'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='所属项目'
    )
    phase = models.ForeignKey(
        ProjectPhase,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks',
        verbose_name='所属阶段'
    )
    parent_task = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sub_tasks',
        verbose_name='父任务'
    )
    assignee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks',
        verbose_name='负责人'
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_tasks',
        verbose_name='创建人'
    )
    
    name = models.CharField(max_length=200, verbose_name='任务名称')
    description = models.TextField(blank=True, null=True, verbose_name='任务描述')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
        verbose_name='任务状态'
    )
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name='优先级'
    )
    
    planned_start_date = models.DateField(null=True, blank=True, verbose_name='计划开始日期')
    planned_end_date = models.DateField(null=True, blank=True, verbose_name='计划结束日期')
    actual_start_date = models.DateField(null=True, blank=True, verbose_name='实际开始日期')
    actual_end_date = models.DateField(null=True, blank=True, verbose_name='实际结束日期')
    estimated_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='预估工时(小时)'
    )
    actual_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='实际工时(小时)'
    )
    
    progress = models.IntegerField(default=0, verbose_name='进度百分比')
    tags = models.JSONField(default=list, verbose_name='标签')

    class Meta:
        db_table = 'task'
        verbose_name = '任务'
        verbose_name_plural = '任务管理'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def is_overdue(self):
        if self.planned_end_date and self.status not in [self.Status.COMPLETED, self.Status.CANCELLED]:
            return timezone.now().date() > self.planned_end_date
        return False


class ProjectMember(BaseModel):
    class Role(models.TextChoices):
        PM = 'pm', '项目经理'
        DEV = 'dev', '开发人员'
        TEST = 'test', '测试人员'
        DESIGNER = 'designer', '设计师'
        QA = 'qa', '质量保证'
        OTHER = 'other', '其他'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='members',
        verbose_name='所属项目'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='project_memberships',
        verbose_name='成员'
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.OTHER,
        verbose_name='项目角色'
    )
    join_date = models.DateField(null=True, blank=True, verbose_name='加入日期')
    assigned_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='分配工时'
    )
    is_active = models.BooleanField(default=True, verbose_name='是否活跃')

    class Meta:
        db_table = 'project_member'
        verbose_name = '项目成员'
        verbose_name_plural = '项目成员'
        unique_together = ['project', 'user']

    def __str__(self):
        return f'{self.project.name} - {self.user.username}'


class ProjectDocument(BaseModel):
    class DocumentType(models.TextChoices):
        REQUIREMENT = 'requirement', '需求文档'
        DESIGN = 'design', '设计文档'
        PLAN = 'plan', '计划文档'
        REPORT = 'report', '报告文档'
        CONTRACT = 'contract', '合同文档'
        OTHER = 'other', '其他文档'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='documents',
        verbose_name='所属项目'
    )
    phase = models.ForeignKey(
        ProjectPhase,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents',
        verbose_name='所属阶段'
    )
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_documents',
        verbose_name='上传人'
    )
    
    name = models.CharField(max_length=200, verbose_name='文档名称')
    document_type = models.CharField(
        max_length=20,
        choices=DocumentType.choices,
        default=DocumentType.OTHER,
        verbose_name='文档类型'
    )
    description = models.TextField(blank=True, null=True, verbose_name='文档描述')
    file = models.FileField(upload_to='project_documents/', verbose_name='文件')
    file_size = models.BigIntegerField(default=0, verbose_name='文件大小(字节)')
    file_hash = models.CharField(max_length=64, blank=True, null=True, verbose_name='文件哈希')
    version = models.CharField(max_length=20, default='1.0', verbose_name='版本号')
    is_approved = models.BooleanField(default=False, verbose_name='是否已审批')
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_documents',
        verbose_name='审批人'
    )
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='审批时间')

    class Meta:
        db_table = 'project_document'
        verbose_name = '项目文档'
        verbose_name_plural = '项目文档管理'
        ordering = ['-created_at']

    def __str__(self):
        return self.name
