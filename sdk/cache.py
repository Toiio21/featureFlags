"""
Redis кеширование для Feature Flags API

Этот модуль предоставляет утилиты для кеширования данных в Redis,
что значительно повышает производительность API при частых запросах.
"""

import json
import hashlib
import asyncio
from typing import Any, Dict, Optional, List
import redis
from functools import wraps
import logging

# Настройка логирования
logger = logging.getLogger(__name__)

# Конфигурация Redis
def get_cache_config():
    """Получает конфигурацию кеша из Django settings"""
    try:
        import os
        import django
        from django.conf import settings
        
        # Инициализируем Django если не инициализирован
        if not settings.configured:
            os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
            django.setup()
        
        return settings.FEATURE_FLAGS_CACHE
    except (ImportError, AttributeError, Exception):
        # Fallback конфигурация если Django недоступен
        import os
        return {
            'REDIS_URL': os.getenv('REDIS_URL', "redis://localhost:6379/0"),
            'TTL': {
                'flags': 300,
                'evaluation': 60,
                'environment': 600,
            },
            'MAX_CONNECTIONS': 20,
            'RETRY_ON_TIMEOUT': True,
            'ENABLED': True,
        }

# Инициализация конфигурации
CACHE_CONFIG = None
REDIS_URL = "redis://localhost:6379/0"
CACHE_TTL = {
    'flags': 300,
    'evaluation': 60,
    'environment': 600,
}

def init_cache_config():
    """Инициализирует конфигурацию кеша"""
    global CACHE_CONFIG, REDIS_URL, CACHE_TTL
    CACHE_CONFIG = get_cache_config()
    REDIS_URL = CACHE_CONFIG['REDIS_URL']
    CACHE_TTL = CACHE_CONFIG['TTL']
    
    # Обновляем URL в глобальном экземпляре кеша
    global cache
    cache.redis_url = REDIS_URL

# Глобальный Redis пул соединений
redis_pool: Optional[redis.ConnectionPool] = None


