from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    NotificationTemplateViewSet, NotificationViewSet, TodoItemViewSet,
    NotificationSettingViewSet, NotificationLogViewSet
)

router = DefaultRouter()
router.register(r'templates', NotificationTemplateViewSet, basename='notification-template')
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'todos', TodoItemViewSet, basename='todo-item')
router.register(r'settings', NotificationSettingViewSet, basename='notification-setting')
router.register(r'logs', NotificationLogViewSet, basename='notification-log')

urlpatterns = [
    path('', include(router.urls)),
]
