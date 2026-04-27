from rest_framework import serializers
from .models import (
    CostCategory, ProjectBudget, BudgetTransaction, Expenditure
)
from apps.projects.serializers import ProjectListSerializer
from apps.users.serializers import UserSerializer


class CostCategorySerializer(serializers.ModelSerializer):
    category_type_display = serializers.CharField(source='get_category_type_display', read_only=True)
    parent_category_name = serializers.CharField(source='parent_category.name', read_only=True)
    
    class Meta:
        model = CostCategory
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ProjectBudgetListSerializer(serializers.ModelSerializer):
    cost_category_details = CostCategorySerializer(source='cost_category', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    available_amount = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        read_only=True
    )
    
    class Meta:
        model = ProjectBudget
        fields = [
            'id', 'project', 'project_name', 'cost_category', 'cost_category_details',
            'version', 'is_current', 'planned_amount', 'approved_amount',
            'frozen_amount', 'used_amount', 'available_amount',
            'status', 'status_display', 'description',
            'submitted_by', 'submitted_at', 'approved_by', 'approved_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['available_amount', 'created_at', 'updated_at']


class ProjectBudgetDetailSerializer(serializers.ModelSerializer):
    cost_category_details = CostCategorySerializer(source='cost_category', read_only=True)
    project = ProjectListSerializer(read_only=True)
    submitted_by = UserSerializer(read_only=True)
    approved_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    available_amount = serializers.DecimalField(
        max_digits=15,
        decimal_places=2,
        read_only=True
    )
    
    class Meta:
        model = ProjectBudget
        fields = '__all__'
        read_only_fields = ['available_amount', 'created_at', 'updated_at']


class ProjectBudgetCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectBudget
        fields = [
            'project', 'cost_category', 'version', 'is_current',
            'planned_amount', 'description'
        ]
    
    def create(self, validated_data):
        validated_data['status'] = ProjectBudget.Status.DRAFT
        validated_data['approved_amount'] = validated_data.get('planned_amount', 0)
        return super().create(validated_data)


class BudgetTransactionSerializer(serializers.ModelSerializer):
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    initiated_by = UserSerializer(read_only=True)
    approved_by = UserSerializer(read_only=True)
    
    class Meta:
        model = BudgetTransaction
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ExpenditureListSerializer(serializers.ModelSerializer):
    cost_category_details = CostCategorySerializer(source='cost_category', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    requested_by = UserSerializer(read_only=True)
    
    class Meta:
        model = Expenditure
        fields = [
            'id', 'project', 'project_name', 'cost_category', 'cost_category_details',
            'expenditure_no', 'title', 'description', 'amount', 'currency',
            'vendor', 'invoice_no', 'invoice_date', 'status', 'status_display',
            'requested_by', 'requested_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['expenditure_no', 'created_at', 'updated_at']


class ExpenditureDetailSerializer(serializers.ModelSerializer):
    cost_category_details = CostCategorySerializer(source='cost_category', read_only=True)
    project = ProjectListSerializer(read_only=True)
    project_budget = ProjectBudgetDetailSerializer(read_only=True)
    requested_by = UserSerializer(read_only=True)
    budget_checked_by = UserSerializer(read_only=True)
    approved_by = UserSerializer(read_only=True)
    paid_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Expenditure
        fields = '__all__'
        read_only_fields = ['expenditure_no', 'created_at', 'updated_at']


class ExpenditureCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expenditure
        fields = [
            'project', 'cost_category', 'project_budget',
            'title', 'description', 'amount', 'currency',
            'vendor', 'invoice_no', 'invoice_date'
        ]
    
    def create(self, validated_data):
        from django.utils import timezone
        validated_data['requested_by'] = self.context['request'].user
        validated_data['status'] = Expenditure.Status.DRAFT
        return super().create(validated_data)
