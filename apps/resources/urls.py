from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    ResourcePoolViewSet, ResourceTypeViewSet, ResourceViewSet,
    ReservationRuleViewSet, ResourceReservationViewSet, ResourceUsageLogViewSet,
    QRScanViewSet
)

router = DefaultRouter()
router.register(r'pools', ResourcePoolViewSet, basename='resource-pool')
router.register(r'types', ResourceTypeViewSet, basename='resource-type')
router.register(r'resources', ResourceViewSet, basename='resource')
router.register(r'rules', ReservationRuleViewSet, basename='reservation-rule')
router.register(r'reservations', ResourceReservationViewSet, basename='resource-reservation')
router.register(r'usage-logs', ResourceUsageLogViewSet, basename='resource-usage-log')

urlpatterns = [
    path('', include(router.urls)),
    path('qr/scan/', QRScanViewSet.as_view({'post': 'scan'}), name='qr-scan'),
]
