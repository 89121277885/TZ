import jwt
from django.conf import settings
from django.utils.deprecation import MiddlewareMixin
from django.http import JsonResponse
from django.contrib.auth.models import AnonymousUser
from core.models import User


class JWTAuthenticationMiddleware(MiddlewareMixin):
    """
    Middleware для JWT аутентификации.
    Устанавливает request.user для DRF.
    """

    def process_request(self, request):
        # Получаем заголовок Authorization
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')

        # Если нет заголовка или не начинается с Bearer
        if not auth_header or not auth_header.startswith('Bearer '):
            request.user = AnonymousUser()
            return None

        # Извлекаем токен
        token = auth_header.split(' ')[1].strip()

        if not token:
            request.user = AnonymousUser()
            return None

        try:
            # Декодируем JWT токен
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )

            # Получаем user_id из payload
            user_id = payload.get('user_id')

            if user_id:
                # Ищем пользователя
                try:
                    user = User.objects.get(id=user_id, is_active=True)
                    # КРИТИЧЕСКИ ВАЖНО: устанавливаем атрибуты для DRF
                    user.is_authenticated = True
                    user._authenticated = True
                    request.user = user
                    request._cached_user = user

                    # Также устанавливаем в META для совместимости
                    request.META['HTTP_X_AUTHENTICATED_USER'] = str(user.id)

                except User.DoesNotExist:
                    request.user = AnonymousUser()

        except jwt.ExpiredSignatureError:
            return JsonResponse(
                {'error': 'Token has expired'},
                status=401
            )
        except jwt.InvalidTokenError:
            request.user = AnonymousUser()
        except Exception as e:
            print(f"JWT Middleware error: {e}")
            request.user = AnonymousUser()

        return None

    def process_view(self, request, view_func, view_args, view_kwargs):
        """Дополнительная обработка перед вызовом view"""
        # Убеждаемся что user установлен
        if not hasattr(request, 'user') or request.user is None:
            request.user = AnonymousUser()
        return None