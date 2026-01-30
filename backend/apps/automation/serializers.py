"""
Serializers for Automation app.
"""

from rest_framework import serializers
from .models import (
    FormField, ApplicationPortal, AutomationSession,
    AutomationStep, HumanInterventionRequest
)


class FormFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = FormField
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class ApplicationPortalSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationPortal
        fields = [
            'id', 'name', 'slug', 'is_supported',
            'success_rate', 'total_attempts', 'successful_attempts'
        ]
        read_only_fields = ['id']


class AutomationStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = AutomationStep
        fields = [
            'id', 'step_number', 'step_type', 'field_canonical',
            'field_label', 'value_used', 'confidence', 'result',
            'error_message', 'started_at', 'completed_at', 'duration_ms'
        ]
        read_only_fields = ['id']


class HumanInterventionRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = HumanInterventionRequest
        fields = [
            'id', 'question_text', 'question_context', 'field_type',
            'options', 'reason', 'confidence', 'status',
            'human_response', 'screenshot_path', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class AutomationSessionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for session lists."""
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company_name', read_only=True)
    
    class Meta:
        model = AutomationSession
        fields = [
            'id', 'job', 'job_title', 'company_name', 'status',
            'current_step', 'total_steps', 'overall_confidence',
            'started_at', 'completed_at', 'created_at'
        ]


class AutomationSessionDetailSerializer(serializers.ModelSerializer):
    """Full serializer for session details."""
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company_name', read_only=True)
    steps = AutomationStepSerializer(many=True, read_only=True)
    intervention_requests = HumanInterventionRequestSerializer(many=True, read_only=True)
    portal = ApplicationPortalSerializer(read_only=True)
    
    class Meta:
        model = AutomationSession
        fields = '__all__'
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class StartAutomationRequestSerializer(serializers.Serializer):
    """Request to start an automation session."""
    job_id = serializers.UUIDField()
    resume_id = serializers.UUIDField(required=False)
    cover_letter_id = serializers.UUIDField(required=False)
    headless = serializers.BooleanField(default=False)
    auto_submit = serializers.BooleanField(default=False)


class ProvideInterventionResponseSerializer(serializers.Serializer):
    """Response to a human intervention request."""
    intervention_id = serializers.UUIDField()
    response = serializers.CharField()
    save_for_future = serializers.BooleanField(default=True)


class ResumeAutomationRequestSerializer(serializers.Serializer):
    """Request to resume a paused automation session."""
    session_id = serializers.UUIDField()
    intervention_responses = ProvideInterventionResponseSerializer(many=True, required=False)


class SubmitApplicationRequestSerializer(serializers.Serializer):
    """Request to submit the application."""
    session_id = serializers.UUIDField()
    confirm = serializers.BooleanField()
