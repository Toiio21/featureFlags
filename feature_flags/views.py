from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db.models import Q
from .models import Project, FeatureFlag, Environment, FlagEvaluation
from .serializers import ProjectSerializer, FeatureFlagSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    
    def get_queryset(self):
        return Project.objects.filter(owner=self.request.user)


class FeatureFlagViewSet(viewsets.ModelViewSet):
    queryset = FeatureFlag.objects.all()
    serializer_class = FeatureFlagSerializer
    
    def get_queryset(self):
        return FeatureFlag.objects.filter(project__owner=self.request.user)


def evaluate_flags(request):
    """FastAPI endpoint для оценки флагов"""
    from django.http import JsonResponse
    import json
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed'}, status=405)
    
    try:
        data = json.loads(request.body)
        api_key = data.get('api_key')
        flags = data.get('flags', [])
        user_attributes = data.get('user_attributes', {})
        
        if not api_key:
            return JsonResponse({'error': 'api_key is required'}, status=400)
        
        # Находим окружение по API ключу
        environment = get_object_or_404(Environment, api_key=api_key, is_active=True)
        
        results = {}
        
        for flag_name in flags:
            try:
                flag = FeatureFlag.objects.get(
                    name=flag_name,
                    project=environment.project,
                    is_active=True
                )
                
                # Получаем значение флага
                value = flag.get_value_for_user(user_attributes, environment)
                results[flag_name] = value
                
                # Логируем оценку
                FlagEvaluation.objects.create(
                    flag=flag,
                    environment=environment,
                    user_id=user_attributes.get('user_id', ''),
                    user_attributes=user_attributes,
                    result_value=value
                )
                
            except FeatureFlag.DoesNotExist:
                results[flag_name] = None
        
        return JsonResponse({'flags': results})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
