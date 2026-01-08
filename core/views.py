import jwt
from datetime import datetime, timedelta
from django.conf import settings
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import User, Role, Permission, ResourceType, Action, UserRole, BusinessObject
from .serializers import (
    UserRegistrationSerializer,
    UserSerializer,
    LoginSerializer,
    RoleSerializer,
    PermissionSerializer,
    BusinessObjectSerializer
)
from .permissions import HasPermission


@csrf_exempt
def home(request):
    """Главная страница API"""
    return JsonResponse({
        'message': 'Система аутентификации и авторизации',
        'version': '1.0',
        'endpoints': {
            'register': '/api/auth/register/',
            'login': '/api/auth/login/',
            'profile': '/api/auth/profile/',
            'logout': '/api/auth/logout/',
            'delete_account': '/api/auth/delete_account/',
            'business_objects': '/api/business-objects/',
            'invoices': '/api/invoices/',
            'reports': '/api/reports/',
            'roles': '/api/roles/',
            'permissions': '/api/permissions/',
            'admin': '/admin/'
        },
        'documentation': {
            'authentication': 'Используйте JWT токен в заголовке Authorization: Bearer <token>',
            'registration_requirements': 'Пароль: мин 8 символов, заглавная, строчная буква, цифра'
        }
    })


class AuthViewSet(viewsets.ViewSet):
    @action(detail=False, methods=['post'])
    def register(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()

            # Автоматически назначаем роль по умолчанию
            default_role = Role.objects.filter(is_default=True).first()
            if default_role:
                UserRole.objects.get_or_create(user=user, role=default_role)

            return Response({
                'message': 'Регистрация успешна',
                'user': UserSerializer(user).data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def login(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']

            user = User.objects.filter(email=email, is_active=True).first()

            if user and user.check_password(password):
                # Обновляем время последнего входа
                user.last_login = timezone.now()
                user.save()

                # Генерируем JWT токен
                payload = {
                    'user_id': str(user.id),
                    'email': user.email,
                    'exp': datetime.utcnow() + settings.JWT_EXPIRATION_DELTA,
                    'iat': datetime.utcnow()
                }

                token = jwt.encode(
                    payload,
                    settings.JWT_SECRET_KEY,
                    algorithm=settings.JWT_ALGORITHM
                )

                return Response({
                    'token': token,
                    'user': UserSerializer(user).data
                }, status=status.HTTP_200_OK)

            return Response(
                {'error': 'Неверный email или пароль'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def logout(self, request):
        # В JWT-системе обычно токен инвалидируется на клиенте
        return Response({'message': 'Успешный выход из системы'})

    @action(detail=False, methods=['get', 'put'])
    def profile(self, request):
        """Профиль пользователя - с прямой проверкой JWT"""

        # Получаем токен из заголовка
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')

        user = None

        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1].strip()

            try:
                import jwt
                from django.conf import settings

                # Декодируем токен
                payload = jwt.decode(
                    token,
                    settings.JWT_SECRET_KEY,
                    algorithms=[settings.JWT_ALGORITHM]
                )

                user_id = payload.get('user_id')

                if user_id:
                    user = User.objects.filter(id=user_id, is_active=True).first()

            except jwt.ExpiredSignatureError:
                return Response(
                    {'error': 'Токен истек'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            except jwt.InvalidTokenError:
                return Response(
                    {'error': 'Неверный токен'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            except Exception as e:
                return Response(
                    {'error': f'Ошибка аутентификации: {str(e)}'},
                    status=status.HTTP_401_UNAUTHORIZED
                )

        # Если нет токена или не удалось декодировать
        if not user:
            return Response(
                {'error': 'Требуется аутентификация. Отправьте JWT токен в заголовке Authorization: Bearer <token>'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Если пользователь найден
        if request.method == 'GET':
            serializer = UserSerializer(user)
            return Response(serializer.data)

        elif request.method == 'PUT':
            serializer = UserSerializer(user, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['delete'])
    def delete_account(self, request):
        user = request.user

        if not user.is_authenticated:
            return Response(
                {'error': 'Требуется аутентификация'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        user.soft_delete()

        return Response(
            {'message': 'Аккаунт успешно удален'},
            status=status.HTTP_200_OK
        )


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, HasPermission]
    required_permission = ('system', 'manage_roles')

    def get_queryset(self):
        if self.request.user.is_superuser:
            return Role.objects.all()
        return Role.objects.filter(is_default=True)


class PermissionViewSet(viewsets.ModelViewSet):
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [IsAuthenticated, HasPermission]
    required_permission = ('system', 'manage_permissions')


class BusinessObjectViewSet(viewsets.ModelViewSet):
    serializer_class = BusinessObjectSerializer
    permission_classes = [IsAuthenticated, HasPermission]

    def get_required_permission(self):
        # Определяем требуемое разрешение в зависимости от действия
        if self.action == 'list':
            return ('business_object', 'view')
        elif self.action == 'retrieve':
            return ('business_object', 'view')
        elif self.action == 'create':
            return ('business_object', 'create')
        elif self.action == 'update':
            return ('business_object', 'edit')
        elif self.action == 'destroy':
            return ('business_object', 'delete')
        return ('business_object', 'view')

    def get_permissions(self):
        self.required_permission = self.get_required_permission()
        return super().get_permissions()

    def get_queryset(self):
        user = self.request.user

        # Получаем все роли пользователя
        user_roles = UserRole.objects.filter(user=user).values_list('role_id', flat=True)

        # Проверяем разрешения через систему доступа
        if HasPermission.has_access(user, 'business_object', 'view_all'):
            return BusinessObject.objects.all()

        # Возвращаем только объекты, к которым есть доступ
        accessible_objects = []
        all_objects = BusinessObject.objects.all()

        for obj in all_objects:
            if HasPermission.check_object_permission(user, obj, 'view'):
                accessible_objects.append(obj.id)

        return BusinessObject.objects.filter(id__in=accessible_objects)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


# Mock Views для демонстрации
@api_view(['GET'])
@permission_classes([IsAuthenticated, HasPermission])
def mock_invoices(request):
    required_permission = ('invoice', 'view')
    permission = HasPermission()
    permission.required_permission = required_permission

    if not permission.has_permission(request, None):
        return Response(
            {'error': 'Доступ запрещен'},
            status=status.HTTP_403_FORBIDDEN
        )

    mock_data = [
        {'id': 1, 'number': 'INV-001', 'amount': 1000, 'date': '2024-01-15'},
        {'id': 2, 'number': 'INV-002', 'amount': 2500, 'date': '2024-01-16'},
        {'id': 3, 'number': 'INV-003', 'amount': 500, 'date': '2024-01-17'},
    ]

    return Response({'invoices': mock_data})


@api_view(['GET'])
@permission_classes([IsAuthenticated, HasPermission])
def mock_reports(request):
    required_permission = ('report', 'view')
    permission = HasPermission()
    permission.required_permission = required_permission

    if not permission.has_permission(request, None):
        return Response(
            {'error': 'Доступ запрещен'},
            status=status.HTTP_403_FORBIDDEN
        )

    mock_data = [
        {'id': 1, 'name': 'Отчет по продажам', 'type': 'sales', 'period': 'Январь 2024'},
        {'id': 2, 'name': 'Финансовый отчет', 'type': 'finance', 'period': 'Q4 2023'},
        {'id': 3, 'name': 'Отчет по клиентам', 'type': 'clients', 'period': '2023 год'},
    ]

    return Response({'reports': mock_data})