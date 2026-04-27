from django.db import models
from django.db.models import Sum
from django.utils import timezone
from apps.core.models import BaseModel, SoftDeleteManager
from apps.projects.models import Project
from apps.users.models import User


class CostCategory(BaseModel):
    class Type(models.TextChoices):
        PERSONNEL = 'personnel', '人力成本'
        EQUIPMENT = 'equipment', '设备成本'
        MATERIAL = 'material', '材料成本'
        SERVICE = 'service', '服务成本'
        TRAVEL = 'travel', '差旅成本'
        OFFICE = 'office', '办公成本'
        OTHER = 'other', '其他成本'

    name = models.CharField(max_length=100, verbose_name='成本科目名称')
    code = models.CharField(max_length=50, unique=True, verbose_name='成本科目编码')
    category_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.OTHER,
        verbose_name='成本类型'
    )
    description = models.TextField(blank=True, null=True, verbose_name='科目描述')
    parent_category = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sub_categories',
        verbose_name='父级科目'
    )
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    sort_order = models.IntegerField(default=0, verbose_name='排序')

    class Meta:
        db_table = 'cost_category'
        verbose_name = '成本科目'
        verbose_name_plural = '成本科目管理'
        ordering = ['sort_order', 'code']

    def __str__(self):
        return f'{self.code} - {self.name}'


class ProjectBudget(BaseModel):
    class Status(models.TextChoices):
        DRAFT = 'draft', '草稿'
        SUBMITTED = 'submitted', '已提交'
        APPROVED = 'approved', '已批准'
        FROZEN = 'frozen', '已冻结'
        ADJUSTED = 'adjusted', '已调整'
        CANCELLED = 'cancelled', '已取消'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='budgets',
        verbose_name='所属项目'
    )
    cost_category = models.ForeignKey(
        CostCategory,
        on_delete=models.SET_NULL,
        null=True,
        related_name='project_budgets',
        verbose_name='成本科目'
    )
    version = models.CharField(max_length=20, default='1.0', verbose_name='版本号')
    is_current = models.BooleanField(default=True, verbose_name='是否当前版本')
    
    planned_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='计划预算'
    )
    approved_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='审批通过预算'
    )
    frozen_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='已冻结预算'
    )
    used_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='已使用预算'
    )
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='状态'
    )
    description = models.TextField(blank=True, null=True, verbose_name='预算说明')
    
    submitted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='submitted_budgets',
        verbose_name='提交人'
    )
    submitted_at = models.DateTimeField(null=True, blank=True, verbose_name='提交时间')
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='approved_budgets',
        verbose_name='审批人'
    )
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='审批时间')
    approval_comment = models.TextField(blank=True, null=True, verbose_name='审批意见')

    objects = SoftDeleteManager()

    class Meta:
        db_table = 'project_budget'
        verbose_name = '项目预算'
        verbose_name_plural = '项目预算管理'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.project.name} - {self.cost_category.name if self.cost_category else "总预算"} (v{self.version})'

    @property
    def available_amount(self):
        if self.status == self.Status.FROZEN:
            return self.approved_amount - self.frozen_amount - self.used_amount
        return self.approved_amount - self.used_amount

    def can_spend(self, amount):
        return self.available_amount >= amount

    def freeze_budget(self, amount):
        if self.status != self.Status.FROZEN:
            raise ValueError('预算未冻结，无法进行预算冻结操作')
        if not self.can_spend(amount):
            raise ValueError(f'预算不足，可用预算: {self.available_amount}, 申请冻结: {amount}')
        self.frozen_amount += amount
        self.save()

    def unfreeze_budget(self, amount):
        if self.frozen_amount < amount:
            raise ValueError(f'冻结预算不足，已冻结: {self.frozen_amount}, 申请解冻: {amount}')
        self.frozen_amount -= amount
        self.save()

    def spend_budget(self, amount, use_frozen=True):
        if use_frozen and self.frozen_amount >= amount:
            self.frozen_amount -= amount
            self.used_amount += amount
        else:
            if not self.can_spend(amount):
                raise ValueError(f'预算不足，可用预算: {self.available_amount}, 申请支出: {amount}')
            self.used_amount += amount
        self.save()


