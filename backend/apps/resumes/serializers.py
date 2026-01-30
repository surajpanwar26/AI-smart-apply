"""
Serializers for Resumes app.
"""

from rest_framework import serializers
from .models import (
    ResumeTemplate, MasterResume, GeneratedResume,
    CoverLetterTemplate, GeneratedCoverLetter
)


class ResumeTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeTemplate
        fields = ['id', 'name', 'template_type', 'description', 'is_active', 'is_default']
        read_only_fields = ['id']


class MasterResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MasterResume
        fields = '__all__'
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class GeneratedResumeSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company_name', read_only=True)
    template_name = serializers.CharField(source='template.name', read_only=True)
    
    class Meta:
        model = GeneratedResume
        fields = [
            'id', 'job', 'job_title', 'company_name', 'template', 'template_name',
            'version', 'content', 'html_content', 'pdf_file', 'docx_file',
            'tailoring_details', 'keywords_included', 'ats_score', 'ats_analysis',
            'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class GenerateResumeRequestSerializer(serializers.Serializer):
    """Request to generate a new resume."""
    job_id = serializers.UUIDField()
    template_id = serializers.UUIDField(required=False)
    format = serializers.ChoiceField(choices=['pdf', 'docx', 'both'], default='both')


class CoverLetterTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CoverLetterTemplate
        fields = ['id', 'name', 'style', 'description', 'is_active', 'is_default']
        read_only_fields = ['id']


class GeneratedCoverLetterSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company_name', read_only=True)
    
    class Meta:
        model = GeneratedCoverLetter
        fields = [
            'id', 'job', 'job_title', 'company_name', 'template', 'version',
            'content', 'generation_explanation', 'customizations',
            'pdf_file', 'docx_file', 'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class GenerateCoverLetterRequestSerializer(serializers.Serializer):
    """Request to generate a new cover letter."""
    job_id = serializers.UUIDField()
    style = serializers.ChoiceField(
        choices=['formal', 'conversational', 'short', 'story', 'referral'],
        default='formal'
    )
    referral_name = serializers.CharField(required=False, allow_blank=True)
    custom_points = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_empty=True
    )
    format = serializers.ChoiceField(choices=['pdf', 'docx', 'both'], default='both')
