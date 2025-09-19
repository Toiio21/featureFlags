import os
import django
from django.core.management import execute_from_command_line

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User
from feature_flags.models import Project, Environment, FeatureFlag, UserSegment

def create_sample_data():
    """Создает примеры данных для демонстрации"""
    
    # Создаем суперпользователя если его нет
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        print("Создан суперпользователь: admin/admin123")
    
    admin_user = User.objects.get(username='admin')
    
    # Создаем проект
    project, created = Project.objects.get_or_create(
        name='My App',
        defaults={
            'description': 'Основное приложение',
            'owner': admin_user
        }
    )
    
    if created:
        print(f"Создан проект: {project.name}")
    
    # Создаем окружения
    environments = [
        ('development', 'dev'),
        ('staging', 'staging'),
        ('production', 'prod')
    ]
    
    for env_name, env_key in environments:
        env, created = Environment.objects.get_or_create(
            name=env_name,
            project=project,
            defaults={'is_active': True}
        )
        if created:
            print(f"Создано окружение: {env_name} (API Key: {env.api_key})")
    
    # Создаем сегменты пользователей
    segments_data = [
        ('Premium Users', {'plan': 'premium'}),
        ('Russian Users', {'country': 'RU'}),
        ('Beta Testers', {'beta_tester': True})
    ]
    
    for seg_name, conditions in segments_data:
        segment, created = UserSegment.objects.get_or_create(
            name=seg_name,
            project=project,
            defaults={'conditions': conditions}
        )
        if created:
            print(f"Создан сегмент: {seg_name}")
    
    # Создаем feature flags
    flags_data = [
        ('new_ui', 'boolean', True, 'Новый пользовательский интерфейс', 50),
        ('dark_mode', 'boolean', False, 'Тёмная тема', 100),
        ('beta_features', 'boolean', False, 'Бета функции', 25),
        ('max_file_size', 'number', 10, 'Максимальный размер файла в МБ', 100),
        ('welcome_message', 'string', 'Добро пожаловать!', 'Приветственное сообщение', 100),
    ]
    
    for flag_name, variant_type, default_value, description, rollout in flags_data:
        flag, created = FeatureFlag.objects.get_or_create(
            name=flag_name,
            project=project,
            defaults={
                'variant_type': variant_type,
                'default_value': default_value,
                'description': description,
                'rollout_percentage': rollout,
                'is_active': True,
                'created_by': admin_user
            }
        )
        if created:
            print(f"Создан флаг: {flag_name}")
    
    # Настраиваем таргетинг для некоторых флагов
    premium_segment = UserSegment.objects.get(name='Premium Users', project=project)
    beta_segment = UserSegment.objects.get(name='Beta Testers', project=project)
    
    # Тёмная тема только для премиум пользователей
    dark_mode_flag = FeatureFlag.objects.get(name='dark_mode', project=project)
    dark_mode_flag.target_segments.add(premium_segment)
    
    # Бета функции только для бета тестеров
    beta_features_flag = FeatureFlag.objects.get(name='beta_features', project=project)
    beta_features_flag.target_segments.add(beta_segment)
    
    print("\n=== Данные для тестирования ===")
    print("Django Admin: http://localhost:8000/admin/ (admin/admin123)")
    print("FastAPI SDK: http://localhost:8001/docs")
    print("\nAPI Keys для тестирования:")
    for env in Environment.objects.filter(project=project):
        print(f"  {env.name}: {env.api_key}")

if __name__ == '__main__':
    create_sample_data()
