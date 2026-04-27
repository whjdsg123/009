from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel, SoftDeleteManager
from apps.projects.models import Project, Task, ProjectPhase
from apps.users.models import User


class DeliverableType(BaseModel):
    name = models.CharField(max_length=100, verbose_name='交付物类型名称')
    code = models.CharField(max_length=50, unique=True, verbose_name='类型编码')
    description = models.TextField(blank=True, null=True, verbose_name='类型描述')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    sort_order = models.IntegerField(default=0, verbose_name='排序')

    class Meta:
        db_table = 'deliverable_type'
        verbose_name = '交付物类型'
        verbose_name_plural = '交付物类型管理'
        ordering = ['sort_order', 'code']

    def __str__(self):
        return self.name


class Deliverable(BaseModel):
    class Status(models.TextChoices):
        DRAFT = 'draft', '草稿'
        SUBMITTED = 'submitted', '已提交'
        CHECKING = 'checking', '查重中'
        CHECKED = 'checked', '查重完成'
        REVIEWING = 'reviewing', '审核中'
        APPROVED = 'approved', '已通过'
        REJECTED = 'rejected', '已驳回'
        PUBLISHED = 'published', '已入库'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='deliverables',
        verbose_name='所属项目'
    )
    phase = models.ForeignKey(
        ProjectPhase,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deliverables',
        verbose_name='所属阶段'
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deliverables',
        verbose_name='关联任务'
    )
    deliverable_type = models.ForeignKey(
        DeliverableType,
        on_delete=models.SET_NULL,
        null=True,
        related_name='deliverables',
        verbose_name='交付物类型'
    )
    
    name = models.CharField(max_length=200, verbose_name='交付物名称')
    code = models.CharField(max_length=50, unique=True, verbose_name='交付物编号')
    description = models.TextField(blank=True, null=True, verbose_name='描述')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='状态'
    )
    
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='submitted_deliverables',
        verbose_name='提交人'
    )
    submitted_at = models.DateTimeField(null=True, blank=True, verbose_name='提交时间')
    
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_deliverables',
        verbose_name='认领人'
    )
    assigned_at = models.DateTimeField(null=True, blank=True, verbose_name='认领时间')
    
    due_date = models.DateField(null=True, blank=True, verbose_name='截止日期')
    
    version = models.CharField(max_length=20, default='1.0', verbose_name='当前版本')
    is_latest = models.BooleanField(default=True, verbose_name='是否最新版本')
    
    plagiarism_check_status = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='查重状态'
    )
    plagiarism_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='查重相似度(%)'
    )
    plagiarism_checked_at = models.DateTimeField(null=True, blank=True, verbose_name='查重时间')
    
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_deliverables',
        verbose_name='审核人'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name='审核时间')
    review_comment = models.TextField(blank=True, null=True, verbose_name='审核意见')
    
    published_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='published_deliverables',
        verbose_name='入库人'
    )
    published_at = models.DateTimeField(null=True, blank=True, verbose_name='入库时间')
    
    tags = models.JSONField(default=list, verbose_name='标签')

    objects = SoftDeleteManager()

    class Meta:
        db_table = 'deliverable'
        verbose_name = '交付物'
        verbose_name_plural = '交付物管理'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.code} - {self.name}'

    @property
    def is_overdue(self):
        if self.due_date and self.status not in [self.Status.APPROVED, self.Status.PUBLISHED]:
            return timezone.now().date() > self.due_date
        return False


class DeliverableVersion(BaseModel):
    deliverable = models.ForeignKey(
        Deliverable,
        on_delete=models.CASCADE,
        related_name='versions',
        verbose_name='关联交付物'
    )
    version = models.CharField(max_length=20, verbose_name='版本号')
    is_current = models.BooleanField(default=False, verbose_name='是否当前版本')
    
    file = models.FileField(upload_to='deliverables/', verbose_name='文件')
    file_name = models.CharField(max_length=255, verbose_name='文件名')
    file_size = models.BigIntegerField(default=0, verbose_name='文件大小(字节)')
    file_type = models.CharField(max_length=100, blank=True, null=True, verbose_name='文件类型')
    file_hash = models.CharField(max_length=64, blank=True, null=True, verbose_name='文件哈希值')
    
    description = models.TextField(blank=True, null=True, verbose_name='版本说明')
    change_log = models.TextField(blank=True, null=True, verbose_name='变更记录')
    
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_versions',
        verbose_name='上传人'
    )
    
    plagiarism_check_status = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='查重状态'
    )
    plagiarism_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='查重相似度(%)'
    )
    plagiarism_checked_at = models.DateTimeField(null=True, blank=True, verbose_name='查重时间')
    plagiarism_report = models.TextField(blank=True, null=True, verbose_name='查重报告')

    class Meta:
        db_table = 'deliverable_version'
        verbose_name = '交付物版本'
        verbose_name_plural = '交付物版本管理'
        ordering = ['-created_at']
        unique_together = ['deliverable', 'version']

    def __str__(self):
        return f'{self.deliverable.code} v{self.version}'


