from django.db import models, transaction
from django.utils import timezone
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import (
    Project, ProjectPhase, Milestone, Task, ProjectMember, ProjectDocument
)
from .serializers import (
    ProjectListSerializer, ProjectDetailSerializer, ProjectCreateSerializer, ProjectUpdateSerializer,
    ProjectPhaseSerializer, MilestoneSerializer,
    TaskListSerializer, TaskDetailSerializer, TaskCreateSerializer,
    ProjectMemberSerializer, ProjectMemberCreateSerializer,
    ProjectDocumentSerializer, ProjectDocumentCreateSerializer
)


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ProjectListSerializer
        elif self.action == 'retrieve':
            return ProjectDetailSerializer
        elif self.action == 'create':
            return ProjectCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ProjectUpdateSerializer
        return ProjectListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        status = self.request.query_params.get('status')
        department = self.request.query_params.get('department')
        category = self.request.query_params.get('category')
        search = self.request.query_params.get('search')
        only_my = self.request.query_params.get('only_my')
        
        if only_my and only_my.lower() == 'true':
            queryset = queryset.filter(
                models.Q(project_manager=user) |
                models.Q(sponsor=user) |
                models.Q(members__user=user)
            )
        
        if status:
            queryset = queryset.filter(status=status)
        if department:
            queryset = queryset.filter(department__icontains=department)
        if category:
            queryset = queryset.filter(category__icontains=category)
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search) |
                models.Q(code__icontains=search) |
                models.Q(description__icontains=search)
            )
        
        return queryset.distinct().order_by('-created_at')
    
    @action(detail=True, methods=['post'], url_path='initiate')
    def initiate(self, request, pk=None):
        project = self.get_object()
        if project.status != Project.Status.DRAFT:
            return Response(
                {'detail': '只有草稿状态的项目才能立项'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        with transaction.atomic():
            project.status = Project.Status.INITIATING
            project.save()
        
        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='approve')
    def approve(self, request, pk=None):
        project = self.get_object()
        if project.status != Project.Status.INITIATING:
            return Response(
                {'detail': '只有立项中的项目才能审批通过'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        with transaction.atomic():
            project.status = Project.Status.APPROVED
            project.actual_start_date = timezone.now().date()
            project.save()
            
            if not project.phases.exists():
                for phase_type in [
                    ProjectPhase.PhaseType.INITIATION,
                    ProjectPhase.PhaseType.PLANNING,
                    ProjectPhase.PhaseType.EXECUTION,
                    ProjectPhase.PhaseType.CLOSING
                ]:
                    ProjectPhase.objects.create(
                        project=project,
                        phase_type=phase_type,
                        name=phase_type.label,
                        status=ProjectPhase.Status.PENDING
                    )
        
        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='start')
    def start_project(self, request, pk=None):
        project = self.get_object()
        if project.status not in [Project.Status.APPROVED, Project.Status.PLANNING]:
            return Response(
                {'detail': '项目状态不允许启动'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        project.status = Project.Status.EXECUTING
        if not project.actual_start_date:
            project.actual_start_date = timezone.now().date()
        project.save()
        
        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='close')
    def close_project(self, request, pk=None):
        project = self.get_object()
        if project.status != Project.Status.EXECUTING:
            return Response(
                {'detail': '只有执行中的项目才能进入收尾'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        project.status = Project.Status.CLOSING
        project.save()
        
        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='complete')
    def complete_project(self, request, pk=None):
        project = self.get_object()
        if project.status != Project.Status.CLOSING:
            return Response(
                {'detail': '只有收尾中的项目才能完成'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        project.status = Project.Status.COMPLETED
        project.actual_end_date = timezone.now().date()
        project.save()
        
        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel_project(self, request, pk=None):
        project = self.get_object()
        project.status = Project.Status.CANCELLED
        project.save()
        
        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'], url_path='dashboard')
    def dashboard(self, request, pk=None):
        project = self.get_object()
        
        phases = ProjectPhase.objects.filter(project=project)
        milestones = Milestone.objects.filter(project=project)
        tasks = Task.objects.filter(project=project)
        members = ProjectMember.objects.filter(project=project, is_active=True)
        documents = ProjectDocument.objects.filter(project=project)
        
        return Response({
            'project': ProjectDetailSerializer(project).data,
            'phases_count': phases.count(),
            'milestones_count': milestones.count(),
            'milestones_completed': milestones.filter(is_completed=True).count(),
            'tasks_count': tasks.count(),
            'tasks_completed': tasks.filter(status=Task.Status.COMPLETED).count(),
            'members_count': members.count(),
            'documents_count': documents.count(),
        })


class ProjectPhaseViewSet(viewsets.ModelViewSet):
    queryset = ProjectPhase.objects.filter(is_deleted=False)
    serializer_class = ProjectPhaseSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        
        return queryset.order_by('sequence', 'id')
    
    @action(detail=True, methods=['post'], url_path='start')
    def start_phase(self, request, pk=None):
        phase = self.get_object()
        if phase.status != ProjectPhase.Status.PENDING:
            return Response(
                {'detail': '阶段状态不允许开始'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        phase.status = ProjectPhase.Status.IN_PROGRESS
        phase.actual_start_date = timezone.now().date()
        phase.save()
        
        serializer = ProjectPhaseSerializer(phase)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='complete')
    def complete_phase(self, request, pk=None):
        phase = self.get_object()
        if phase.status != ProjectPhase.Status.IN_PROGRESS:
            return Response(
                {'detail': '只有进行中的阶段才能完成'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        phase.status = ProjectPhase.Status.COMPLETED
        phase.actual_end_date = timezone.now().date()
        phase.save()
        
        serializer = ProjectPhaseSerializer(phase)
        return Response(serializer.data)


class MilestoneViewSet(viewsets.ModelViewSet):
    queryset = Milestone.objects.filter(is_deleted=False)
    serializer_class = MilestoneSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project')
        phase_id = self.request.query_params.get('phase')
        is_completed = self.request.query_params.get('is_completed')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if phase_id:
            queryset = queryset.filter(phase_id=phase_id)
        if is_completed is not None:
            queryset = queryset.filter(is_completed=is_completed.lower() == 'true')
        
        return queryset.order_by('planned_date')
    
    @action(detail=True, methods=['post'], url_path='complete')
    def complete_milestone(self, request, pk=None):
        milestone = self.get_object()
        if milestone.is_completed:
            return Response(
                {'detail': '里程碑已经完成'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        milestone.is_completed = True
        milestone.actual_date = timezone.now().date()
        milestone.completed_by = request.user
        milestone.save()
        
        serializer = MilestoneSerializer(milestone)
        return Response(serializer.data)


class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return TaskListSerializer
        elif self.action == 'create':
            return TaskCreateSerializer
        return TaskDetailSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project')
        phase_id = self.request.query_params.get('phase')
        assignee_id = self.request.query_params.get('assignee')
        status = self.request.query_params.get('status')
        search = self.request.query_params.get('search')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if phase_id:
            queryset = queryset.filter(phase_id=phase_id)
        if assignee_id:
            queryset = queryset.filter(assignee_id=assignee_id)
        if status:
            queryset = queryset.filter(status=status)
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search) |
                models.Q(description__icontains=search)
            )
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'], url_path='start')
    def start_task(self, request, pk=None):
        task = self.get_object()
        if task.status != Task.Status.TODO:
            return Response(
                {'detail': '只有待办的任务才能开始'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        task.status = Task.Status.IN_PROGRESS
        task.actual_start_date = timezone.now().date()
        task.save()
        
        serializer = TaskDetailSerializer(task)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='submit-review')
    def submit_review(self, request, pk=None):
        task = self.get_object()
        if task.status != Task.Status.IN_PROGRESS:
            return Response(
                {'detail': '只有进行中的任务才能提交审核'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        task.status = Task.Status.REVIEW
        task.save()
        
        serializer = TaskDetailSerializer(task)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='complete')
    def complete_task(self, request, pk=None):
        task = self.get_object()
        if task.status not in [Task.Status.REVIEW, Task.Status.IN_PROGRESS]:
            return Response(
                {'detail': '任务状态不允许完成'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        task.status = Task.Status.COMPLETED
        task.actual_end_date = timezone.now().date()
        task.progress = 100
        task.save()
        
        serializer = TaskDetailSerializer(task)
        return Response(serializer.data)


class ProjectMemberViewSet(viewsets.ModelViewSet):
    queryset = ProjectMember.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ProjectMemberCreateSerializer
        return ProjectMemberSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project')
        user_id = self.request.query_params.get('user')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        return queryset.order_by('-created_at')


class ProjectDocumentViewSet(viewsets.ModelViewSet):
    queryset = ProjectDocument.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ProjectDocumentCreateSerializer
        return ProjectDocumentSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project')
        phase_id = self.request.query_params.get('phase')
        document_type = self.request.query_params.get('document_type')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if phase_id:
            queryset = queryset.filter(phase_id=phase_id)
        if document_type:
            queryset = queryset.filter(document_type=document_type)
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'], url_path='approve')
    def approve_document(self, request, pk=None):
        document = self.get_object()
        if document.is_approved:
            return Response(
                {'detail': '文档已经审批通过'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        document.is_approved = True
        document.approved_by = request.user
        document.approved_at = timezone.now()
        document.save()
        
        serializer = ProjectDocumentSerializer(document)
        return Response(serializer.data)