class BudgetTransaction(BaseModel):
    class TransactionType(models.TextChoices):
        BUDGET_FREEZE = 'budget_freeze', '预算冻结'
        BUDGET_UNFREEZE = 'budget_unfreeze', '预算解冻'
        EXPENDITURE = 'expenditure', '支出'
        BUDGET_ADJUST = 'budget_adjust', '预算调整'
        REFUND = 'refund', '退款'

    class Status(models.TextChoices):
        PENDING = 'pending', '待处理'
        APPROVED = 'approved', '已批准'
        REJECTED = 'rejected', '已拒绝'
        CANCELLED = 'cancelled', '已取消'

    project_budget = models.ForeignKey(
        ProjectBudget,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='关联预算'
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='budget_transactions',
        verbose_name='所属项目'
    )
    cost_category = models.ForeignKey(
        CostCategory,
        on_delete=models.SET_NULL,
        null=True,
        related_name='transactions',
        verbose_name='成本科目'
    )
    
    transaction_type = models.CharField(
        max_length=30,
        choices=TransactionType.choices,
        verbose_name='交易类型'
    )
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='交易金额'
    )
    description = models.TextField(blank=True, null=True, verbose_name='交易说明')
    reference_no = models.CharField(max_length=100, blank=True, null=True, verbose_name='关联单号')
    
    before_frozen = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='交易前冻结金额'
    )
    before_used = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='交易前已用金额'
    )
    after_frozen = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='交易后冻结金额'
    )
    after_used = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='交易后已用金额'
    )
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='状态'
    )
    initiated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='initiated_transactions',
        verbose_name='发起人'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='approved_transactions',
        verbose_name='审批人'
    )
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='审批时间')
    approval_comment = models.TextField(blank=True, null=True, verbose_name='审批意见')
    transaction_date = models.DateTimeField(default=timezone.now, verbose_name='交易日期')

    class Meta:
        db_table = 'budget_transaction'
        verbose_name = '预算交易'
        verbose_name_plural = '预算交易记录'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_transaction_type_display()} - {self.amount}'


class Expenditure(BaseModel):
    class Status(models.TextChoices):
        DRAFT = 'draft', '草稿'
        SUBMITTED = 'submitted', '已提交'
        BUDGET_CHECKED = 'budget_checked', '预算校验通过'
        APPROVED = 'approved', '已批准'
        PAID = 'paid', '已支付'
        REJECTED = 'rejected', '已拒绝'
        CANCELLED = 'cancelled', '已取消'

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='expenditures',
        verbose_name='所属项目'
    )
    cost_category = models.ForeignKey(
        CostCategory,
        on_delete=models.SET_NULL,
        null=True,
        related_name='expenditures',
        verbose_name='成本科目'
    )
    project_budget = models.ForeignKey(
        ProjectBudget,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expenditures',
        verbose_name='关联预算'
    )
    
    expenditure_no = models.CharField(max_length=50, unique=True, verbose_name='支出单号')
    title = models.CharField(max_length=200, verbose_name='支出标题')
    description = models.TextField(blank=True, null=True, verbose_name='支出说明')
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='支出金额'
    )
    currency = models.CharField(max_length=10, default='CNY', verbose_name='币种')
    
    vendor = models.CharField(max_length=200, blank=True, null=True, verbose_name='供应商')
    invoice_no = models.CharField(max_length=100, blank=True, null=True, verbose_name='发票号')
    invoice_date = models.DateField(null=True, blank=True, verbose_name='发票日期')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='状态'
    )
    
    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='requested_expenditures',
        verbose_name='申请人'
    )
    requested_at = models.DateTimeField(default=timezone.now, verbose_name='申请时间')
    
    budget_checked_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='budget_checked_expenditures',
        verbose_name='预算校验人'
    )
    budget_checked_at = models.DateTimeField(null=True, blank=True, verbose_name='预算校验时间')
    budget_check_result = models.TextField(blank=True, null=True, verbose_name='预算校验结果')
    
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_expenditures',
        verbose_name='审批人'
    )
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='审批时间')
    approval_comment = models.TextField(blank=True, null=True, verbose_name='审批意见')
    
    paid_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='paid_expenditures',
        verbose_name='支付人'
    )
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='支付时间')
    payment_method = models.CharField(max_length=50, blank=True, null=True, verbose_name='支付方式')
    payment_reference = models.CharField(max_length=100, blank=True, null=True, verbose_name='支付凭证号')
    
    related_transaction = models.OneToOneField(
        BudgetTransaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expenditure',
        verbose_name='关联交易记录'
    )

    class Meta:
        db_table = 'expenditure'
        verbose_name = '支出记录'
        verbose_name_plural = '支出管理'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.expenditure_no} - {self.title}'

    def check_budget(self):
        if not self.project_budget:
            return False, '未关联预算'
        if not self.project_budget.can_spend(self.amount):
            return False, f'预算不足，可用预算: {self.project_budget.available_amount}, 申请金额: {self.amount}'
        return True, '预算校验通过'
