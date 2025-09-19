from django.contrib import admin
from .models import Project, Environment, UserSegment, FeatureFlag, FlagEvaluation


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'created_at']
    list_filter = ['created_at', 'owner']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']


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
