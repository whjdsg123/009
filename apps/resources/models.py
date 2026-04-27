from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel, SoftDeleteManager
from apps.users.models import User, Role


class ResourcePool(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = 'active', '正常'
        MAINTENANCE = 'maintenance', '维护中'
        INACTIVE = 'inactive', '停用'

    name = models.CharField(max_length=100, verbose_name='资源池名称')
    code = models.CharField(max_length=50, unique=True, verbose_name='资源池编码')
    description = models.TextField(blank=True, null=True, verbose_name='描述')
    
    location = models.CharField(max_length=200, blank=True, null=True, verbose_name='位置')
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name='所属部门')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name='状态'
    )
    
    manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='managed_pools',
        verbose_name='资源池管理员'
    )
    
    max_concurrent_reservations = models.IntegerField(
        default=0,
        verbose_name='最大并发预约数(0表示不限)'
    )
    max_reservation_hours = models.IntegerField(
        default=0,
        verbose_name='最长预约时长(小时,0表示不限)'
    )
    advance_booking_days = models.IntegerField(
        default=30,
        verbose_name='可提前预约天数'
    )
    
    tags = models.JSONField(default=list, verbose_name='标签')

    objects = SoftDeleteManager()

    class Meta:
        db_table = 'resource_pool'
        verbose_name = '资源池'
        verbose_name_plural = '资源池管理'
        ordering = ['code']

    def __str__(self):
        return f'{self.code} - {self.name}'


class ResourceType(BaseModel):
    class Category(models.TextChoices):
        SERVER = 'server', '服务器'
        TEST_EQUIPMENT = 'test_equipment', '测试设备'
        SOFTWARE = 'software', '软件授权'
        LAB = 'lab', '实验室'
        OTHER = 'other', '其他'

    name = models.CharField(max_length=100, verbose_name='资源类型名称')
    code = models.CharField(max_length=50, unique=True, verbose_name='类型编码')
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER,
        verbose_name='资源类别'
    )
    description = models.TextField(blank=True, null=True, verbose_name='描述')
    
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    sort_order = models.IntegerField(default=0, verbose_name='排序')

    class Meta:
        db_table = 'resource_type'
        verbose_name = '资源类型'
        verbose_name_plural = '资源类型管理'
        ordering = ['sort_order', 'code']

    def __str__(self):
        return self.name


class Resource(BaseModel):
    class Status(models.TextChoices):
        AVAILABLE = 'available', '可用'
        RESERVED = 'reserved', '已预约'
        IN_USE = 'in_use', '使用中'
        MAINTENANCE = 'maintenance', '维护中'
        BROKEN = 'broken', '故障'
        INACTIVE = 'inactive', '停用'

    resource_pool = models.ForeignKey(
        ResourcePool,
        on_delete=models.SET_NULL,
        null=True,
        related_name='resources',
        verbose_name='所属资源池'
    )
    resource_type = models.ForeignKey(
        ResourceType,
        on_delete=models.SET_NULL,
        null=True,
        related_name='resources',
        verbose_name='资源类型'
    )
    
    name = models.CharField(max_length=200, verbose_name='资源名称')
    code = models.CharField(max_length=50, unique=True, verbose_name='资源编号')
    description = models.TextField(blank=True, null=True, verbose_name='描述')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
        verbose_name='状态'
    )
    
    location = models.CharField(max_length=200, blank=True, null=True, verbose_name='位置')
    rack_position = models.CharField(max_length=50, blank=True, null=True, verbose_name='机架位置')
    
    ip_address = models.CharField(max_length=50, blank=True, null=True, verbose_name='IP地址')
    mac_address = models.CharField(max_length=50, blank=True, null=True, verbose_name='MAC地址')
    hostname = models.CharField(max_length=100, blank=True, null=True, verbose_name='主机名')
    
    qr_code = models.CharField(max_length=255, blank=True, null=True, verbose_name='二维码标识')
    serial_number = models.CharField(max_length=100, blank=True, null=True, verbose_name='序列号')
    asset_number = models.CharField(max_length=100, blank=True, null=True, verbose_name='资产编号')
    
    specifications = models.JSONField(default=dict, verbose_name='规格配置')
    tags = models.JSONField(default=list, verbose_name='标签')
    
    purchase_date = models.DateField(null=True, blank=True, verbose_name='采购日期')
    warranty_expiry = models.DateField(null=True, blank=True, verbose_name='保修到期日期')
    
    total_usage_hours = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='累计使用时长(小时)'
    )
    last_maintenance_date = models.DateField(null=True, blank=True, verbose_name='上次维护日期')
    next_maintenance_date = models.DateField(null=True, blank=True, verbose_name='下次维护日期')

    objects = SoftDeleteManager()

    class Meta:
        db_table = 'resource'
        verbose_name = '资源'
        verbose_name_plural = '资源管理'
        ordering = ['resource_pool', 'code']

    def __str__(self):
        return f'{self.code} - {self.name}'

    def is_available(self, start_time, end_time):
        overlapping_reservations = self.reservations.filter(
            status__in=['pending', 'confirmed', 'in_use'],
            start_time__lt=end_time,
            end_time__gt=start_time,
            is_deleted=False
        )
        return not overlapping_reservations.exists()


