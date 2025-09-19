#!/usr/bin/env python3
"""
Скрипт для быстрого запуска Feature Flags MVP
"""

import subprocess
import sys
import time
import requests
from pathlib import Path

def run_command(command, check=True):
    """Выполняет команду и возвращает результат"""
    print(f"Выполняется: {command}")
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"Ошибка: {result.stderr}")
        sys.exit(1)
    return result

def check_service(url, service_name, timeout=30):
    """Проверяет доступность сервиса"""
    print(f"Проверяем {service_name}...")
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                print(f"✅ {service_name} доступен!")
                return True
        except requests.exceptions.RequestException:
            pass
        time.sleep(2)
    
    print(f"❌ {service_name} недоступен после {timeout} секунд")
    return False

def main():
    print("🚀 Запуск Feature Flags MVP...")
    
    # Проверяем наличие Docker
    docker_result = run_command("docker --version", check=False)
    if docker_result.returncode != 0:
        print("❌ Docker не установлен. Установите Docker и попробуйте снова.")
        sys.exit(1)
    
    docker_compose_result = run_command("docker-compose --version", check=False)
    if docker_compose_result.returncode != 0:
        print("❌ Docker Compose не установлен. Установите Docker Compose и попробуйте снова.")
        sys.exit(1)
    
    print("✅ Docker и Docker Compose найдены")
    
    # Останавливаем существующие контейнеры
    print("🛑 Останавливаем существующие контейнеры...")
    run_command("docker-compose down", check=False)
    
    # Запускаем сервисы
    print("🐳 Запускаем сервисы...")
    run_command("docker-compose up -d")
    
    # Ждём запуска сервисов
    print("⏳ Ждём запуска сервисов...")
    time.sleep(10)
    
    # Проверяем доступность сервисов
    services_ok = True
    
    if not check_service("http://localhost:8000/admin/", "Django Admin"):
        services_ok = False
    
    if not check_service("http://localhost:8001/health", "FastAPI SDK"):
        services_ok = False
    
    if not services_ok:
        print("❌ Не все сервисы запустились. Проверьте логи:")
        run_command("docker-compose logs")
        sys.exit(1)
    
    # Создаём примеры данных
    print("📊 Создаём примеры данных...")
    run_command("docker-compose exec -T django python create_sample_data.py")
    
    print("\n🎉 Feature Flags MVP успешно запущен!")
    print("\n📋 Доступные сервисы:")
    print("  • Django Admin: http://localhost:8000/admin/ (admin/admin123)")
    print("  • FastAPI SDK: http://localhost:8001/docs")
    print("  • PostgreSQL: localhost:5432 (postgres/postgres)")
    print("  • Redis: localhost:6379")
    
    print("\n🔑 API Keys для тестирования:")
    print("  • development: проверьте в Django Admin")
    print("  • staging: проверьте в Django Admin") 
    print("  • production: проверьте в Django Admin")
    
    print("\n📖 Документация: README.md")
    print("\n🛑 Для остановки: docker-compose down")

if __name__ == "__main__":
    main()
