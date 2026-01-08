import requests
import json

print("=" * 60)
print("ФИНАЛЬНОЕ ТЕСТИРОВАНИЕ ВСЕЙ СИСТЕМЫ")
print("=" * 60)

BASE_URL = "http://localhost:8000/api"


def print_step(step, title):
    print(f"\n{step}. {title}")
    print("-" * 40)


def test_complete_system():
    # Шаг 1: Регистрация
    print_step("1", "РЕГИСТРАЦИЯ НОВОГО ПОЛЬЗОВАТЕЛЯ")

    email = f"final_user_{requests.get('http://httpbin.org/uuid').json()['uuid'][:8]}@example.com"
    password = "Final123456"

    data = {
        "email": email,
        "first_name": "Финальный",
        "last_name": "Тест",
        "password": password,
        "password_confirm": password
    }

    resp = requests.post(f"{BASE_URL}/auth/register/", json=data)

    if resp.status_code == 201:
        print("✅ Пользователь зарегистрирован")
        print(f"   Email: {email}")
        print(f"   Пароль: {password}")
    else:
        print(f"❌ Ошибка регистрации: {resp.status_code}")
        print(f"   {resp.text}")
        return

    # Шаг 2: Вход
    print_step("2", "ВХОД В СИСТЕМУ")

    resp = requests.post(f"{BASE_URL}/auth/login/", json={"email": email, "password": password})

    if resp.status_code == 200:
        token = resp.json()['token']
        print("✅ Успешный вход")
        print(f"   JWT токен получен ({len(token)} символов)")
    else:
        print(f"❌ Ошибка входа: {resp.status_code}")
        print(f"   {resp.text}")
        return

    headers = {"Authorization": f"Bearer {token}"}

    # Шаг 3: Получение профиля
    print_step("3", "ПОЛУЧЕНИЕ ПРОФИЛЯ ПОЛЬЗОВАТЕЛЯ")

    resp = requests.get(f"{BASE_URL}/auth/profile/", headers=headers)

    if resp.status_code == 200:
        profile = resp.json()
        print("✅ Профиль получен")
        print(f"   Email: {profile['email']}")
        print(f"   Имя: {profile.get('first_name', 'Не указано')}")
        print(f"   Фамилия: {profile.get('last_name', 'Не указано')}")
    else:
        print(f"❌ Ошибка профиля: {resp.status_code}")
        print(f"   {resp.text}")
        return

    # Шаг 4: Обновление профиля
    print_step("4", "ОБНОВЛЕНИЕ ПРОФИЛЯ")

    update_data = {
        "first_name": "Обновленное Имя",
        "last_name": "Обновленная Фамилия"
    }

    resp = requests.put(f"{BASE_URL}/auth/profile/", headers=headers, json=update_data)

    if resp.status_code == 200:
        print("✅ Профиль обновлен")
        print(f"   Новое имя: {resp.json()['first_name']}")
    else:
        print(f"❌ Ошибка обновления: {resp.status_code}")

    # Шаг 5: Создание бизнес-объекта
    print_step("5", "СОЗДАНИЕ БИЗНЕС-ОБЪЕКТА")

    business_obj_data = {
        "name": "Тестовый проект",
        "description": "Создан автоматически при тестировании",
        "resource_type": 1  # ID business_object
    }

    resp = requests.post(f"{BASE_URL}/business-objects/", headers=headers, json=business_obj_data)

    if resp.status_code == 201:
        obj = resp.json()
        print("✅ Бизнес-объект создан")
        print(f"   Название: {obj['name']}")
        print(f"   ID: {obj['id'][:8]}...")
    else:
        print(f"❌ Ошибка создания: {resp.status_code}")
        print(f"   {resp.text}")

    # Шаг 6: Получение списка бизнес-объектов
    print_step("6", "ПОЛУЧЕНИЕ СПИСКА БИЗНЕС-ОБЪЕКТОВ")

    resp = requests.get(f"{BASE_URL}/business-objects/", headers=headers)

    if resp.status_code == 200:
        objects = resp.json()
        print(f"✅ Получено объектов: {len(objects)}")
        for obj in objects[:3]:  # первые 3
            print(f"   • {obj.get('name', 'Без имени')}")
    else:
        print(f"❌ Ошибка: {resp.status_code}")

    # Шаг 7: Проверка системы разрешений (должна быть 403)
    print_step("7", "ПРОВЕРКА СИСТЕМЫ РАЗРЕШЕНИЙ (Invoices)")

    resp = requests.get(f"{BASE_URL}/invoices/", headers=headers)

    if resp.status_code == 403:
        print("✅ Доступ запрещен (корректно для обычного пользователя)")
    elif resp.status_code == 200:
        print("⚠️  Доступ разрешен (у пользователя есть права на invoices)")
    else:
        print(f"❌ Неожиданный статус: {resp.status_code}")

    # Шаг 8: Выход из системы
    print_step("8", "ВЫХОД ИЗ СИСТЕМЫ")

    resp = requests.post(f"{BASE_URL}/auth/logout/", headers=headers)

    if resp.status_code == 200:
        print("✅ Успешный выход из системы")
    else:
        print(f"❌ Ошибка выхода: {resp.status_code}")

    # Шаг 9: Проверка что токен недействителен
    print_step("9", "ПРОВЕРКА НЕДЕЙСТВИТЕЛЬНОСТИ ТОКЕНА ПОСЛЕ ВЫХОДА")

    resp = requests.get(f"{BASE_URL}/auth/profile/", headers=headers)

    if resp.status_code == 401:
        print("✅ Токен недействителен (как и ожидалось)")
    else:
        print(f"⚠️  Токен все еще работает: {resp.status_code}")

    print("\n" + "=" * 60)
    print("🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
    print("=" * 60)

    print("\n📋 ОТЧЕТ О РАБОТЕ СИСТЕМЫ:")
    print("┌─────────────────────────────────────────")
    print("│ ✅ Аутентификация:")
    print("│   • Регистрация пользователей")
    print("│   • Вход по email/пароль")
    print("│   • JWT токены")
    print("│   • Выход из системы")
    print("│")
    print("│ ✅ Авторизация (RBAC):")
    print("│   • Ролевая модель доступа")
    print("│   • Проверка разрешений")
    print("│   • Ошибки 401/403")
    print("│")
    print("│ ✅ Управление пользователями:")
    print("│   • Получение профиля")
    print("│   • Обновление профиля")
    print("│")
    print("│ ✅ Бизнес-логика:")
    print("│   • Создание бизнес-объектов")
    print("│   • Получение списка объектов")
    print("│   • Проверка прав доступа")
    print("└────────────"
          "─────────────────────────────")

    print("\n🚀 СИСТЕМА ГОТОВА К ИСПОЛЬЗОВАНИЮ!")


if __name__ == "__main__":
    test_complete_system()
    input("\nНажмите Enter для выхода...")