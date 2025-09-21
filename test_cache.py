#!/usr/bin/env python3
"""
Тестовый скрипт для проверки Redis кеширования

Этот скрипт демонстрирует работу кеширования в Feature Flags API
и позволяет измерить производительность с кешем и без него.
"""

import asyncio
import time
import requests
import json
from typing import Dict, Any

# Конфигурация тестирования
API_BASE_URL = "http://localhost:8001"
TEST_API_KEY = "QElMs_lLjRd9Aagj7QxCGOufLwTkZf9yjc0kBwj8wwY"  # development key
TEST_FLAGS = ["new_ui", "dark_mode", "beta_features"]
TEST_USER_ATTRS = {
    "user_id": "test_user_123",
    "country": "RU",
    "plan": "premium"
}


def test_api_health():
    """Проверяет доступность API"""
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API доступен: {data}")
            return True
        else:
            print(f"❌ API недоступен: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Ошибка подключения к API: {e}")
        return False


def test_get_flags():
    """Тестирует получение списка флагов"""
    print("\n🔍 Тестирование получения флагов...")
    
    try:
        start_time = time.time()
        response = requests.get(f"{API_BASE_URL}/flags/{TEST_API_KEY}")
        end_time = time.time()
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Флаги получены за {end_time - start_time:.3f}с")
            print(f"   Количество флагов: {len(data)}")
            for flag_name, flag_data in data.items():
                print(f"   - {flag_name}: {flag_data['variant_type']}")
            return True
        else:
            print(f"❌ Ошибка получения флагов: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False


def test_evaluate_flags():
    """Тестирует оценку флагов"""
    print("\n🎯 Тестирование оценки флагов...")
    
    try:
        start_time = time.time()
        response = requests.post(
            f"{API_BASE_URL}/evaluate",
            json={
                "api_key": TEST_API_KEY,
                "flags": TEST_FLAGS,
                "user_attributes": TEST_USER_ATTRS
            }
        )
        end_time = time.time()
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Флаги оценены за {end_time - start_time:.3f}с")
            print(f"   Результаты:")
            for flag_name, value in data['flags'].items():
                print(f"   - {flag_name}: {value}")
            return True
        else:
            print(f"❌ Ошибка оценки флагов: {response.status_code}")
            print(f"   Ответ: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False


def test_cache_performance():
    """Тестирует производительность кеширования"""
    print("\n⚡ Тестирование производительности кеширования...")
    
    # Первый запрос (кеш MISS)
    print("   Первый запрос (кеш MISS):")
    start_time = time.time()
    response1 = requests.post(
        f"{API_BASE_URL}/evaluate",
        json={
            "api_key": TEST_API_KEY,
            "flags": TEST_FLAGS,
            "user_attributes": TEST_USER_ATTRS
        }
    )
    first_request_time = time.time() - start_time
    
    if response1.status_code != 200:
        print(f"❌ Ошибка первого запроса: {response1.status_code}")
        return False
    
    print(f"   Время: {first_request_time:.3f}с")
    
    # Второй запрос (кеш HIT)
    print("   Второй запрос (кеш HIT):")
    start_time = time.time()
    response2 = requests.post(
        f"{API_BASE_URL}/evaluate",
        json={
            "api_key": TEST_API_KEY,
            "flags": TEST_FLAGS,
            "user_attributes": TEST_USER_ATTRS
        }
    )
    second_request_time = time.time() - start_time
    
    if response2.status_code != 200:
        print(f"❌ Ошибка второго запроса: {response2.status_code}")
        return False
    
    print(f"   Время: {second_request_time:.3f}с")
    
    # Сравнение результатов
    if response1.json() == response2.json():
        print("✅ Результаты идентичны")
    else:
        print("❌ Результаты различаются!")
        return False
    
    # Расчет ускорения
    if second_request_time > 0:
        speedup = first_request_time / second_request_time
        print(f"🚀 Ускорение: {speedup:.1f}x")
        
        if speedup > 1.5:
            print("✅ Кеширование работает эффективно!")
        else:
            print("⚠️  Кеширование может работать неэффективно")
    
    return True


def test_cache_invalidation():
    """Тестирует инвалидацию кеша"""
    print("\n🗑️  Тестирование инвалидации кеша...")
    
    try:
        # Инвалидируем кеш
        response = requests.post(f"{API_BASE_URL}/cache/invalidate/{TEST_API_KEY}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Кеш инвалидирован: {data['message']}")
            return True
        else:
            print(f"❌ Ошибка инвалидации кеша: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False


def run_load_test(requests_count: int = 10):
    """Запускает нагрузочный тест"""
    print(f"\n🔥 Нагрузочный тест ({requests_count} запросов)...")
    
    times = []
    successful_requests = 0
    
    for i in range(requests_count):
        try:
            start_time = time.time()
            response = requests.post(
                f"{API_BASE_URL}/evaluate",
                json={
                    "api_key": TEST_API_KEY,
                    "flags": TEST_FLAGS,
                    "user_attributes": {**TEST_USER_ATTRS, "user_id": f"user_{i}"}
                }
            )
            end_time = time.time()
            
            if response.status_code == 200:
                times.append(end_time - start_time)
                successful_requests += 1
            
        except Exception as e:
            print(f"   Ошибка запроса {i+1}: {e}")
    
    if times:
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)
        
        print(f"✅ Успешных запросов: {successful_requests}/{requests_count}")
        print(f"   Среднее время: {avg_time:.3f}с")
        print(f"   Минимальное время: {min_time:.3f}с")
        print(f"   Максимальное время: {max_time:.3f}с")
        
        return True
    else:
        print("❌ Нет успешных запросов")
        return False


def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование Redis кеширования в Feature Flags API")
    print("=" * 60)
    
    # Проверяем доступность API
    if not test_api_health():
        print("\n❌ API недоступен. Убедитесь, что сервис запущен.")
        return
    
    # Базовые тесты
    test_get_flags()
    test_evaluate_flags()
    
    # Тесты производительности
    test_cache_performance()
    
    # Тест инвалидации кеша
    test_cache_invalidation()
    
    # Нагрузочный тест
    run_load_test(20)
    
    print("\n" + "=" * 60)
    print("✅ Тестирование завершено!")
    print("\n💡 Рекомендации:")
    print("   - Проверьте логи FastAPI для информации о кеше")
    print("   - Убедитесь, что Redis запущен и доступен")
    print("   - Настройте TTL в config/settings.py при необходимости")


if __name__ == "__main__":
    main()
