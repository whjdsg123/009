from django.db import models, transaction
from django.utils import timezone
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import (
    CostCategory, ProjectBudget, BudgetTransaction, Expenditure
)
from .serializers import (
    CostCategorySerializer,
    ProjectBudgetListSerializer, ProjectBudgetDetailSerializer, ProjectBudgetCreateSerializer,
    BudgetTransactionSerializer,
    ExpenditureListSerializer, ExpenditureDetailSerializer, ExpenditureCreateSerializer
)


class CostCategoryViewSet(viewsets.ModelViewSet):
    queryset = CostCategory.objects.filter(is_deleted=False)
    serializer_class = CostCategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        category_type = self.request.query_params.get('category_type')
        is_active = self.request.query_params.get('is_active')
        
        if category_type:
            queryset = queryset.filter(category_type=category_type)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('sort_order', 'code')


class ProjectBudgetViewSet(viewsets.ModelViewSet):
    queryset = ProjectBudget.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ProjectBudgetListSerializer
        elif self.action == 'retrieve':
            return ProjectBudgetDetailSerializer
        elif self.action == 'create':
            return ProjectBudgetCreateSerializer
        return ProjectBudgetListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project')
        cost_category_id = self.request.query_params.get('cost_category')
        status = self.request.query_params.get('status')
        is_current = self.request.query_params.get('is_current')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if cost_category_id:
            queryset = queryset.filter(cost_category_id=cost_category_id)
        if status:
            queryset = queryset.filter(status=status)
        if is_current is not None:
            queryset = queryset.filter(is_current=is_current.lower() == 'true')
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'], url_path='submit')
    def submit_budget(self, request, pk=None):
        budget = self.get_object()
        if budget.status != ProjectBudget.Status.DRAFT:
            return Response(
                {'detail': '只有草稿状态的预算才能提交'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        budget.status = ProjectBudget.Status.SUBMITTED
        budget.submitted_by = request.user
        budget.submitted_at = timezone.now()
        budget.save()
        
        serializer = ProjectBudgetDetailSerializer(budget)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='approve')
    def approve_budget(self, request, pk=None):
        budget = self.get_object()
        if budget.status != ProjectBudget.Status.SUBMITTED:
            return Response(
                {'detail': '只有已提交的预算才能审批'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        with transaction.atomic():
            budget.status = ProjectBudget.Status.APPROVED
            budget.approved_by = request.user
            budget.approved_at = timezone.now()
            budget.save()
            
            BudgetTransaction.objects.create(
                project_budget=budget,
                project=budget.project,
                cost_category=budget.cost_category,
                transaction_type=BudgetTransaction.TransactionType.BUDGET_ADJUST,
                amount=budget.approved_amount,
                description='预算审批通过',
                status=BudgetTransaction.Status.APPROVED,
                initiated_by=request.user,
                approved_by=request.user,
                before_used=0,
                after_used=0,
            )
        
        serializer = ProjectBudgetDetailSerializer(budget)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='freeze')
    def freeze_budget(self, request, pk=None):
        budget = self.get_object()
        amount = request.data.get('amount')
        
        if not amount:
            return Response(
                {'detail': '请提供冻结金额'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            amount = float(amount)
            if amount <= 0:
                raise ValueError('金额必须大于0')
        except (ValueError, TypeError):
            return Response(
                {'detail': '金额格式不正确'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if budget.status != ProjectBudget.Status.APPROVED:
            return Response(
                {'detail': '只有已审批的预算才能冻结'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            with transaction.atomic():
                before_frozen = budget.frozen_amount
                before_used = budget.used_amount
                
                budget.freeze_budget(amount)
                
                BudgetTransaction.objects.create(
                    project_budget=budget,
                    project=budget.project,
                    cost_category=budget.cost_category,
                    transaction_type=BudgetTransaction.TransactionType.BUDGET_FREEZE,
                    amount=amount,
                    description=f'冻结预算 {amount}',
                    status=BudgetTransaction.Status.APPROVED,
                    initiated_by=request.user,
                    approved_by=request.user,
                    before_frozen=before_frozen,
                    before_used=before_used,
                    after_frozen=budget.frozen_amount,
                    after_used=budget.used_amount,
                )
            
            serializer = ProjectBudgetDetailSerializer(budget)
            return Response(serializer.data)
        except ValueError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'], url_path='unfreeze')
    def unfreeze_budget(self, request, pk=None):
        budget = self.get_object()
        amount = request.data.get('amount')
        
        if not amount:
            return Response(
                {'detail': '请提供解冻金额'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            amount = float(amount)
            if amount <= 0:
                raise ValueError('金额必须大于0')
        except (ValueError, TypeError):
            return Response(
                {'detail': '金额格式不正确'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            with transaction.atomic():
                before_frozen = budget.frozen_amount
                before_used = budget.used_amount
                
                budget.unfreeze_budget(amount)
                
                BudgetTransaction.objects.create(
                    project_budget=budget,
                    project=budget.project,
                    cost_category=budget.cost_category,
                    transaction_type=BudgetTransaction.TransactionType.BUDGET_UNFREEZE,
                    amount=amount,
                    description=f'解冻预算 {amount}',
                    status=BudgetTransaction.Status.APPROVED,
                    initiated_by=request.user,
                    approved_by=request.user,
                    before_frozen=before_frozen,
                    before_used=before_used,
                    after_frozen=budget.frozen_amount,
                    after_used=budget.used_amount,
                )
            
            serializer = ProjectBudgetDetailSerializer(budget)
            return Response(serializer.data)
        except ValueError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['get'], url_path='transactions')
    def get_transactions(self, request, pk=None):
        budget = self.get_object()
        transactions = BudgetTransaction.objects.filter(project_budget=budget)
        
        serializer = BudgetTransactionSerializer(transactions, many=True)
        return Response(serializer.data)


class BudgetTransactionViewSet(viewsets.ModelViewSet):
    queryset = BudgetTransaction.objects.filter(is_deleted=False)
    serializer_class = BudgetTransactionSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'head']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project')
        project_budget_id = self.request.query_params.get('project_budget')
        transaction_type = self.request.query_params.get('transaction_type')
        status = self.request.query_params.get('status')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if project_budget_id:
            queryset = queryset.filter(project_budget_id=project_budget_id)
        if transaction_type:
            queryset = queryset.filter(transaction_type=transaction_type)
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')


class ExpenditureViewSet(viewsets.ModelViewSet):
    queryset = Expenditure.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ExpenditureListSerializer
        elif self.action == 'retrieve':
            return ExpenditureDetailSerializer
        elif self.action == 'create':
            return ExpenditureCreateSerializer
        return ExpenditureListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project')
        cost_category_id = self.request.query_params.get('cost_category')
        status = self.request.query_params.get('status')
        requested_by = self.request.query_params.get('requested_by')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if cost_category_id:
            queryset = queryset.filter(cost_category_id=cost_category_id)
        if status:
            queryset = queryset.filter(status=status)
        if requested_by:
            queryset = queryset.filter(requested_by_id=requested_by)
        
        return queryset.order_by('-created_at')
    
    def generate_expenditure_no(self):
        from datetime import datetime
        today = datetime.now()
        prefix = f'EXP{today.strftime("%Y%m%d")}'
        count = Expenditure.objects.filter(
            expenditure_no__startswith=prefix
        ).count() + 1
        return f'{prefix}{count:04d}'
    
    def perform_create(self, serializer):
        serializer.save(
            expenditure_no=self.generate_expenditure_no()
        )
    
    @action(detail=True, methods=['post'], url_path='submit')
    def submit_expenditure(self, request, pk=None):
        expenditure = self.get_object()
        if expenditure.status != Expenditure.Status.DRAFT:
            return Response(
                {'detail': '只有草稿状态的支出才能提交'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        expenditure.status = Expenditure.Status.SUBMITTED
        expenditure.requested_at = timezone.now()
        expenditure.save()
        
        serializer = ExpenditureDetailSerializer(expenditure)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='check-budget')
    def check_budget(self, request, pk=None):
        expenditure = self.get_object()
        
        if not expenditure.project_budget:
            return Response(
                {'detail': '未关联预算', 'can_spend': False},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        can_spend, message = expenditure.check_budget()
        
        expenditure.status = Expenditure.Status.BUDGET_CHECKED
        expenditure.budget_checked_by = request.user
        expenditure.budget_checked_at = timezone.now()
        expenditure.budget_check_result = message
        expenditure.save()
        
        return Response({
            'can_spend': can_spend,
            'message': message,
            'available_amount': float(expenditure.project_budget.available_amount) if expenditure.project_budget else 0,
            'requested_amount': float(expenditure.amount)
        })
    
    @action(detail=True, methods=['post'], url_path='approve')
    def approve_expenditure(self, request, pk=None):
        expenditure = self.get_object()
        
        if expenditure.status not in [Expenditure.Status.BUDGET_CHECKED, Expenditure.Status.SUBMITTED]:
            return Response(
                {'detail': '支出状态不允许审批'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not expenditure.project_budget:
            return Response(
                {'detail': '未关联预算，无法审批'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        can_spend, _ = expenditure.check_budget()
        if not can_spend:
            return Response(
                {'detail': '预算不足，无法审批通过'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            with transaction.atomic():
                budget = expenditure.project_budget
                before_frozen = budget.frozen_amount
                before_used = budget.used_amount
                
                budget.spend_budget(expenditure.amount)
                
                transaction = BudgetTransaction.objects.create(
                    project_budget=budget,
                    project=budget.project,
                    cost_category=budget.cost_category,
                    transaction_type=BudgetTransaction.TransactionType.EXPENDITURE,
                    amount=expenditure.amount,
                    description=f'支出: {expenditure.title}',
                    status=BudgetTransaction.Status.APPROVED,
                    initiated_by=request.user,
                    approved_by=request.user,
                    before_frozen=before_frozen,
                    before_used=before_used,
                    after_frozen=budget.frozen_amount,
                    after_used=budget.used_amount,
                )
                
                expenditure.status = Expenditure.Status.APPROVED
                expenditure.approved_by = request.user
                expenditure.approved_at = timezone.now()
                expenditure.related_transaction = transaction
                expenditure.save()
                
                project = expenditure.project
                project.budget_used += expenditure.amount
                project.save()
            
            serializer = ExpenditureDetailSerializer(expenditure)
            return Response(serializer.data)
        except ValueError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'], url_path='reject')
    def reject_expenditure(self, request, pk=None):
        expenditure = self.get_object()
        
        if expenditure.status not in [Expenditure.Status.BUDGET_CHECKED, Expenditure.Status.SUBMITTED]:
            return Response(
                {'detail': '支出状态不允许驳回'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        comment = request.data.get('comment', '')
        
        expenditure.status = Expenditure.Status.REJECTED
        expenditure.approved_by = request.user
        expenditure.approved_at = timezone.now()
        expenditure.approval_comment = comment
        expenditure.save()
        
        serializer = ExpenditureDetailSerializer(expenditure)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='pay')
    def pay_expenditure(self, request, pk=None):
        expenditure = self.get_object()
        
        if expenditure.status != Expenditure.Status.APPROVED:
            return Response(
                {'detail': '只有已审批的支出才能支付'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        payment_method = request.data.get('payment_method')
        payment_reference = request.data.get('payment_reference')
        
        expenditure.status = Expenditure.Status.PAID
        expenditure.paid_by = request.user
        expenditure.paid_at = timezone.now()
        expenditure.payment_method = payment_method
        expenditure.payment_reference = payment_reference
        expenditure.save()
        
        serializer = ExpenditureDetailSerializer(expenditure)
        return Response(serializer.data)
