from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AuthViewSet, RoleViewSet, PermissionViewSet, BusinessObjectViewSet, mock_invoices, mock_reports, home

router = DefaultRouter()
router.register(r'auth', AuthViewSet, basename='auth')
router.register(r'roles', RoleViewSet, basename='roles')
router.register(r'permissions', PermissionViewSet, basename='permissions')
router.register(r'business-objects', BusinessObjectViewSet, basename='business-objects')

urlpatterns = [
    path('', home, name='home'),
    path('', include(router.urls)),
    path('invoices/', mock_invoices, name='mock_invoices'),
    path('reports/', mock_reports, name='mock_reports'),
]