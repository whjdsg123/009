from rest_framework import serializers
from .models import (
    Project, ProjectPhase, Milestone, Task, ProjectMember, ProjectDocument
)
from apps.users.serializers import UserSerializer


class ProjectListSerializer(serializers.ModelSerializer):
    project_manager_name = serializers.CharField(source='project_manager.username', read_only=True)
    sponsor_name = serializers.CharField(source='sponsor.username', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    class Meta:
        model = Project
        fields = [
            'id', 'name', 'code', 'description', 'status', 'status_display',
            'priority', 'priority_display', 'project_manager', 'project_manager_name',
            'sponsor', 'sponsor_name', 'department', 'category',
            'planned_start_date', 'planned_end_date',
            'actual_start_date', 'actual_end_date',
            'budget_total', 'budget_used', 'budget_remaining',
            'progress', 'risk_level', 'tags', 'is_overdue',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['budget_remaining', 'is_overdue', 'created_at', 'updated_at']


class ProjectDetailSerializer(serializers.ModelSerializer):
    project_manager = UserSerializer(read_only=True)
    sponsor = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    class Meta:
        model = Project
        fields = '__all__'
        read_only_fields = ['budget_remaining', 'is_overdue', 'created_at', 'updated_at']


class ProjectCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            'name', 'code', 'description', 'priority',
            'project_manager', 'sponsor', 'department', 'category',
            'planned_start_date', 'planned_end_date', 'budget_total',
            'risk_level', 'tags'
        ]
    
    def create(self, validated_data):
        validated_data['status'] = Project.Status.DRAFT
        return super().create(validated_data)


class ProjectUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            'name', 'description', 'status', 'priority',
            'project_manager', 'sponsor', 'department', 'category',
            'planned_start_date', 'planned_end_date',
            'actual_start_date', 'actual_end_date',
            'budget_total', 'risk_level', 'tags'
        ]


class ProjectPhaseSerializer(serializers.ModelSerializer):
    phase_type_display = serializers.CharField(source='get_phase_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    approved_by = UserSerializer(read_only=True)
    
    class Meta:
        model = ProjectPhase
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class MilestoneSerializer(serializers.ModelSerializer):
    completed_by = UserSerializer(read_only=True)
    phase_name = serializers.CharField(source='phase.name', read_only=True)
    
    class Meta:
        model = Milestone
        fields = '__all__'
        read_only_fields = ['is_overdue', 'created_at', 'updated_at']


class TaskListSerializer(serializers.ModelSerializer):
    assignee = UserSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    phase_name = serializers.CharField(source='phase.name', read_only=True)
    
    class Meta:
        model = Task
        fields = [
            'id', 'project', 'phase', 'phase_name', 'parent_task',
            'assignee', 'created_by', 'name', 'description',
            'status', 'status_display', 'priority', 'priority_display',
            'planned_start_date', 'planned_end_date',
            'actual_start_date', 'actual_end_date',
            'estimated_hours', 'actual_hours', 'progress',
            'tags', 'is_overdue', 'created_at', 'updated_at'
        ]
        read_only_fields = ['is_overdue', 'created_at', 'updated_at']


class TaskDetailSerializer(serializers.ModelSerializer):
    assignee = UserSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    class Meta:
        model = Task
        fields = '__all__'
        read_only_fields = ['is_overdue', 'created_at', 'updated_at']


class TaskCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            'project', 'phase', 'parent_task', 'assignee',
            'name', 'description', 'priority',
            'planned_start_date', 'planned_end_date', 'estimated_hours',
            'tags'
        ]
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        validated_data['status'] = Task.Status.TODO
        return super().create(validated_data)


class ProjectMemberSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    
    class Meta:
        model = ProjectMember
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ProjectMemberCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectMember
        fields = ['project', 'user', 'role', 'join_date', 'assigned_hours']


class ProjectDocumentSerializer(serializers.ModelSerializer):
    uploaded_by = UserSerializer(read_only=True)
    approved_by = UserSerializer(read_only=True)
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    
    class Meta:
        model = ProjectDocument
        fields = '__all__'
        read_only_fields = ['file_size', 'file_hash', 'created_at', 'updated_at']


class ProjectDocumentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectDocument
        fields = [
            'project', 'phase', 'name', 'document_type',
            'description', 'file', 'version'
        ]
    
    def create(self, validated_data):
        validated_data['uploaded_by'] = self.context['request'].user
        return super().create(validated_data)
