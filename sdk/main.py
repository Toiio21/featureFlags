from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import os
import django
import requests

# Настройка Django
import sys
sys.path.append('/app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from feature_flags.models import Environment, FeatureFlag, FlagEvaluation

app = FastAPI(
    title="Feature Flags SDK",
    description="API для получения значений feature flags",
    version="1.0.0"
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
    Оценивает значения feature flags для пользователя
    """
    try:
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
                
            except FeatureFlag.DoesNotExist:
                results[flag_name] = None
        
        return EvaluateResponse(flags=results)
        
    except Environment.DoesNotExist:
        raise HTTPException(status_code=401, detail="Invalid API key")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/flags/{api_key}")
def get_all_flags(api_key: str):
    """
    Получает все активные флаги для окружения
    """
    try:
        environment = Environment.objects.get(
            api_key=api_key,
            is_active=True
        )
        
        flags = FeatureFlag.objects.filter(
            project=environment.project,
            is_active=True
        )
        
        result = {}
        for flag in flags:
            result[flag.name] = {
                'variant_type': flag.variant_type,
                'default_value': flag.default_value,
                'rollout_percentage': flag.rollout_percentage
            }
        
        return result
        
    except Environment.DoesNotExist:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/health")
def health_check():
    """Проверка здоровья сервиса"""
    return {"status": "healthy", "service": "feature-flags-sdk"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
