"""
Learning models for AI Smart Apply.
Store and retrieve learned answers for intelligent form filling.
"""

from django.db import models
from django.conf import settings
import uuid
import hashlib


class LearnedAnswer(models.Model):
    """
    Stores answers learned from human input for reuse in future applications.
    """
    
    SOURCE_CHOICES = [
        ('human_input', 'Human Input'),
        ('profile', 'User Profile'),
        ('manual', 'Manual Entry'),
        ('imported', 'Imported'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='learned_answers')
    
    # Question identification
    question_text = models.TextField()
    question_hash = models.CharField(max_length=64)  # For quick lookup
    question_context = models.JSONField(default=dict, blank=True)
    
    # Canonical field if applicable
    canonical_field = models.CharField(max_length=50, blank=True)
    
    # The answer
    answer_value = models.TextField()
    
    # Confidence and usage
    confidence = models.FloatField(default=0.8)
    times_used = models.IntegerField(default=0)
    last_used = models.DateTimeField(null=True, blank=True)
    
    # Source tracking
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='human_input')
    source_session = models.ForeignKey(
        'automation.AutomationSession',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Active/archived
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'learned_answers'
        unique_together = ['user', 'question_hash']
        indexes = [
            models.Index(fields=['question_hash']),
            models.Index(fields=['canonical_field']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.question_hash:
            self.question_hash = hashlib.sha256(
                self.question_text.lower().encode()
            ).hexdigest()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Answer for: {self.question_text[:50]}..."


class QuestionCluster(models.Model):
    """
    Groups similar questions together for better answer matching.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='question_clusters')
    
    # Cluster identification
    name = models.CharField(max_length=200)
    canonical_field = models.CharField(max_length=50, blank=True)
    
    # Cluster centroid (embedding)
    centroid_embedding = models.JSONField(default=list)
    
    # Member questions
    question_patterns = models.JSONField(default=list)  # Regex patterns
    
    # Default answer for this cluster
    default_answer = models.TextField(blank=True)
    
    # Usage tracking
    match_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'question_clusters'
    
    def __str__(self):
        return self.name


class AnswerTemplate(models.Model):
    """
    Reusable answer templates for common question types.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='answer_templates')
    
    name = models.CharField(max_length=100)
    canonical_field = models.CharField(max_length=50, blank=True)
    
    # Template content (can include placeholders like {company_name})
    template_content = models.TextField()
    
    # Placeholders used
    placeholders = models.JSONField(default=list)
    
    # Usage
    is_default = models.BooleanField(default=False)
    times_used = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'answer_templates'
    
    def __str__(self):
        return self.name


class ApplicationFeedback(models.Model):
    """
    Feedback on applications to improve learning.
    """
    
    OUTCOME_CHOICES = [
        ('no_response', 'No Response'),
        ('rejected', 'Rejected'),
        ('interview', 'Got Interview'),
        ('offer', 'Got Offer'),
        ('accepted', 'Accepted Offer'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='application_feedback')
    job = models.ForeignKey('jobs.Job', on_delete=models.CASCADE, related_name='feedback')
    session = models.ForeignKey(
        'automation.AutomationSession',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Outcome
    outcome = models.CharField(max_length=20, choices=OUTCOME_CHOICES)
    outcome_date = models.DateField(null=True, blank=True)
    
    # What worked/didn't work
    resume_effectiveness = models.IntegerField(null=True, blank=True)  # 1-5
    cover_letter_effectiveness = models.IntegerField(null=True, blank=True)  # 1-5
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'application_feedback'
    
    def __str__(self):
        return f"Feedback for {self.job.title}: {self.outcome}"