class ReservationRule(BaseModel):
    resource_pool = models.ForeignKey(
        ResourcePool,
        on_delete=models.CASCADE,
        related_name='reservation_rules',
        verbose_name='所属资源池'
    )
    resource_type = models.ForeignKey(
        ResourceType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservation_rules',
        verbose_name='资源类型'
    )
    allowed_role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='reservation_rules',
        verbose_name='允许角色'
    )
    
    max_reservation_hours = models.IntegerField(
        default=0,
        verbose_name='最大预约时长(小时,0表示不限)'
    )
    max_concurrent_reservations = models.IntegerField(
        default=1,
        verbose_name='最大并发预约数'
    )
    advance_booking_days = models.IntegerField(
        default=7,
        verbose_name='可提前预约天数'
    )
    requires_approval = models.BooleanField(default=False, verbose_name='是否需要审批')
    approval_role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approval_rules',
        verbose_name='审批角色'
    )
    
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    priority = models.IntegerField(default=0, verbose_name='优先级')

    class Meta:
        db_table = 'reservation_rule'
        verbose_name = '预约规则'
        verbose_name_plural = '预约规则管理'
        ordering = ['priority', '-id']

    def __str__(self):
        return f'{self.resource_pool.name} - {self.allowed_role.name}'


class ResourceReservation(BaseModel):
    class Status(models.TextChoices):
        DRAFT = 'draft', '草稿'
        PENDING = 'pending', '待审批'
        CONFIRMED = 'confirmed', '已确认'
        IN_USE = 'in_use', '使用中'
        COMPLETED = 'completed', '已完成'
        CANCELLED = 'cancelled', '已取消'
        REJECTED = 'rejected', '已拒绝'
        EXPIRED = 'expired', '已过期'

    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='reservations',
        verbose_name='关联资源'
    )
    resource_pool = models.ForeignKey(
        ResourcePool,
        on_delete=models.SET_NULL,
        null=True,
        related_name='reservations',
        verbose_name='所属资源池'
    )
    
    reservation_no = models.CharField(max_length=50, unique=True, verbose_name='预约单号')
    title = models.CharField(max_length=200, verbose_name='预约标题')
    description = models.TextField(blank=True, null=True, verbose_name='预约说明')
    
    requester = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='requested_reservations',
        verbose_name='申请人'
    )
    
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(verbose_name='结束时间')
    
    actual_start_time = models.DateTimeField(null=True, blank=True, verbose_name='实际开始时间')
    actual_end_time = models.DateTimeField(null=True, blank=True, verbose_name='实际结束时间')
    actual_usage_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='实际使用时长(小时)'
    )
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='状态'
    )
    
    requires_approval = models.BooleanField(default=False, verbose_name='是否需要审批')
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_reservations',
        verbose_name='审批人'
    )
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='审批时间')
    approval_comment = models.TextField(blank=True, null=True, verbose_name='审批意见')
    
    qr_scanned = models.BooleanField(default=False, verbose_name='是否已扫码')
    scanned_at = models.DateTimeField(null=True, blank=True, verbose_name='扫码时间')
    scan_device = models.CharField(max_length=100, blank=True, null=True, verbose_name='扫码设备')
    
    power_on_time = models.DateTimeField(null=True, blank=True, verbose_name='开机时间')
    power_off_time = models.DateTimeField(null=True, blank=True, verbose_name='关机时间')
    
    usage_log = models.TextField(blank=True, null=True, verbose_name='使用日志')
    issues_reported = models.TextField(blank=True, null=True, verbose_name='问题报告')

    objects = SoftDeleteManager()

    class Meta:
        db_table = 'resource_reservation'
        verbose_name = '资源预约'
        verbose_name_plural = '资源预约管理'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.reservation_no} - {self.title}'

    @property
    def scheduled_duration_hours(self):
        if self.start_time and self.end_time:
            delta = self.end_time - self.start_time
            return round(delta.total_seconds() / 3600, 2)
        return 0

    def start_usage(self):
        self.actual_start_time = timezone.now()
        self.status = self.Status.IN_USE
        self.resource.status = Resource.Status.IN_USE
        self.resource.save()
        self.save()

    def end_usage(self):
        if not self.actual_start_time:
            self.actual_start_time = self.start_time
        
        self.actual_end_time = timezone.now()
        delta = self.actual_end_time - self.actual_start_time
        self.actual_usage_hours = round(delta.total_seconds() / 3600, 2)
        self.status = self.Status.COMPLETED
        
        self.resource.total_usage_hours += self.actual_usage_hours
        self.resource.status = Resource.Status.AVAILABLE
        self.resource.save()
        self.save()

    def check_overlap(self):
        overlapping = ResourceReservation.objects.filter(
            resource=self.resource,
            status__in=['confirmed', 'in_use'],
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
            is_deleted=False
        ).exclude(pk=self.pk)
        return overlapping.exists()


class ResourceUsageLog(BaseModel):
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='usage_logs',
        verbose_name='关联资源'
    )
    reservation = models.ForeignKey(
        ResourceReservation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='usage_logs',
        verbose_name='关联预约'
    )
    
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='resource_usage_logs',
        verbose_name='使用人'
    )
    
    action = models.CharField(max_length=50, verbose_name='操作类型')
    details = models.JSONField(default=dict, verbose_name='操作详情')
    
    start_time = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    end_time = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')
    duration_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='使用时长(小时)'
    )
    
    qr_code_scanned = models.CharField(max_length=255, blank=True, null=True, verbose_name='扫描的二维码')
    scan_device = models.CharField(max_length=100, blank=True, null=True, verbose_name='扫码设备')
    scan_location = models.CharField(max_length=200, blank=True, null=True, verbose_name='扫码位置')

    class Meta:
        db_table = 'resource_usage_log'
        verbose_name = '资源使用日志'
        verbose_name_plural = '资源使用日志'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.resource.code} - {self.action} - {self.user.username if self.user else "未知"}'
