from django.db import models
from django.contrib.auth.models import User
import json


class Project(models.Model):
    """Проект для группировки feature flags"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Проект'
        verbose_name_plural = 'Проекты'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Environment(models.Model):
    """Окружение проекта (dev, staging, production)"""
    name = models.CharField(max_length=50)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='environments')
    api_key = models.CharField(max_length=64, unique=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Окружение'
        verbose_name_plural = 'Окружения'
        unique_together = ['name', 'project']
        ordering = ['name']
    
    def save(self, *args, **kwargs):
        if not self.api_key:
            import secrets
            self.api_key = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.project.name} - {self.name}"


class UserSegment(models.Model):
    """Сегмент пользователей для таргетинга флагов"""
    name = models.CharField(max_length=100)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='segments')
    conditions = models.JSONField(default=dict, help_text="Условия сегментации в JSON формате")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Сегмент пользователей'
        verbose_name_plural = 'Сегменты пользователей'
        unique_together = ['name', 'project']
        ordering = ['name']
    
    def __str__(self):
        return f"{self.project.name} - {self.name}"
    
    def matches_user(self, user_attributes):
        """Проверяет, подходит ли пользователь под сегмент"""
        # Простая логика проверки сегмента
        # В реальном проекте здесь была бы более сложная логика
        for key, expected_value in self.conditions.items():
            if key not in user_attributes:
                return False
            if user_attributes[key] != expected_value:
                return False
        return True


class FeatureFlag(models.Model):
    """Feature flag с различными вариантами значений"""
    VARIANT_TYPES = [
        ('boolean', 'Булево значение'),
        ('string', 'Строка'),
        ('number', 'Число'),
        ('json', 'JSON объект'),
    ]
    
    name = models.CharField(max_length=100)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='flags')
    description = models.TextField(blank=True)
    variant_type = models.CharField(max_length=20, choices=VARIANT_TYPES, default='boolean')
    
    # Значения по умолчанию для каждого типа
    default_value = models.JSONField(default=False)
    
    # Таргетинг
    is_active = models.BooleanField(default=True)
    rollout_percentage = models.IntegerField(default=100, help_text="Процент пользователей (0-100)")
    target_segments = models.ManyToManyField(UserSegment, blank=True, related_name='flags')
    
    # Метаданные
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    class Meta:
        verbose_name = 'Feature Flag'
        verbose_name_plural = 'Feature Flags'
        unique_together = ['name', 'project']
        ordering = ['name']
    
    def __str__(self):
        return f"{self.project.name} - {self.name}"
    
    def get_value_for_user(self, user_attributes=None, environment=None):
        """Получает значение флага для конкретного пользователя"""
        if not self.is_active:
            return self.default_value
        
        # Проверяем сегменты
        if self.target_segments.exists():
            if not user_attributes:
                return self.default_value
            
            segment_match = False
            for segment in self.target_segments.all():
                if segment.matches_user(user_attributes):
                    segment_match = True
                    break
            
            if not segment_match:
                return self.default_value
        
        # Проверяем процент rollout
        if self.rollout_percentage < 100:
            if not user_attributes or 'user_id' not in user_attributes:
                return self.default_value
            
            # Простой хеш для определения попадания в процент
            user_hash = hash(str(user_attributes['user_id'])) % 100
            if user_hash >= self.rollout_percentage:
                return self.default_value
        
        # Возвращаем активное значение (в реальном проекте здесь были бы варианты)
        return True if self.variant_type == 'boolean' else self.default_value


class FlagEvaluation(models.Model):
    """Лог оценок флагов для аналитики"""
    flag = models.ForeignKey(FeatureFlag, on_delete=models.CASCADE, related_name='evaluations')
    environment = models.ForeignKey(Environment, on_delete=models.CASCADE)
    user_id = models.CharField(max_length=100, blank=True)
    user_attributes = models.JSONField(default=dict)
    result_value = models.JSONField()
    evaluated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Оценка флага'
        verbose_name_plural = 'Оценки флагов'
        ordering = ['-evaluated_at']
        indexes = [
            models.Index(fields=['flag', 'environment']),
            models.Index(fields=['evaluated_at']),
        ]
    
    def __str__(self):
        return f"{self.flag.name} - {self.result_value}"
