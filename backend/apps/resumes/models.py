"""
Resume models for AI Smart Apply.
Templates, generated resumes, and cover letters.
"""

from django.db import models
from django.conf import settings
import uuid


class ResumeTemplate(models.Model):
    """Resume template configuration."""
    
    TEMPLATE_TYPES = [
        ('modern', 'Modern'),
        ('classic', 'Classic'),
        ('minimal', 'Minimal'),
        ('technical', 'Technical'),
        ('creative', 'Creative'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=100)
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPES, default='modern')
    description = models.TextField(blank=True)
    
    # Template file paths
    html_template = models.TextField()  # Jinja2/Django template
    css_styles = models.TextField(blank=True)
    
    # Configuration
    config = models.JSONField(default=dict, blank=True)
    
    # Metadata
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'resume_templates'
    
    def __str__(self):
        return f"{self.name} ({self.template_type})"


class MasterResume(models.Model):
    """
    Master resume - the source of truth for all user experience/data.
    Generated resumes pull from this, ensuring no hallucination.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='master_resume')
    
    # Contact info overrides (can differ from user profile)
    display_name = models.CharField(max_length=100, blank=True)
    display_email = models.EmailField(blank=True)
    display_phone = models.CharField(max_length=20, blank=True)
    display_location = models.CharField(max_length=200, blank=True)
    
    # Professional branding
    headline = models.CharField(max_length=200, blank=True)
    summary = models.TextField(blank=True)
    
    # Section visibility and order
    section_order = models.JSONField(
        default=list,
        blank=True,
        help_text="Order of sections: ['summary', 'experience', 'skills', 'education', 'projects', 'certifications']"
    )
    
    # Section-specific settings
    section_settings = models.JSONField(default=dict, blank=True)
    
    # ATS optimization settings
    ats_settings = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'master_resumes'
    
    def __str__(self):
        return f"Master Resume - {self.user.email}"


class GeneratedResume(models.Model):
    """A tailored resume generated for a specific job."""
    
    STATUS_CHOICES = [
        ('generating', 'Generating'),
        ('ready', 'Ready'),
        ('used', 'Used in Application'),
        ('error', 'Error'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='generated_resumes')
    job = models.ForeignKey('jobs.Job', on_delete=models.SET_NULL, null=True, blank=True, related_name='resumes')
    template = models.ForeignKey(ResumeTemplate, on_delete=models.SET_NULL, null=True)
    
    # Versioning
    version = models.IntegerField(default=1)
    
    # Generated content
    content = models.JSONField(default=dict)  # Structured resume data
    html_content = models.TextField(blank=True)
    
    # Generated files
    pdf_file = models.FileField(upload_to='resumes/pdf/', blank=True)
    docx_file = models.FileField(upload_to='resumes/docx/', blank=True)
    
    # Tailoring details
    tailoring_details = models.JSONField(default=dict, blank=True)
    keywords_included = models.JSONField(default=list, blank=True)
    
    # ATS score (if computed)
    ats_score = models.FloatField(null=True, blank=True)
    ats_analysis = models.JSONField(default=dict, blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='generating')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'generated_resumes'
        ordering = ['-created_at']
    
    def __str__(self):
        job_title = self.job.title if self.job else "General"
        return f"Resume v{self.version} for {job_title}"


class CoverLetterTemplate(models.Model):
    """Cover letter template configuration."""
    
    STYLE_CHOICES = [
        ('formal', 'Formal'),
        ('conversational', 'Conversational'),
        ('short', 'Short & Direct'),
        ('story', 'Story-based'),
        ('referral', 'Referral-based'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=100)
    style = models.CharField(max_length=20, choices=STYLE_CHOICES, default='formal')
    description = models.TextField(blank=True)
    
    # Template structure
    template_content = models.TextField()  # Template with placeholders
    
    # Prompts for AI generation
    generation_prompt = models.TextField(blank=True)
    
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'cover_letter_templates'
    
    def __str__(self):
        return f"{self.name} ({self.style})"


class GeneratedCoverLetter(models.Model):
    """A cover letter generated for a specific job."""
    
    STATUS_CHOICES = [
        ('generating', 'Generating'),
        ('ready', 'Ready'),
        ('used', 'Used in Application'),
        ('error', 'Error'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cover_letters')
    job = models.ForeignKey('jobs.Job', on_delete=models.SET_NULL, null=True, blank=True, related_name='cover_letters')
    template = models.ForeignKey(CoverLetterTemplate, on_delete=models.SET_NULL, null=True)
    
    # Version tracking
    version = models.IntegerField(default=1)
    
    # Content
    content = models.TextField()
    
    # Explanation of what was generated
    generation_explanation = models.TextField(blank=True)
    
    # Customization applied
    customizations = models.JSONField(default=dict, blank=True)
    
    # Files
    pdf_file = models.FileField(upload_to='cover_letters/pdf/', blank=True)
    docx_file = models.FileField(upload_to='cover_letters/docx/', blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='generating')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'generated_cover_letters'
        ordering = ['-created_at']
    
    def __str__(self):
        job_title = self.job.title if self.job else "General"
        return f"Cover Letter for {job_title}"
