"""
Automation models for AI Smart Apply.
Form automation, field mapping, and execution tracking.
"""

from django.db import models
from django.conf import settings
import uuid


class FormField(models.Model):
    """
    Canonical form field definition.
    Maps detected form fields to standardized schema.
    """
    
    FIELD_TYPES = [
        ('text', 'Text Input'),
        ('textarea', 'Text Area'),
        ('email', 'Email'),
        ('phone', 'Phone'),
        ('url', 'URL'),
        ('number', 'Number'),
        ('date', 'Date'),
        ('select', 'Dropdown Select'),
        ('radio', 'Radio Buttons'),
        ('checkbox', 'Checkbox'),
        ('file', 'File Upload'),
        ('hidden', 'Hidden'),
    ]
    
    CANONICAL_FIELDS = [
        ('name', 'Full Name'),
        ('first_name', 'First Name'),
        ('last_name', 'Last Name'),
        ('email', 'Email'),
        ('phone', 'Phone Number'),
        ('location', 'Location/Address'),
        ('city', 'City'),
        ('state', 'State'),
        ('country', 'Country'),
        ('zip_code', 'ZIP Code'),
        ('linkedin', 'LinkedIn URL'),
        ('github', 'GitHub URL'),
        ('portfolio', 'Portfolio URL'),
        ('website', 'Website'),
        ('resume_upload', 'Resume Upload'),
        ('cover_letter_upload', 'Cover Letter Upload'),
        ('cover_letter_text', 'Cover Letter Text'),
        ('work_authorization', 'Work Authorization'),
        ('visa_sponsorship', 'Visa Sponsorship'),
        ('salary_expectation', 'Salary Expectation'),
        ('start_date', 'Start Date'),
        ('years_experience', 'Years of Experience'),
        ('education_level', 'Education Level'),
        ('current_company', 'Current Company'),
        ('current_title', 'Current Title'),
        ('referral', 'Referral Source'),
        ('how_heard', 'How Did You Hear'),
        ('veteran_status', 'Veteran Status'),
        ('disability_status', 'Disability Status'),
        ('gender', 'Gender'),
        ('ethnicity', 'Ethnicity'),
        ('custom', 'Custom Question'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    canonical_name = models.CharField(max_length=50, choices=CANONICAL_FIELDS)
    field_type = models.CharField(max_length=20, choices=FIELD_TYPES)
    
    # Detection patterns (for matching)
    label_patterns = models.JSONField(default=list)  # Regex patterns for labels
    name_patterns = models.JSONField(default=list)   # Regex patterns for name/id attributes
    placeholder_patterns = models.JSONField(default=list)  # Regex patterns for placeholders
    
    # Response configuration
    is_required = models.BooleanField(default=False)
    is_sensitive = models.BooleanField(default=False)  # Requires explicit approval
    default_value = models.TextField(blank=True)
    options = models.JSONField(default=list, blank=True)  # For select/radio/checkbox
    
    # Metadata
    description = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'form_fields'
    
    def __str__(self):
        return f"{self.canonical_name} ({self.field_type})"


class ApplicationPortal(models.Model):
    """
    Configuration for specific application portals/ATS systems.
    e.g., Greenhouse, Lever, Workday, etc.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    
    # Detection
    url_patterns = models.JSONField(default=list)  # Regex patterns for URL matching
    dom_signatures = models.JSONField(default=list)  # DOM elements that identify this portal
    
    # Automation configuration
    automation_config = models.JSONField(default=dict)
    
    # Known quirks and workarounds
    known_issues = models.JSONField(default=list)
    workarounds = models.JSONField(default=dict)
    
    # Success rate tracking
    success_rate = models.FloatField(default=0.0)
    total_attempts = models.IntegerField(default=0)
    successful_attempts = models.IntegerField(default=0)
    
    is_supported = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'application_portals'
    
    def __str__(self):
        return self.name


class AutomationSession(models.Model):
    """
    A single automation session for applying to a job.
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('paused', 'Paused (Human Input Needed)'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='automation_sessions')
    job = models.ForeignKey('jobs.Job', on_delete=models.CASCADE, related_name='automation_sessions')
    
    # Portal detection
    portal = models.ForeignKey(ApplicationPortal, on_delete=models.SET_NULL, null=True, blank=True)
    detected_portal_name = models.CharField(max_length=100, blank=True)
    
    # Documents used
    resume = models.ForeignKey('resumes.GeneratedResume', on_delete=models.SET_NULL, null=True, blank=True)
    cover_letter = models.ForeignKey('resumes.GeneratedCoverLetter', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Session state
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    current_step = models.IntegerField(default=0)
    total_steps = models.IntegerField(null=True, blank=True)
    current_page_url = models.URLField(blank=True)
    
    # Confidence tracking
    overall_confidence = models.FloatField(default=1.0)
    low_confidence_fields = models.JSONField(default=list)
    
    # Execution data
    form_data = models.JSONField(default=dict)  # Field values used
    field_confidences = models.JSONField(default=dict)  # Confidence per field
    
    # Timing
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Error tracking
    error_message = models.TextField(blank=True)
    error_details = models.JSONField(default=dict, blank=True)
    
    # Screenshots/snapshots
    screenshots = models.JSONField(default=list)  # Paths to screenshots
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'automation_sessions'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Session for {self.job.title} - {self.status}"


class AutomationStep(models.Model):
    """
    Individual step within an automation session.
    """
    
    STEP_TYPES = [
        ('page_load', 'Page Load'),
        ('field_fill', 'Field Fill'),
        ('file_upload', 'File Upload'),
        ('button_click', 'Button Click'),
        ('select_option', 'Select Option'),
        ('checkbox_toggle', 'Checkbox Toggle'),
        ('validation', 'Validation Check'),
        ('navigation', 'Navigation'),
        ('captcha_detected', 'CAPTCHA Detected'),
        ('human_input', 'Human Input Required'),
        ('error', 'Error'),
    ]
    
    RESULT_CHOICES = [
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('skipped', 'Skipped'),
        ('pending_human', 'Pending Human Input'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(AutomationSession, on_delete=models.CASCADE, related_name='steps')
    
    step_number = models.IntegerField()
    step_type = models.CharField(max_length=20, choices=STEP_TYPES)
    
    # Field information (for field_fill steps)
    field_canonical = models.CharField(max_length=50, blank=True)
    field_selector = models.TextField(blank=True)
    field_label = models.TextField(blank=True)
    
    # Value and confidence
    value_used = models.TextField(blank=True)
    confidence = models.FloatField(default=1.0)
    
    # Result
    result = models.CharField(max_length=20, choices=RESULT_CHOICES, default='success')
    error_message = models.TextField(blank=True)
    
    # Timing
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.IntegerField(null=True, blank=True)
    
    # Debug info
    screenshot_path = models.CharField(max_length=500, blank=True)
    html_snapshot = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'automation_steps'
        ordering = ['step_number']
    
    def __str__(self):
        return f"Step {self.step_number}: {self.step_type}"


class HumanInterventionRequest(models.Model):
    """
    Request for human input during automation.
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('answered', 'Answered'),
        ('skipped', 'Skipped'),
        ('timeout', 'Timeout'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(AutomationSession, on_delete=models.CASCADE, related_name='intervention_requests')
    step = models.ForeignKey(AutomationStep, on_delete=models.CASCADE, related_name='intervention_requests')
    
    # Question context
    question_text = models.TextField()
    question_context = models.JSONField(default=dict)  # Surrounding DOM, labels, etc.
    field_type = models.CharField(max_length=20)
    options = models.JSONField(default=list, blank=True)  # For select/radio
    
    # Why human input is needed
    reason = models.TextField()
    confidence = models.FloatField()
    
    # Response
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    human_response = models.TextField(blank=True)
    response_timestamp = models.DateTimeField(null=True, blank=True)
    
    # Screenshot of the field
    screenshot_path = models.CharField(max_length=500, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'human_intervention_requests'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Intervention: {self.question_text[:50]}..."