class PlagiarismCheck(BaseModel):
    class Status(models.TextChoices):
        PENDING = 'pending', '待检查'
        RUNNING = 'running', '检查中'
        COMPLETED = 'completed', '检查完成'
        FAILED = 'failed', '检查失败'

    class CheckType(models.TextChoices):
        FULL = 'full', '全文比对'
        PARTIAL = 'partial', '部分比对'
        INTERNAL = 'internal', '内部库比对'
        EXTERNAL = 'external', '外部库比对'

    deliverable_version = models.ForeignKey(
        DeliverableVersion,
        on_delete=models.CASCADE,
        related_name='plagiarism_checks',
        verbose_name='关联版本'
    )
    deliverable = models.ForeignKey(
        Deliverable,
        on_delete=models.CASCADE,
        related_name='plagiarism_checks',
        verbose_name='关联交付物'
    )
    
    check_type = models.CharField(
        max_length=20,
        choices=CheckType.choices,
        default=CheckType.FULL,
        verbose_name='检查类型'
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='检查状态'
    )
    
    overall_similarity = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='总体相似度(%)'
    )
    text_similarity = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='文本相似度(%)'
    )
    code_similarity = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='代码相似度(%)'
    )
    image_similarity = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='图片相似度(%)'
    )
    
    matched_items = models.JSONField(default=list, verbose_name='匹配项列表')
    check_report = models.TextField(blank=True, null=True, verbose_name='详细检查报告')
    
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    error_message = models.TextField(blank=True, null=True, verbose_name='错误信息')
    
    is_pass = models.BooleanField(default=True, verbose_name='是否通过查重')
    threshold = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=30.00,
        verbose_name='查重阈值(%)'
    )

    class Meta:
        db_table = 'plagiarism_check'
        verbose_name = '查重记录'
        verbose_name_plural = '查重记录管理'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.deliverable.code} - {self.get_check_type_display()}'


class DeliverableReview(BaseModel):
    class Result(models.TextChoices):
        APPROVED = 'approved', '通过'
        REJECTED = 'rejected', '驳回'
        NEED_REVISION = 'need_revision', '需修改'

    deliverable = models.ForeignKey(
        Deliverable,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='关联交付物'
    )
    deliverable_version = models.ForeignKey(
        DeliverableVersion,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='关联版本'
    )
    
    reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='deliverable_reviews',
        verbose_name='审核人'
    )
    
    result = models.CharField(
        max_length=20,
        choices=Result.choices,
        verbose_name='审核结果'
    )
    comment = models.TextField(verbose_name='审核意见')
    suggestion = models.TextField(blank=True, null=True, verbose_name='修改建议')
    
    reviewed_at = models.DateTimeField(default=timezone.now, verbose_name='审核时间')
    
    is_final = models.BooleanField(default=False, verbose_name='是否最终审核')
    next_reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pending_reviews',
        verbose_name='下一位审核人'
    )

    class Meta:
        db_table = 'deliverable_review'
        verbose_name = '交付物审核'
        verbose_name_plural = '交付物审核记录'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.deliverable.code} - {self.reviewer.username} - {self.get_result_display()}'


class DeliverableClaim(BaseModel):
    class Status(models.TextChoices):
        PENDING = 'pending', '待认领'
        CLAIMED = 'claimed', '已认领'
        COMPLETED = 'completed', '已完成'
        RELEASED = 'released', '已释放'

    deliverable = models.OneToOneField(
        Deliverable,
        on_delete=models.CASCADE,
        related_name='claim',
        verbose_name='关联交付物'
    )
    
    claimed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='claimed_deliverables',
        verbose_name='认领人'
    )
    claimed_at = models.DateTimeField(null=True, blank=True, verbose_name='认领时间')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='状态'
    )
    
    estimated_completion_date = models.DateField(null=True, blank=True, verbose_name='预计完成日期')
    actual_completion_date = models.DateField(null=True, blank=True, verbose_name='实际完成日期')
    
    notes = models.TextField(blank=True, null=True, verbose_name='备注')
    release_reason = models.TextField(blank=True, null=True, verbose_name='释放原因')
    released_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='released_claims',
        verbose_name='释放操作人'
    )
    released_at = models.DateTimeField(null=True, blank=True, verbose_name='释放时间')

    class Meta:
        db_table = 'deliverable_claim'
        verbose_name = '交付物认领'
        verbose_name_plural = '交付物认领管理'

    def __str__(self):
        return f'{self.deliverable.code} - {self.claimed_by.username if self.claimed_by else "未认领"}'
