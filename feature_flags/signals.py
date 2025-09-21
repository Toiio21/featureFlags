"""
Django signals для автоматической инвалидации кеша

Этот модуль содержит сигналы, которые автоматически инвалидируют
Redis кеш при изменении feature flags, окружений или проектов.
"""

import asyncio
import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.conf import settings

from .models import FeatureFlag, Environment, Project

logger = logging.getLogger(__name__)


def invalidate_cache_sync(api_key: str):
    """
    Синхронная функция для инвалидации кеша
    
    Args:
        api_key: API ключ окружения для инвалидации
    """
    try:
        # Импортируем здесь, чтобы избежать циклических импортов
        from sdk.cache import FlagCache
        
        # Запускаем инвалидацию кеша
        FlagCache.invalidate_environment_cache(api_key)
        logger.info(f"Кеш инвалидирован для окружения: {api_key}")
        
    except Exception as e:
        logger.error(f"Ошибка инвалидации кеша для {api_key}: {e}")


@receiver(post_save, sender=FeatureFlag)
def invalidate_cache_on_flag_change(sender, instance, **kwargs):
    """
    Инвалидирует кеш при изменении feature flag
    
    Срабатывает при создании, обновлении или изменении флага
    """
    try:
        # Получаем все активные окружения проекта
        environments = Environment.objects.filter(
            project=instance.project,
            is_active=True
        )
        
        for environment in environments:
            invalidate_cache_sync(environment.api_key)
            
        logger.info(f"Кеш инвалидирован для проекта {instance.project.name} после изменения флага {instance.name}")
        
    except Exception as e:
        logger.error(f"Ошибка инвалидации кеша при изменении флага {instance.name}: {e}")


@receiver(post_delete, sender=FeatureFlag)
def invalidate_cache_on_flag_delete(sender, instance, **kwargs):
    """
    Инвалидирует кеш при удалении feature flag
    """
    try:
        # Получаем все активные окружения проекта
        environments = Environment.objects.filter(
            project=instance.project,
            is_active=True
        )
        
        for environment in environments:
            invalidate_cache_sync(environment.api_key)
            
        logger.info(f"Кеш инвалидирован для проекта {instance.project.name} после удаления флага {instance.name}")
        
    except Exception as e:
        logger.error(f"Ошибка инвалидации кеша при удалении флага {instance.name}: {e}")


@receiver(post_save, sender=Environment)
def invalidate_cache_on_environment_change(sender, instance, **kwargs):
    """
    Инвалидирует кеш при изменении окружения
    """
    try:
        invalidate_cache_sync(instance.api_key)
        logger.info(f"Кеш инвалидирован для окружения {instance.name}")
        
    except Exception as e:
        logger.error(f"Ошибка инвалидации кеша при изменении окружения {instance.name}: {e}")


@receiver(post_save, sender=Project)
def invalidate_cache_on_project_change(sender, instance, **kwargs):
    """
    Инвалидирует кеш при изменении проекта
    """
    try:
        # Получаем все активные окружения проекта
        environments = Environment.objects.filter(
            project=instance,
            is_active=True
        )
        
        for environment in environments:
            invalidate_cache_sync(environment.api_key)
            
        logger.info(f"Кеш инвалидирован для всех окружений проекта {instance.name}")
        
    except Exception as e:
        logger.error(f"Ошибка инвалидации кеша при изменении проекта {instance.name}: {e}")


# Функция для ручной инвалидации кеша из Django Admin
def manual_invalidate_cache(api_key: str):
    """
    Ручная инвалидация кеша для использования в Django Admin
    
    Args:
        api_key: API ключ окружения
        
    Returns:
        bool: True если успешно, False если ошибка
    """
    try:
        invalidate_cache_sync(api_key)
        return True
    except Exception as e:
        logger.error(f"Ошибка ручной инвалидации кеша: {e}")
        return False


# Функция для инвалидации кеша всего проекта
def manual_invalidate_project_cache(project_id: int):
    """
    Ручная инвалидация кеша для всего проекта
    
    Args:
        project_id: ID проекта
        
    Returns:
        bool: True если успешно, False если ошибка
    """
    try:
        # Получаем все активные окружения проекта
        environments = Environment.objects.filter(
            project_id=project_id,
            is_active=True
        )
        
        for environment in environments:
            invalidate_cache_sync(environment.api_key)
            
        logger.info(f"Кеш инвалидирован для всех окружений проекта ID: {project_id}")
        return True
        
    except Exception as e:
        logger.error(f"Ошибка инвалидации кеша проекта {project_id}: {e}")
        return False
