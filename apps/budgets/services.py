from django.db import transaction
from django.utils import timezone
from .models import CostCategory, ProjectBudget, BudgetTransaction, Expenditure
from apps.projects.models import Project


class BudgetService:
    @staticmethod
    @transaction.atomic
    def create_project_budget(project, budget_data, user=None):
        """
        创建项目预算
        """
        budget = ProjectBudget.objects.create(
            project=project,
            cost_category=budget_data.get('cost_category'),
            version=budget_data.get('version', '1.0'),
            planned_amount=budget_data.get('planned_amount', 0),
            approved_amount=budget_data.get('planned_amount', 0),
            description=budget_data.get('description', ''),
            status=ProjectBudget.Status.DRAFT
        )
        
        return budget
    
    @staticmethod
    @transaction.atomic
    def submit_budget_for_approval(budget, user):
        """
        提交预算审批
        """
        if budget.status != ProjectBudget.Status.DRAFT:
            raise ValueError('只有草稿状态的预算才能提交')
        
        budget.status = ProjectBudget.Status.SUBMITTED
        budget.submitted_by = user
        budget.submitted_at = timezone.now()
        budget.save()
        
        return budget
    
    @staticmethod
    @transaction.atomic
    def approve_budget(budget, user, comment=''):
        """
        审批通过预算
        """
        if budget.status != ProjectBudget.Status.SUBMITTED:
            raise ValueError('只有已提交的预算才能审批')
        
        budget.status = ProjectBudget.Status.FROZEN
        budget.approved_by = user
        budget.approved_at = timezone.now()
        budget.approval_comment = comment
        budget.save()
        
        BudgetTransaction.objects.create(
            project_budget=budget,
            project=budget.project,
            cost_category=budget.cost_category,
            transaction_type=BudgetTransaction.TransactionType.BUDGET_ADJUST,
            amount=budget.approved_amount,
            description=f'预算审批通过，金额: {budget.approved_amount}',
            status=BudgetTransaction.Status.APPROVED,
            initiated_by=user,
            approved_by=user,
            before_used=0,
            after_used=0,
        )
        
        return budget
    
    @staticmethod
    @transaction.atomic
    def freeze_budget(budget, amount, user):
        """
        冻结预算
        """
        if budget.status not in [ProjectBudget.Status.APPROVED, ProjectBudget.Status.FROZEN]:
            raise ValueError('预算未生效，无法冻结')
        
        available = budget.available_amount
        if available < amount:
            raise ValueError(f'可用预算不足，当前可用: {available}, 申请冻结: {amount}')
        
        before_frozen = budget.frozen_amount
        before_used = budget.used_amount
        
        budget.frozen_amount += amount
        budget.status = ProjectBudget.Status.FROZEN
        budget.save()
        
        BudgetTransaction.objects.create(
            project_budget=budget,
            project=budget.project,
            cost_category=budget.cost_category,
            transaction_type=BudgetTransaction.TransactionType.BUDGET_FREEZE,
            amount=amount,
            description=f'冻结预算 {amount}',
            status=BudgetTransaction.Status.APPROVED,
            initiated_by=user,
            approved_by=user,
            before_frozen=before_frozen,
            before_used=before_used,
            after_frozen=budget.frozen_amount,
            after_used=budget.used_amount,
        )
        
        return budget
    
    @staticmethod
    @transaction.atomic
    def unfreeze_budget(budget, amount, user):
        """
        解冻预算
        """
        if budget.frozen_amount < amount:
            raise ValueError(f'冻结预算不足，当前冻结: {budget.frozen_amount}, 申请解冻: {amount}')
        
        before_frozen = budget.frozen_amount
        before_used = budget.used_amount
        
        budget.frozen_amount -= amount
        budget.save()
        
        BudgetTransaction.objects.create(
            project_budget=budget,
            project=budget.project,
            cost_category=budget.cost_category,
            transaction_type=BudgetTransaction.TransactionType.BUDGET_UNFREEZE,
            amount=amount,
            description=f'解冻预算 {amount}',
            status=BudgetTransaction.Status.APPROVED,
            initiated_by=user,
            approved_by=user,
            before_frozen=before_frozen,
            before_used=before_used,
            after_frozen=budget.frozen_amount,
            after_used=budget.used_amount,
        )
        
        return budget
    
    @staticmethod
    @transaction.atomic
    def create_expenditure(expenditure_data, user):
        """
        创建支出申请
        """
        expenditure = Expenditure.objects.create(
            project=expenditure_data.get('project'),
            cost_category=expenditure_data.get('cost_category'),
            project_budget=expenditure_data.get('project_budget'),
            title=expenditure_data.get('title'),
            description=expenditure_data.get('description', ''),
            amount=expenditure_data.get('amount'),
            vendor=expenditure_data.get('vendor'),
            invoice_no=expenditure_data.get('invoice_no'),
            requested_by=user,
            status=Expenditure.Status.DRAFT
        )
        
        return expenditure
    
    @staticmethod
    def check_expenditure_budget(expenditure):
        """
        检查支出预算是否足够
        """
        if not expenditure.project_budget:
            return False, '未关联预算'
        
        budget = expenditure.project_budget
        available = budget.available_amount
        
        if available < expenditure.amount:
            return False, f'预算不足，可用预算: {available}, 申请金额: {expenditure.amount}'
        
        return True, f'预算充足，可用预算: {available}'
    
    @staticmethod
    @transaction.atomic
    def approve_expenditure(expenditure, user, comment=''):
        """
        审批通过支出申请 - 核心超支限制逻辑
        """
        if expenditure.status not in [Expenditure.Status.SUBMITTED, Expenditure.Status.BUDGET_CHECKED]:
            raise ValueError('支出状态不允许审批')
        
        can_spend, msg = BudgetService.check_expenditure_budget(expenditure)
        
        if not can_spend:
            raise ValueError(f'预算校验失败: {msg}')
        
        budget = expenditure.project_budget
        amount = expenditure.amount
        
        before_frozen = budget.frozen_amount
        before_used = budget.used_amount
        
        try:
            budget.spend_budget(amount)
        except ValueError as e:
            raise ValueError(f'预算扣除失败: {str(e)}')
        
        transaction = BudgetTransaction.objects.create(
            project_budget=budget,
            project=budget.project,
            cost_category=budget.cost_category,
            transaction_type=BudgetTransaction.TransactionType.EXPENDITURE,
            amount=amount,
            description=f'支出审批通过: {expenditure.title}',
            status=BudgetTransaction.Status.APPROVED,
            initiated_by=user,
            approved_by=user,
            before_frozen=before_frozen,
            before_used=before_used,
            after_frozen=budget.frozen_amount,
            after_used=budget.used_amount,
        )
        
        expenditure.status = Expenditure.Status.APPROVED
        expenditure.approved_by = user
        expenditure.approved_at = timezone.now()
        expenditure.approval_comment = comment
        expenditure.related_transaction = transaction
        expenditure.save()
        
        project = expenditure.project
        project.budget_used += amount
        project.save()
        
        BudgetService.check_budget_alert(project)
        
        return expenditure
    
    @staticmethod
    def check_budget_alert(project):
        """
        检查预算预警
        """
        if project.budget_total <= 0:
            return
        
        usage_rate = (project.budget_used / project.budget_total) * 100
        
        if usage_rate >= 100:
            return 'critical', f'项目 {project.name} 预算已超支！'
        elif usage_rate >= 90:
            return 'critical', f'项目 {project.name} 预算使用率已达 {usage_rate:.1f}%，接近超支！'
        elif usage_rate >= 80:
            return 'warning', f'项目 {project.name} 预算使用率已达 {usage_rate:.1f}%，请注意控制成本。'
        
        return None, None
    
    @staticmethod
    def get_project_budget_summary(project):
        """
        获取项目预算汇总
        """
        budgets = ProjectBudget.objects.filter(project=project, is_deleted=False)
        
        total_planned = sum(b.planned_amount for b in budgets)
        total_approved = sum(b.approved_amount for b in budgets)
        total_frozen = sum(b.frozen_amount for b in budgets)
        total_used = sum(b.used_amount for b in budgets)
        total_available = total_approved - total_frozen - total_used
        
        return {
            'project_id': project.id,
            'project_name': project.name,
            'total_planned': total_planned,
            'total_approved': total_approved,
            'total_frozen': total_frozen,
            'total_used': total_used,
            'total_available': total_available,
            'usage_rate': (total_used / total_approved * 100) if total_approved > 0 else 0,
            'budgets': [
                {
                    'id': b.id,
                    'cost_category': b.cost_category.name if b.cost_category else None,
                    'planned_amount': b.planned_amount,
                    'approved_amount': b.approved_amount,
                    'frozen_amount': b.frozen_amount,
                    'used_amount': b.used_amount,
                    'available_amount': b.available_amount,
                    'status': b.status
                }
                for b in budgets
            ]
        }
