from rest_framework import permissions
from .models import UserRole, Permission, ResourceType, Action


class HasPermission(permissions.BasePermission):
    """
    Кастомная система разрешений на основе ролей и разрешений
    """

    def has_permission(self, request, view):
        # Если путь требует аутентификации - проверяем
        protected_paths = [
            '/api/auth/profile/',
            '/api/business-objects/',
            '/api/invoices/',
            '/api/reports/',
            '/api/roles/',
            '/api/permissions/',
        ]

        current_path = request.path

        # Если это защищенный путь
        if any(current_path.startswith(path) for path in protected_paths):
            # Проверяем аутентификацию
            if not request.user or not request.user.is_authenticated:
                return False

        # Если представление не требует конкретного разрешения
        if not hasattr(view, 'required_permission'):
            return True

        user = request.user

        # Суперпользователь имеет все права
        if hasattr(user, 'is_superuser') and user.is_superuser:
            return True

        # Если пользователь не аутентифицирован
        if not user or not user.is_authenticated:
            return False

        # Проверяем доступ
        resource, action = view.required_permission
        return self.has_access(user, resource, action)

    @staticmethod
    def has_access(user, resource_name, action_name):
        """Проверяет доступ пользователя к ресурсу и действию"""

        # Если пользователь не аутентифицирован
        if not user or not user.is_authenticated:
            return False

        # Получаем все роли пользователя
        user_roles = UserRole.objects.filter(user=user).values_list('role_id', flat=True)

        if not user_roles:
            return False

        # Получаем ресурс и действие
        try:
            resource_type = ResourceType.objects.get(name=resource_name)
            action = Action.objects.get(name=action_name)
        except (ResourceType.DoesNotExist, Action.DoesNotExist):
            return False

        # Ищем разрешение
        permission = Permission.objects.filter(
            role_id__in=user_roles,
            resource_type=resource_type,
            action=action
        ).first()

        return permission.granted if permission else False