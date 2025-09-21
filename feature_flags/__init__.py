from django.apps import AppConfig


class FeatureFlagsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'feature_flags'
    verbose_name = 'Feature Flags'
    
    def ready(self):
        """
        Инициализация приложения
        
        Импортируем signals для автоматической инвалидации кеша
        """
        import feature_flags.signals