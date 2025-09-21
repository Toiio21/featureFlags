from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import path, reverse
from django.shortcuts import render
from django.contrib import messages
from .models import Project, Environment, UserSegment, FeatureFlag, FlagEvaluation
from .signals import manual_invalidate_cache, manual_invalidate_project_cache


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'created_at']
    list_filter = ['created_at', 'owner']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    def get_urls(self):
        """Добавляем кастомные URL для инвалидации кеша"""
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:project_id>/invalidate-cache/',
                self.admin_site.admin_view(self.invalidate_cache_view),
                name='feature_flags_project_invalidate_cache',
            ),
        ]
        return custom_urls + urls
    
    def invalidate_cache_view(self, request, project_id):
        """Представление для инвалидации кеша проекта"""
        try:
            project = Project.objects.get(id=project_id)
            
            if request.method == 'POST':
                success = manual_invalidate_project_cache(project_id)
                if success:
                    messages.success(request, f'Кеш успешно инвалидирован для проекта "{project.name}"')
                else:
                    messages.error(request, f'Ошибка при инвалидации кеша для проекта "{project.name}"')
                
                return HttpResponseRedirect(reverse('admin:feature_flags_project_changelist'))
            
            # GET запрос - показываем подтверждение
            context = {
                'title': f'Инвалидация кеша для проекта "{project.name}"',
                'project': project,
                'opts': self.model._meta,
                'has_change_permission': self.has_change_permission(request),
            }
            return render(request, 'admin/feature_flags/project/invalidate_cache.html', context)
            
        except Project.DoesNotExist:
            messages.error(request, 'Проект не найден')
            return HttpResponseRedirect(reverse('admin:feature_flags_project_changelist'))
    
    def response_change(self, request, obj):
        """Добавляем кнопку инвалидации кеша в форму редактирования"""
        if '_invalidate_cache' in request.POST:
            success = manual_invalidate_project_cache(obj.id)
            if success:
                messages.success(request, f'Кеш успешно инвалидирован для проекта "{obj.name}"')
            else:
                messages.error(request, f'Ошибка при инвалидации кеша для проекта "{obj.name}"')
            return HttpResponseRedirect(request.path)
        
        return super().response_change(request, obj)


@admin.register(Environment)
class EnvironmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'project', 'is_active', 'created_at']
    list_filter = ['is_active', 'project', 'created_at']
    search_fields = ['name', 'project__name']
    readonly_fields = ['api_key', 'created_at']
    
    def save_model(self, request, obj, form, change):
        if not change:  # При создании нового объекта
            import secrets
            obj.api_key = secrets.token_urlsafe(32)
        super().save_model(request, obj, form, change)
    
    def response_change(self, request, obj):
        """Добавляем кнопку инвалидации кеша в форму редактирования"""
        if '_invalidate_cache' in request.POST:
            success = manual_invalidate_cache(obj.api_key)
            if success:
                messages.success(request, f'Кеш успешно инвалидирован для окружения "{obj.name}"')
            else:
                messages.error(request, f'Ошибка при инвалидации кеша для окружения "{obj.name}"')
            return HttpResponseRedirect(request.path)
        
        return super().response_change(request, obj)


@admin.register(UserSegment)
class UserSegmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'project', 'created_at']
    list_filter = ['project', 'created_at']
    search_fields = ['name', 'project__name']
    readonly_fields = ['created_at']


@admin.register(FeatureFlag)
class FeatureFlagAdmin(admin.ModelAdmin):
    list_display = ['name', 'project', 'variant_type', 'is_active', 'rollout_percentage', 'created_at']
    list_filter = ['is_active', 'variant_type', 'project', 'created_at']
    search_fields = ['name', 'project__name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    filter_horizontal = ['target_segments']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'project', 'description', 'variant_type', 'default_value')
        }),
        ('Таргетинг', {
            'fields': ('is_active', 'rollout_percentage', 'target_segments')
        }),
        ('Метаданные', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(FlagEvaluation)
class FlagEvaluationAdmin(admin.ModelAdmin):
    list_display = ['flag', 'environment', 'user_id', 'result_value', 'evaluated_at']
    list_filter = ['environment', 'evaluated_at', 'flag__project']
    search_fields = ['user_id', 'flag__name']
    readonly_fields = ['evaluated_at']
    
    def has_add_permission(self, request):
        return False  # Запрещаем ручное добавление логов
