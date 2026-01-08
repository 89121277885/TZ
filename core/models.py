from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone
import uuid


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')

        email = self.normalize_email(email)

        # Если username не предоставлен, создаем из email
        if 'username' not in extra_fields:
            extra_fields['username'] = email.split('@')[0]

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # ДЛЯ DJANGO ADMIN:
    username = models.CharField(
        max_length=150,
        unique=True,
        blank=True,
        null=True,
        help_text='Имя пользователя для входа в админку Django'
    )

    # ДЛЯ НАШЕЙ СИСТЕМЫ:
    email = models.EmailField(unique=True, verbose_name='Email адрес')
    first_name = models.CharField(max_length=150, blank=True, verbose_name='Имя')
    last_name = models.CharField(max_length=150, blank=True, verbose_name='Фамилия')
    middle_name = models.CharField(max_length=150, blank=True, verbose_name='Отчество')

    # ФЛАГИ ДЛЯ ДОСТУПА:
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    is_staff = models.BooleanField(default=False, verbose_name='Доступ к админке')
    is_superuser = models.BooleanField(default=False, verbose_name='Суперпользователь')

    # ДАТЫ:
    date_joined = models.DateTimeField(default=timezone.now, verbose_name='Дата регистрации')
    last_login = models.DateTimeField(null=True, blank=True, verbose_name='Последний вход')
    deleted_at = models.DateTimeField(null=True, blank=True, verbose_name='Дата удаления')

    objects = UserManager()

    # ДЛЯ ВХОДА В API ИСПОЛЬЗУЕМ EMAIL:
    USERNAME_FIELD = 'email'

    # ДЛЯ CREATESUPERUSER КОМАНДЫ:
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users'
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.email

    def get_full_name(self):
        """Возвращает полное имя пользователя"""
        full_name = f'{self.first_name or ""} {self.last_name or ""}'.strip()
        return full_name if full_name else self.email

    def get_short_name(self):
        """Возвращает короткое имя"""
        return self.first_name or self.email.split('@')[0]

    def soft_delete(self):
        """Мягкое удаление пользователя"""
        self.is_active = False
        self.deleted_at = timezone.now()
        self.save()


class ResourceType(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')

    class Meta:
        db_table = 'resource_types'
        verbose_name = 'Тип ресурса'
        verbose_name_plural = 'Типы ресурсов'

    def __str__(self):
        return self.name


class Action(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')

    class Meta:
        db_table = 'actions'
        verbose_name = 'Действие'
        verbose_name_plural = 'Действия'

    def __str__(self):
        return self.name


class Role(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')
    is_default = models.BooleanField(default=False, verbose_name='Роль по умолчанию')

    class Meta:
        db_table = 'roles'
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        return self.name


class UserRole(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_roles', verbose_name='Пользователь')
    role = models.ForeignKey(Role, on_delete=models.CASCADE, verbose_name='Роль')
    assigned_at = models.DateTimeField(auto_now_add=True, verbose_name='Назначена')

    class Meta:
        db_table = 'user_roles'
        unique_together = ['user', 'role']
        verbose_name = 'Роль пользователя'
        verbose_name_plural = 'Роли пользователей'

    def __str__(self):
        return f"{self.user.email} - {self.role.name}"


class Permission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='permissions', verbose_name='Роль')
    resource_type = models.ForeignKey(ResourceType, on_delete=models.CASCADE, verbose_name='Тип ресурса')
    action = models.ForeignKey(Action, on_delete=models.CASCADE, verbose_name='Действие')
    granted = models.BooleanField(default=True, verbose_name='Разрешено')

    class Meta:
        db_table = 'permissions'
        unique_together = ['role', 'resource_type', 'action']
        verbose_name = 'Разрешение'
        verbose_name_plural = 'Разрешения'

    def __str__(self):
        status = "РАЗРЕШЕНО" if self.granted else "ЗАПРЕЩЕНО"
        return f"{self.role.name} - {self.resource_type.name}:{self.action.name} - {status}"


class BusinessObject(models.Model):
    """Модель для вымышленных бизнес-объектов"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='business_objects', verbose_name='Владелец')
    resource_type = models.ForeignKey(ResourceType, on_delete=models.PROTECT, verbose_name='Тип ресурса')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создан')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлен')

    class Meta:
        db_table = 'business_objects'
        verbose_name = 'Бизнес-объект'
        verbose_name_plural = 'Бизнес-объекты'
        ordering = ['-created_at']

    def __str__(self):
        return self.name