"""
Serializers for Jobs app.
"""

from rest_framework import serializers
from .models import Company, Job, JobApplicationLog, SavedSearch


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class JobApplicationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplicationLog
        fields = ['id', 'level', 'step', 'message', 'details', 'timestamp']
        read_only_fields = ['id', 'timestamp']


class JobListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for job lists."""
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'company_name', 'location', 'remote_type',
            'status', 'relevance_score', 'source_platform',
            'salary_min', 'salary_max', 'discovered_at', 'applied_at'
        ]


class JobDetailSerializer(serializers.ModelSerializer):
    """Full serializer for job details."""
    
    logs = JobApplicationLogSerializer(many=True, read_only=True)
    company = CompanySerializer(read_only=True)
    
    class Meta:
        model = Job
        fields = '__all__'
        read_only_fields = ['id', 'user', 'discovered_at', 'updated_at']


class JobCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating jobs from extension."""
    
    class Meta:
        model = Job
        fields = [
            'title', 'company_name', 'location', 'remote_type',
            'description', 'description_html', 'source_url',
            'source_platform', 'external_id', 'salary_min', 'salary_max'
        ]
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class JobAnalysisRequestSerializer(serializers.Serializer):
    """Request to analyze a job."""
    job_id = serializers.UUIDField()
    force_reanalyze = serializers.BooleanField(default=False)


class JobAnalysisResponseSerializer(serializers.Serializer):
    """Response from job analysis."""
    job_id = serializers.UUIDField()
    relevance_score = serializers.FloatField()
    match_analysis = serializers.DictField()
    extracted_skills = serializers.ListField()
    required_skills = serializers.ListField()
    preferred_skills = serializers.ListField()
    recommendation = serializers.CharField()
    should_auto_apply = serializers.BooleanField()
    auto_apply_reason = serializers.CharField()


class SavedSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedSearch
        fields = '__all__'
        read_only_fields = ['id', 'user', 'last_run', 'created_at']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class BulkJobCreateSerializer(serializers.Serializer):
    """Serializer for bulk job creation from scraping."""
    jobs = JobCreateSerializer(many=True)
