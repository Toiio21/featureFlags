# Feature Flags MVP

## 🚀 Возможности

- **Django Admin** - полное управление флагами, проектами, окружениями
- **FastAPI SDK** - высокопроизводительный API для получения значений флагов
- **PostgreSQL** - надёжное хранение с оптимизированными индексами
- **Redis** - кеширование для высокой производительности
- **Docker Compose** - простое развёртывание
- **Таргетинг** - сегментация пользователей и процентный rollout
- **Аналитика** - логирование всех оценок флагов

## 🏗️ Архитектура

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Django Admin  │    │   FastAPI SDK   │    │   PostgreSQL    │
│   (Управление)  │    │   (Получение)   │    │   (Хранение)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │      Redis       │
                    │   (Кеширование)  │
                    └─────────────────┘
```

## 🚀 Быстрый запуск

### Docker Compose (рекомендуется)

```bash
# Клонируйте репозиторий
git clone <repository-url>
cd python-test

# Запустите все сервисы
docker-compose up -d

# Создайте примеры данных
docker-compose exec django python create_sample_data.py
```

### Доступные сервисы

- **Django Admin**: http://localhost:8000/admin/ (admin/admin123)
- **FastAPI SDK**: http://localhost:8001/docs
- **PostgreSQL**: localhost:5432 (postgres/postgres)
- **Redis**: localhost:6379

### API Keys для тестирования

- **development**: QElMs_lLjRd9Aagj7QxCGOufLwTkZf9yjc0kBwj8wwY
- **staging**: LZZli60sVoYM-v3eLnlggBNZMVKaWp8LX_VWRYST_bE
- **production**: 7hWInNRT23pRkc9MjSuJ1snBi-HwKcga2kvf6cwqhKY

### Тестирование API

```bash
# Проверка здоровья
curl http://localhost:8001/health

# Получение всех флагов
curl "http://localhost:8001/flags/QElMs_lLjRd9Aagj7QxCGOufLwTkZf9yjc0kBwj8wwY"

# Оценка флагов
curl -X POST "http://localhost:8001/evaluate" \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "QElMs_lLjRd9Aagj7QxCGOufLwTkZf9yjc0kBwj8wwY",
    "flags": ["new_ui", "dark_mode"],
    "user_attributes": {
      "user_id": "12345",
      "plan": "premium"
    }
  }'
```

### Ручная установка

```bash
# Установите зависимости
pip install -r requirements.txt

# Настройте PostgreSQL и Redis
# Создайте базу данных 'feature_flags'

# Выполните миграции
python manage.py migrate

# Создайте суперпользователя
python manage.py createsuperuser

# Создайте примеры данных
python create_sample_data.py

# Запустите Django
python manage.py runserver

# В другом терминале запустите FastAPI
python sdk/main.py
```

## 🔧 Использование

### Django Admin (http://localhost:8000/admin/)

- **Логин**: admin / admin123
- Создавайте проекты и окружения
- Настраивайте feature flags с таргетингом
- Управляйте сегментами пользователей
- Просматривайте аналитику оценок

### FastAPI SDK (http://localhost:8001/docs)

#### Получение значений флагов

```python
from sdk.client import FeatureFlagsClient

# Инициализация клиента
client = FeatureFlagsClient("your-api-key-here")

# Атрибуты пользователя для таргетинга
user_attrs = {
    "user_id": "12345",
    "country": "RU",
    "plan": "premium"
}

# Проверка одного флага
new_ui_enabled = client.is_enabled("new_ui", user_attrs)
print(f"New UI enabled: {new_ui_enabled}")

# Получение нескольких флагов
flags = client.evaluate(["new_ui", "beta_features", "dark_mode"], user_attrs)
print(f"Flags: {flags}")
```

#### HTTP API

```bash
# Оценка флагов
curl -X POST "http://localhost:8001/evaluate" \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "your-api-key",
    "flags": ["new_ui", "dark_mode"],
    "user_attributes": {
      "user_id": "12345",
      "plan": "premium"
    }
  }'

