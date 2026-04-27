from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    CostCategoryViewSet, ProjectBudgetViewSet, BudgetTransactionViewSet, ExpenditureViewSet
)

router = DefaultRouter()
router.register(r'categories', CostCategoryViewSet, basename='cost-category')
router.register(r'budgets', ProjectBudgetViewSet, basename='project-budget')
router.register(r'transactions', BudgetTransactionViewSet, basename='budget-transaction')
router.register(r'expenditures', ExpenditureViewSet, basename='expenditure')

urlpatterns = [
    path('', include(router.urls)),
]