class RedisCache:
    """
    Класс для работы с Redis кешем
    
    Предоставляет методы для:
    - Кеширования результатов запросов
    - Инвалидации кеша
    - Управления TTL
    - Сериализации/десериализации данных
    """
    
    def __init__(self, redis_url: str = REDIS_URL):
        self.redis_url = redis_url
        self._pool: Optional[redis.ConnectionPool] = None
    
    def get_pool(self) -> redis.ConnectionPool:
        """Получает или создает пул соединений Redis"""
        if self._pool is None:
            max_conn = CACHE_CONFIG.get('MAX_CONNECTIONS', 20) if CACHE_CONFIG else 20
            retry = CACHE_CONFIG.get('RETRY_ON_TIMEOUT', True) if CACHE_CONFIG else True
            self._pool = redis.ConnectionPool.from_url(
                self.redis_url,
                max_connections=max_conn,
                retry_on_timeout=retry
            )
        return self._pool
    
    def get_redis(self) -> redis.Redis:
        """Получает Redis клиент из пула"""
        pool = self.get_pool()
        return redis.Redis(connection_pool=pool)
    
    def _generate_cache_key(self, prefix: str, *args, **kwargs) -> str:
        """
        Генерирует уникальный ключ кеша
        
        Args:
            prefix: Префикс для ключа (например, 'flags', 'evaluation')
            *args: Позиционные аргументы для ключа
            **kwargs: Именованные аргументы для ключа
            
        Returns:
            Строка ключа кеша
        """
        # Создаем строку из всех аргументов
        key_parts = [prefix] + [str(arg) for arg in args]
        
        # Добавляем именованные аргументы, отсортированные по ключу
        for key in sorted(kwargs.keys()):
            key_parts.append(f"{key}:{kwargs[key]}")
        
        # Создаем хеш для длинных ключей
        key_string = ":".join(key_parts)
        if len(key_string) > 200:  # Redis имеет ограничение на длину ключей
            key_hash = hashlib.md5(key_string.encode()).hexdigest()
            return f"{prefix}:hash:{key_hash}"
        
        return key_string
    
    def get(self, key: str) -> Optional[Any]:
        """
        Получает значение из кеша
        
        Args:
            key: Ключ кеша
            
        Returns:
            Десериализованное значение или None если ключ не найден
        """
        # Проверяем, включен ли кеш
        if CACHE_CONFIG and not CACHE_CONFIG.get('ENABLED', True):
            return None
            
        try:
            redis_client = self.get_redis()
            value = redis_client.get(key)
            
            if value is None:
                return None
            
            # Десериализуем JSON
            return json.loads(value)
            
        except Exception as e:
            logger.error(f"Ошибка получения из кеша {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Сохраняет значение в кеш
        
        Args:
            key: Ключ кеша
            value: Значение для сохранения
            ttl: Время жизни в секундах
            
        Returns:
            True если успешно сохранено
        """
        # Проверяем, включен ли кеш
        if CACHE_CONFIG and not CACHE_CONFIG.get('ENABLED', True):
            return False
            
        try:
            redis_client = self.get_redis()
            
            # Сериализуем в JSON
            serialized_value = json.dumps(value, ensure_ascii=False)
            
            # Сохраняем с TTL
            if ttl:
                redis_client.setex(key, ttl, serialized_value)
            else:
                redis_client.set(key, serialized_value)
            
            logger.debug(f"Сохранено в кеш: {key} (TTL: {ttl})")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка сохранения в кеш {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        Удаляет ключ из кеша
        
        Args:
            key: Ключ для удаления
            
        Returns:
            True если ключ был удален
        """
        try:
            redis_client = self.get_redis()
            result = redis_client.delete(key)
            logger.debug(f"Удален из кеша: {key}")
            return bool(result)
            
        except Exception as e:
            logger.error(f"Ошибка удаления из кеша {key}: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """
        Удаляет все ключи по паттерну
        
        Args:
            pattern: Паттерн для поиска ключей (например, 'flags:*')
            
        Returns:
            Количество удаленных ключей
        """
        try:
            redis_client = self.get_redis()
            keys = redis_client.keys(pattern)
            
            if keys:
                deleted = redis_client.delete(*keys)
                logger.debug(f"Удалено {deleted} ключей по паттерну: {pattern}")
                return deleted
            
            return 0
            
        except Exception as e:
            logger.error(f"Ошибка удаления по паттерну {pattern}: {e}")
            return 0
    
    def health_check(self) -> bool:
        """
        Проверяет доступность Redis
        
        Returns:
            True если Redis доступен
        """
        try:
            redis_client = self.get_redis()
            redis_client.ping()
            return True
        except Exception as e:
            logger.error(f"Redis недоступен: {e}")
            return False


# Глобальный экземпляр кеша
cache = RedisCache()


def cached(ttl: int, key_prefix: str = ""):
    """
    Декоратор для кеширования результатов функций
    
    Args:
        ttl: Время жизни кеша в секундах
        key_prefix: Префикс для ключа кеша
        
    Example:
        @cached(ttl=300, key_prefix="flags")
        async def get_flags(api_key: str):
            # функция будет кешироваться на 5 минут
            pass
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Генерируем ключ кеша
            cache_key = cache._generate_cache_key(
                key_prefix or func.__name__,
                *args,
                **kwargs
            )
            
            # Пытаемся получить из кеша
            cached_result = await cache.get(cache_key)
            if cached_result is not None:
                logger.debug(f"Кеш HIT: {cache_key}")
                return cached_result
            
            # Выполняем функцию
            logger.debug(f"Кеш MISS: {cache_key}")
            result = await func(*args, **kwargs)
            
            # Сохраняем результат в кеш
            if result is not None:
                await cache.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator


# Утилиты для работы с кешем флагов
class FlagCache:
    """Утилиты для кеширования feature flags"""
    
    @staticmethod
    def get_environment_key(api_key: str) -> str:
        """Генерирует ключ кеша для информации об окружении"""
        return f"env:{api_key}"
    
    @staticmethod
    def get_flags_key(api_key: str) -> str:
        """Генерирует ключ кеша для списка флагов"""
        return f"flags:{api_key}"
    
    @staticmethod
    def get_evaluation_key(api_key: str, flags: List[str], user_attrs: Dict) -> str:
        """
        Генерирует ключ кеша для оценки флагов
        
        Args:
            api_key: API ключ окружения
            flags: Список флагов для оценки
            user_attrs: Атрибуты пользователя
            
        Returns:
            Ключ кеша
        """
        # Создаем хеш из атрибутов пользователя для стабильности ключа
        user_hash = hashlib.md5(
            json.dumps(user_attrs, sort_keys=True).encode()
        ).hexdigest()[:8]
        
        flags_str = ",".join(sorted(flags))
        return f"eval:{api_key}:{flags_str}:{user_hash}"
    
    @staticmethod
    def invalidate_environment_cache(api_key: str):
        """Инвалидирует кеш для конкретного окружения"""
        patterns = [
            f"env:{api_key}",
            f"flags:{api_key}",
            f"eval:{api_key}:*"
        ]
        
        for pattern in patterns:
            cache.delete_pattern(pattern)
        
        logger.info(f"Инвалидирован кеш для окружения: {api_key}")
    
    @staticmethod
    def invalidate_project_cache(project_id: int):
        """Инвалидирует кеш для всех окружений проекта"""
        # В реальном проекте здесь был бы запрос к БД для получения API ключей
        # Для простоты инвалидируем все кеши
        patterns = [
            "env:*",
            "flags:*", 
            "eval:*"
        ]
        
        for pattern in patterns:
            cache.delete_pattern(pattern)
        
        logger.info(f"Инвалидирован кеш для проекта: {project_id}")


# Инициализация Redis при старте приложения
def init_redis():
    """Инициализирует соединение с Redis"""
    global redis_pool
    
    try:
        redis_pool = cache.get_pool()
        is_healthy = cache.health_check()
        
        if is_healthy:
            logger.info("Redis кеш успешно инициализирован")
        else:
            logger.warning("Redis недоступен, кеширование отключено")
            
    except Exception as e:
        logger.error(f"Ошибка инициализации Redis: {e}")


# Закрытие соединений при завершении приложения
def close_redis():
    """Закрывает соединения с Redis"""
    global redis_pool
    
    if redis_pool:
        redis_pool.disconnect()
        logger.info("Redis соединения закрыты")
