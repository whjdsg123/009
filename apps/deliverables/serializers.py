from rest_framework import serializers
from .models import (
    DeliverableType, Deliverable, DeliverableVersion,
    PlagiarismCheck, DeliverableReview, DeliverableClaim
)
from apps.projects.serializers import ProjectListSerializer
from apps.users.serializers import UserSerializer


class DeliverableTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliverableType
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class DeliverableListSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source='project.name', read_only=True)
    deliverable_type_name = serializers.CharField(source='deliverable_type.name', read_only=True)
    phase_name = serializers.CharField(source='phase.name', read_only=True)
    task_name = serializers.CharField(source='task.name', read_only=True)
    submitted_by = UserSerializer(read_only=True)
    assigned_to = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Deliverable
        fields = [
            'id', 'project', 'project_name', 'phase', 'phase_name',
            'task', 'task_name', 'deliverable_type', 'deliverable_type_name',
            'name', 'code', 'description', 'status', 'status_display',
            'submitted_by', 'assigned_to', 'due_date', 'version',
            'plagiarism_score', 'is_overdue', 'created_at', 'updated_at'
        ]
        read_only_fields = ['is_overdue', 'created_at', 'updated_at']


class DeliverableDetailSerializer(serializers.ModelSerializer):
    project = ProjectListSerializer(read_only=True)
    deliverable_type = DeliverableTypeSerializer(read_only=True)
    phase_name = serializers.CharField(source='phase.name', read_only=True)
    task_name = serializers.CharField(source='task.name', read_only=True)
    submitted_by = UserSerializer(read_only=True)
    assigned_to = UserSerializer(read_only=True)
    reviewed_by = UserSerializer(read_only=True)
    published_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Deliverable
        fields = '__all__'
        read_only_fields = ['is_overdue', 'created_at', 'updated_at']


class DeliverableCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deliverable
        fields = [
            'project', 'phase', 'task', 'deliverable_type',
            'name', 'description', 'due_date', 'tags'
        ]
    
    def create(self, validated_data):
        from datetime import datetime
        today = datetime.now()
        prefix = f'DLV{today.strftime("%Y%m%d")}'
        count = Deliverable.objects.filter(
            code__startswith=prefix
        ).count() + 1
        validated_data['code'] = f'{prefix}{count:04d}'
        validated_data['status'] = Deliverable.Status.DRAFT
        validated_data['submitted_by'] = self.context['request'].user
        return super().create(validated_data)


class DeliverableVersionSerializer(serializers.ModelSerializer):
    uploaded_by = UserSerializer(read_only=True)
    
    class Meta:
        model = DeliverableVersion
        fields = '__all__'
        read_only_fields = [
            'file_name', 'file_size', 'file_type', 'file_hash',
            'created_at', 'updated_at'
        ]


class DeliverableVersionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliverableVersion
        fields = ['deliverable', 'version', 'file', 'description', 'change_log']
    
    def create(self, validated_data):
        validated_data['uploaded_by'] = self.context['request'].user
        return super().create(validated_data)


class PlagiarismCheckSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    check_type_display = serializers.CharField(source='get_check_type_display', read_only=True)
    
    class Meta:
        model = PlagiarismCheck
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class DeliverableReviewSerializer(serializers.ModelSerializer):
    reviewer = UserSerializer(read_only=True)
    next_reviewer = UserSerializer(read_only=True)
    result_display = serializers.CharField(source='get_result_display', read_only=True)
    
    class Meta:
        model = DeliverableReview
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class DeliverableReviewCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliverableReview
        fields = ['deliverable', 'deliverable_version', 'result', 'comment', 'suggestion', 'is_final']
    
    def create(self, validated_data):
        validated_data['reviewer'] = self.context['request'].user
        return super().create(validated_data)


class DeliverableClaimSerializer(serializers.ModelSerializer):
    deliverable_details = DeliverableListSerializer(source='deliverable', read_only=True)
    claimed_by = UserSerializer(read_only=True)
    released_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = DeliverableClaim
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']
