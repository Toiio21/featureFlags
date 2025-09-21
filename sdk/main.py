from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import os
import django
import requests
import logging
from contextlib import asynccontextmanager
from asgiref.sync import sync_to_async

# Настройка Django
import sys
sys.path.append('/app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from feature_flags.models import Environment, FeatureFlag, FlagEvaluation
from sdk.cache import cache, FlagCache, init_redis, close_redis, init_cache_config

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Управление жизненным циклом приложения
    - Инициализация Redis при старте
    - Закрытие соединений при завершении
    """
    # Инициализация при старте
    logger.info("Запуск Feature Flags SDK...")
    init_cache_config()
    init_redis()
    
    yield
    
    # Очистка при завершении
    logger.info("Завершение работы Feature Flags SDK...")
    close_redis()


app = FastAPI(
    title="Feature Flags SDK",
    description="API для получения значений feature flags с Redis кешированием",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EvaluateRequest(BaseModel):
    api_key: str
    flags: List[str]
    user_attributes: Optional[Dict[str, Any]] = {}


class EvaluateResponse(BaseModel):
    flags: Dict[str, Any]


class FlagValue(BaseModel):
    name: str
    value: Any
    reason: str


@app.get("/")
async def root():
    return {"message": "Feature Flags SDK API"}


@app.post("/evaluate", response_model=EvaluateResponse)
def evaluate_flags(request: EvaluateRequest):
    """
    Оценивает значения feature flags для пользователя с кешированием
    
    Кеширует результаты оценки на 1 минуту для повышения производительности.
    Кеш учитывает API ключ, список флагов и атрибуты пользователя.
    """
    try:
        # Проверяем кеш для всей оценки
        cache_key = FlagCache.get_evaluation_key(
            request.api_key, 
            request.flags, 
            request.user_attributes
        )
        cached_result = cache.get(cache_key)
        
        if cached_result is not None:
            logger.debug(f"Кеш HIT для оценки: {request.api_key}")
            return EvaluateResponse(flags=cached_result)
        
        logger.debug(f"Кеш MISS для оценки: {request.api_key}")
        
        # Находим окружение по API ключу
        environment = Environment.objects.get(
            api_key=request.api_key,
            is_active=True
        )
        
        results = {}
        
        for flag_name in request.flags:
            try:
                flag = FeatureFlag.objects.get(
                    name=flag_name,
                    project=environment.project,
                    is_active=True
                )
                
                # Получаем значение флага
                value = flag.get_value_for_user(request.user_attributes, environment)
                results[flag_name] = value
                
                # Логируем оценку
                FlagEvaluation.objects.create(
                    flag=flag,
                    environment=environment,
                    user_id=request.user_attributes.get('user_id', ''),
                    user_attributes=request.user_attributes,
                    result_value=value
                )
                
            except Exception:
                results[flag_name] = None
        
        # Сохраняем результат в кеш с настройками TTL
        from sdk.cache import CACHE_TTL
        cache.set(cache_key, results, ttl=CACHE_TTL['evaluation'])
        logger.debug(f"Сохранено в кеш: {cache_key}")
        
        return EvaluateResponse(flags=results)
        
    except Exception as e:
        if "DoesNotExist" in str(type(e)):
            raise HTTPException(status_code=401, detail="Invalid API key")
        logger.error(f"Ошибка оценки флагов: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/flags/{api_key}")
def get_all_flags(api_key: str):
    """
    Получает все активные флаги для окружения с кешированием
    
    Кеширует результат на 5 минут для повышения производительности.
    При изменении флагов кеш автоматически инвалидируется.
    """
    try:
        # Проверяем кеш
        cache_key = FlagCache.get_flags_key(api_key)
        cached_result = cache.get(cache_key)
        
        if cached_result is not None:
            logger.debug(f"Кеш HIT для флагов: {api_key}")
            return cached_result
        
        logger.debug(f"Кеш MISS для флагов: {api_key}")
        
        # Получаем данные из БД
        environment = Environment.objects.get(
            api_key=api_key,
            is_active=True
        )
        
        flags = list(FeatureFlag.objects.filter(
            project=environment.project,
            is_active=True
        ))
        
        result = {}
        for flag in flags:
            result[flag.name] = {
                'variant_type': flag.variant_type,
                'default_value': flag.default_value,
                'rollout_percentage': flag.rollout_percentage
            }
        
        # Сохраняем в кеш с настройками TTL
        from sdk.cache import CACHE_TTL
        cache.set(cache_key, result, ttl=CACHE_TTL['flags'])
        logger.debug(f"Сохранено в кеш: {cache_key}")
        
        return result
        
    except Exception as e:
        if "DoesNotExist" in str(type(e)):
            raise HTTPException(status_code=401, detail="Invalid API key")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check():
    """
    Проверка здоровья сервиса
    
    Проверяет доступность как Django, так и Redis
    """
    redis_healthy = cache.health_check()
    
    return {
        "status": "healthy" if redis_healthy else "degraded",
        "service": "feature-flags-sdk",
        "redis": "connected" if redis_healthy else "disconnected"
    }


@app.post("/cache/invalidate/{api_key}")
def invalidate_cache(api_key: str):
    """
    Инвалидирует кеш для конкретного окружения
    
    Используется при изменении флагов в Django Admin
    """
    try:
        # Проверяем, что окружение существует
        environment = Environment.objects.get(
            api_key=api_key,
            is_active=True
        )
        
        # Инвалидируем кеш
        FlagCache.invalidate_environment_cache(api_key)
        
        return {
            "message": f"Кеш инвалидирован для окружения: {environment.name}",
            "project": environment.project.name,
            "environment": environment.name
        }
        
    except Exception as e:
        if "DoesNotExist" in str(type(e)):
            raise HTTPException(status_code=404, detail="Environment not found")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/cache/invalidate/project/{project_id}")
def invalidate_project_cache(project_id: int):
    """
    Инвалидирует кеш для всего проекта
    
    Используется при массовых изменениях флагов
    """
    try:
        from feature_flags.models import Project
        project = Project.objects.get(id=project_id)
        
        # Инвалидируем кеш
        FlagCache.invalidate_project_cache(project_id)
        
        return {
            "message": f"Кеш инвалидирован для проекта: {project.name}",
            "project_id": project_id,
            "project_name": project.name
        }
        
    except Exception as e:
        if "DoesNotExist" in str(type(e)):
            raise HTTPException(status_code=404, detail="Project not found")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
