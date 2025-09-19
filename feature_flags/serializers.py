from rest_framework import serializers
from .models import Project, FeatureFlag, UserSegment


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ['id', 'name', 'description', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class UserSegmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSegment
        fields = ['id', 'name', 'conditions']


class FeatureFlagSerializer(serializers.ModelSerializer):
    target_segments = UserSegmentSerializer(many=True, read_only=True)
    
    class Meta:
        model = FeatureFlag
        fields = [
            'id', 'name', 'description', 'variant_type', 'default_value',
            'is_active', 'rollout_percentage', 'target_segments',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