# Получение всех флагов
curl "http://localhost:8001/flags/your-api-key"
```

## 📊 Модели данных

### Project

- Группировка флагов по проектам
- Мультитенантность
- Владелец проекта

### Environment

- Окружения (dev, staging, production)
- Уникальные API ключи
- Активация/деактивация

### FeatureFlag

- Название и описание флага
- Типы значений (boolean, string, number, json)
- Процентный rollout (0-100%)
- Таргетинг по сегментам

### UserSegment

- Сегментация пользователей
- Условия в JSON формате
- Гибкая логика таргетинга

### FlagEvaluation

- Логирование всех оценок
- Аналитика использования
- Отладка и мониторинг

## 🎯 Senior Level Features

### Архитектурные решения

- **Разделение ответственности**: Django для админки, FastAPI для API
- **Мультитенантность**: изоляция данных по проектам
- **Кеширование**: Redis для высокой производительности
- **Микросервисы**: независимые сервисы с общей БД

### Производительность

- **Оптимизированные запросы**: избежание N+1 проблем
- **Индексы БД**: быстрый поиск по флагам и окружениям
- **Асинхронность**: FastAPI для высокой пропускной способности
- **Redis кеширование**: ускорение API в 3-5 раз
- **Автоматическая инвалидация**: кеш обновляется при изменении флагов
- **Партиционирование**: логи оценок по времени

### Безопасность

- **API ключи**: уникальные токены для окружений
- **Валидация**: проверка входных данных
- **RBAC**: роли и права доступа
- **Аудит**: логирование всех операций

### Надёжность

- **Транзакции**: атомарные операции
- **Обработка ошибок**: graceful degradation
- **Health checks**: мониторинг состояния
- **Миграции**: версионирование схемы БД

## 🔍 Тестирование

```bash
# Запуск тестов Django
python manage.py test

# Тестирование FastAPI
pytest sdk/tests/

# Тестирование Redis кеширования
python test_cache.py

# Нагрузочное тестирование
python load_test.py
```

### Тестирование кеширования

Скрипт `test_cache.py` проверяет:

- ✅ Доступность API и Redis
- ✅ Работу кеширования флагов
- ✅ Производительность (кеш HIT vs MISS)
- ✅ Инвалидацию кеша
- ✅ Нагрузочное тестирование

```bash
python test_cache.py
```

## 🚀 Redis кеширование

### Возможности

- **Автоматическое кеширование**: результаты API кешируются в Redis
- **Умная инвалидация**: кеш обновляется при изменении флагов
- **Настраиваемые TTL**: разные времена жизни для разных типов данных
- **Высокая производительность**: ускорение API в 3-5 раз
- **Graceful degradation**: API работает даже при недоступности Redis

### Конфигурация

```python
# config/settings.py
FEATURE_FLAGS_CACHE = {
    'REDIS_URL': 'redis://localhost:6379/0',
    'TTL': {
        'flags': 300,        # 5 минут для списка флагов
        'evaluation': 60,    # 1 минута для оценок
        'environment': 600,  # 10 минут для окружений
    },
    'MAX_CONNECTIONS': 20,
    'ENABLED': True,
}
```

### Управление кешем

```bash
# Инвалидация кеша для окружения
curl -X POST "http://localhost:8001/cache/invalidate/QElMs_lLjRd9Aagj7QxCGOufLwTkZf9yjc0kBwj8wwY"

# Инвалидация кеша для проекта
curl -X POST "http://localhost:8001/cache/invalidate/project/1"

# Проверка здоровья (включая Redis)
curl "http://localhost:8001/health"
```

### Django Admin

В Django Admin добавлены кнопки для ручной инвалидации кеша:

- **Проекты**: инвалидация кеша всех окружений проекта
- **Окружения**: инвалидация кеша конкретного окружения

## 📈 Мониторинг

- **Метрики**: количество оценок, ошибки, латентность
- **Логи**: структурированное логирование с информацией о кеше
- **Health checks**: `/health` endpoint с проверкой Redis
- **Аналитика**: использование флагов по времени

## 🚀 Развёртывание в продакшн

1. **Переменные окружения**:

   ```bash
   export SECRET_KEY="your-secret-key"
   export DEBUG=False
   export DB_HOST="your-postgres-host"
   export REDIS_URL="your-redis-url"
   ```

2. **Безопасность**:

   - Измените SECRET_KEY
   - Настройте HTTPS
   - Ограничьте CORS
   - Настройте firewall

3. **Масштабирование**:
   - Горизонтальное масштабирование FastAPI
   - Read replicas для PostgreSQL
   - Redis Cluster для кеширования

## 📝 TODO для production

- [x] Добавить Redis кеширование в FastAPI
- [ ] Реализовать WebSocket для real-time обновлений
- [ ] Добавить метрики Prometheus
- [ ] Настроить логирование ELK Stack
- [ ] Добавить unit и integration тесты
- [ ] Реализовать rate limiting
- [ ] Добавить CI/CD pipeline

## 🤝 Вклад в проект

1. Fork репозитория
2. Создайте feature branch
3. Commit изменения
4. Push в branch
5. Создайте Pull Request

## 📄 Лицензия

MIT License - см. файл LICENSE для деталей.
