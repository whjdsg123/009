from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    DeliverableTypeViewSet, DeliverableViewSet, DeliverableVersionViewSet,
    PlagiarismCheckViewSet, DeliverableReviewViewSet, DeliverableClaimViewSet
)

router = DefaultRouter()
router.register(r'types', DeliverableTypeViewSet, basename='deliverable-type')
router.register(r'deliverables', DeliverableViewSet, basename='deliverable')
router.register(r'versions', DeliverableVersionViewSet, basename='deliverable-version')
router.register(r'plagiarism-checks', PlagiarismCheckViewSet, basename='plagiarism-check')
router.register(r'reviews', DeliverableReviewViewSet, basename='deliverable-review')
router.register(r'claims', DeliverableClaimViewSet, basename='deliverable-claim')

urlpatterns = [
    path('', include(router.urls)),
]
