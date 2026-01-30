"""
Serializers for Learning app.
"""

from rest_framework import serializers
from .models import LearnedAnswer, QuestionCluster, AnswerTemplate, ApplicationFeedback


class LearnedAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearnedAnswer
        fields = [
            'id', 'question_text', 'question_hash', 'question_context',
            'canonical_field', 'answer_value', 'confidence', 'times_used',
            'last_used', 'source', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'question_hash', 'times_used', 'last_used', 'created_at', 'updated_at']


class LearnedAnswerCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearnedAnswer
        fields = ['question_text', 'question_context', 'canonical_field', 'answer_value', 'source']


class QuestionClusterSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionCluster
        fields = [
            'id', 'name', 'canonical_field', 'question_patterns',
            'default_answer', 'match_count', 'created_at'
        ]
        read_only_fields = ['id', 'match_count', 'created_at']


class AnswerTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerTemplate
        fields = [
            'id', 'name', 'canonical_field', 'template_content',
            'placeholders', 'is_default', 'times_used', 'created_at'
        ]
        read_only_fields = ['id', 'times_used', 'created_at']


class ApplicationFeedbackSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company_name', read_only=True)
    
    class Meta:
        model = ApplicationFeedback
        fields = [
            'id', 'job', 'job_title', 'company_name', 'session',
            'outcome', 'outcome_date', 'resume_effectiveness',
            'cover_letter_effectiveness', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class FindSimilarRequestSerializer(serializers.Serializer):
    """Request to find similar questions."""
    question_text = serializers.CharField()
    threshold = serializers.FloatField(required=False, default=0.75)


class SimilarQuestionSerializer(serializers.Serializer):
    """Response with similar question."""
    question_text = serializers.CharField()
    answer_value = serializers.CharField()
    similarity_score = serializers.FloatField()
    times_used = serializers.IntegerField()
