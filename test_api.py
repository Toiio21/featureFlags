#!/usr/bin/env python3
"""
Пример использования Feature Flags SDK
"""

import requests
import json
import time

def test_feature_flags():
    """Тестирует работу Feature Flags API"""
    
    # Получаем API ключ из Django Admin (в реальном проекте это было бы в переменных окружения)
    api_key = "test-api-key"  # Замените на реальный API ключ
    
    base_url = "http://localhost:8001"
    
    print("🧪 Тестирование Feature Flags API...")
    
    # Тест 1: Проверка здоровья сервиса
    print("\n1. Проверка здоровья сервиса...")
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✅ Сервис работает")
        else:
            print(f"❌ Ошибка: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Сервис недоступен: {e}")
        return
    
    # Тест 2: Получение всех флагов
    print("\n2. Получение всех флагов...")
    try:
        response = requests.get(f"{base_url}/flags/{api_key}")
        if response.status_code == 200:
            flags = response.json()
            print(f"✅ Найдено {len(flags)} флагов:")
            for flag_name, flag_info in flags.items():
                print(f"   • {flag_name}: {flag_info['default_value']} ({flag_info['variant_type']})")
        else:
            print(f"❌ Ошибка: {response.status_code} - {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Ошибка запроса: {e}")
    
    # Тест 3: Оценка флагов для разных пользователей
    print("\n3. Оценка флагов для разных пользователей...")
    
    test_users = [
        {
            "name": "Обычный пользователь",
            "attributes": {"user_id": "user1", "plan": "free", "country": "RU"}
        },
        {
            "name": "Премиум пользователь",
            "attributes": {"user_id": "user2", "plan": "premium", "country": "RU"}
        },
        {
            "name": "Бета тестер",
            "attributes": {"user_id": "user3", "plan": "free", "country": "US", "beta_tester": True}
        }
    ]
    
    flags_to_test = ["new_ui", "dark_mode", "beta_features", "max_file_size"]
    
    for user in test_users:
        print(f"\n   👤 {user['name']}:")
        try:
            response = requests.post(
                f"{base_url}/evaluate",
                json={
                    "api_key": api_key,
                    "flags": flags_to_test,
                    "user_attributes": user["attributes"]
                }
            )
            
            if response.status_code == 200:
                results = response.json()["flags"]
                for flag_name, value in results.items():
                    print(f"      • {flag_name}: {value}")
            else:
                print(f"      ❌ Ошибка: {response.status_code} - {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"      ❌ Ошибка запроса: {e}")
    
    # Тест 4: Нагрузочное тестирование
    print("\n4. Нагрузочное тестирование (10 запросов)...")
    start_time = time.time()
    
    success_count = 0
    for i in range(10):
        try:
            response = requests.post(
                f"{base_url}/evaluate",
                json={
                    "api_key": api_key,
                    "flags": ["new_ui"],
                    "user_attributes": {"user_id": f"load_test_{i}"}
                },
                timeout=5
            )
            if response.status_code == 200:
                success_count += 1
        except requests.exceptions.RequestException:
            pass
    
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"✅ Успешно: {success_count}/10 запросов")
    print(f"⏱️ Время выполнения: {duration:.2f} секунд")
    print(f"📊 RPS: {success_count/duration:.2f} запросов/сек")
    
    print("\n🎉 Тестирование завершено!")

if __name__ == "__main__":
    test_feature_flags()
