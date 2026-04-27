from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    ProjectViewSet, ProjectPhaseViewSet, MilestoneViewSet,
    TaskViewSet, ProjectMemberViewSet, ProjectDocumentViewSet
)

router = DefaultRouter()
router.register(r'', ProjectViewSet, basename='project')
router.register(r'(?P<project_pk>\d+)/phases', ProjectPhaseViewSet, basename='project-phase')
router.register(r'(?P<project_pk>\d+)/milestones', MilestoneViewSet, basename='project-milestone')
router.register(r'(?P<project_pk>\d+)/tasks', TaskViewSet, basename='project-task')
router.register(r'(?P<project_pk>\d+)/members', ProjectMemberViewSet, basename='project-member')
router.register(r'(?P<project_pk>\d+)/documents', ProjectDocumentViewSet, basename='project-document')

urlpatterns = [
    path('', include(router.urls)),
    path('phases/', ProjectPhaseViewSet.as_view({'get': 'list'}), name='phase-list'),
    path('phases/<int:pk>/', ProjectPhaseViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='phase-detail'),
    path('phases/<int:pk>/start/', ProjectPhaseViewSet.as_view({'post': 'start_phase'}), name='phase-start'),
    path('phases/<int:pk>/complete/', ProjectPhaseViewSet.as_view({'post': 'complete_phase'}), name='phase-complete'),
    
    path('milestones/', MilestoneViewSet.as_view({'get': 'list', 'post': 'create'}), name='milestone-list'),
    path('milestones/<int:pk>/', MilestoneViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='milestone-detail'),
    path('milestones/<int:pk>/complete/', MilestoneViewSet.as_view({'post': 'complete_milestone'}), name='milestone-complete'),
    
    path('tasks/', TaskViewSet.as_view({'get': 'list', 'post': 'create'}), name='task-list'),
    path('tasks/<int:pk>/', TaskViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='task-detail'),
    path('tasks/<int:pk>/start/', TaskViewSet.as_view({'post': 'start_task'}), name='task-start'),
    path('tasks/<int:pk>/submit-review/', TaskViewSet.as_view({'post': 'submit_review'}), name='task-submit-review'),
    path('tasks/<int:pk>/complete/', TaskViewSet.as_view({'post': 'complete_task'}), name='task-complete'),
]
