"""
Job models for AI Smart Apply.
Job discovery, tracking, and intelligence.
"""

from django.db import models
from django.conf import settings
import uuid


class Company(models.Model):
    """Company information for job applications."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=200, unique=True)
    website = models.URLField(blank=True)
    careers_page = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    
    industry = models.CharField(max_length=100, blank=True)
    company_size = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    
    # For tracking application patterns
    application_portal_type = models.CharField(max_length=50, blank=True)  # e.g., "greenhouse", "lever", "workday"
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'companies'
        verbose_name_plural = 'Companies'
    
    def __str__(self):
        return self.name


class Job(models.Model):
    """Job listing with full details and analysis."""
    
    STATUS_CHOICES = [
        ('discovered', 'Discovered'),
        ('analyzing', 'Analyzing'),
        ('ready', 'Ready to Apply'),
        ('applying', 'Applying'),
        ('applied', 'Applied'),
        ('failed', 'Application Failed'),
        ('manual_review', 'Manual Review Required'),
        ('rejected', 'Rejected'),
        ('interview', 'Interview'),
        ('offer', 'Offer'),
        ('skipped', 'Skipped'),
    ]
    
    SENIORITY_CHOICES = [
        ('intern', 'Intern'),
        ('entry', 'Entry Level'),
        ('mid', 'Mid Level'),
        ('senior', 'Senior'),
        ('lead', 'Lead'),
        ('manager', 'Manager'),
        ('director', 'Director'),
        ('executive', 'Executive'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='jobs')
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='jobs', null=True, blank=True)
    
    # Basic info
    title = models.CharField(max_length=300)
    company_name = models.CharField(max_length=200)  # Denormalized for quick access
    location = models.CharField(max_length=200, blank=True)
    remote_type = models.CharField(max_length=20, blank=True)  # remote, hybrid, onsite
    
    # Job details
    description = models.TextField()
    description_html = models.TextField(blank=True)
    
    # External references
    external_id = models.CharField(max_length=100, blank=True)  # req ID from company
    source_url = models.URLField()
    source_platform = models.CharField(max_length=50, blank=True)  # linkedin, indeed, company site
    
    # Salary information
    salary_min = models.IntegerField(null=True, blank=True)
    salary_max = models.IntegerField(null=True, blank=True)
    salary_currency = models.CharField(max_length=10, default='USD')
    
    # Extracted data (from AI analysis)
    extracted_skills = models.JSONField(default=list, blank=True)
    required_skills = models.JSONField(default=list, blank=True)
    preferred_skills = models.JSONField(default=list, blank=True)
    required_experience_years = models.IntegerField(null=True, blank=True)
    seniority_level = models.CharField(max_length=20, choices=SENIORITY_CHOICES, blank=True)
    employment_type = models.CharField(max_length=20, blank=True)  # full-time, contract, etc.
    
    # AI Analysis results
    relevance_score = models.FloatField(null=True, blank=True)  # 0-1 score
    match_analysis = models.JSONField(default=dict, blank=True)  # Detailed breakdown
    keywords = models.JSONField(default=list, blank=True)
    
    # Application status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='discovered')
    status_notes = models.TextField(blank=True)
    
    # Application tracking
    applied_at = models.DateTimeField(null=True, blank=True)
    application_url = models.URLField(blank=True)
    confirmation_received = models.BooleanField(default=False)
    
    # Timestamps
    posted_date = models.DateField(null=True, blank=True)
    deadline_date = models.DateField(null=True, blank=True)
    discovered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'jobs'
        ordering = ['-discovered_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['relevance_score']),
            models.Index(fields=['company_name']),
        ]
    
    def __str__(self):
        return f"{self.title} at {self.company_name}"


class JobApplicationLog(models.Model):
    """Detailed log of application process for a job."""
    
    LOG_LEVEL_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('success', 'Success'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='logs')
    
    level = models.CharField(max_length=10, choices=LOG_LEVEL_CHOICES, default='info')
    step = models.CharField(max_length=100)  # e.g., "page_1", "resume_upload", "submit"
    message = models.TextField()
    details = models.JSONField(default=dict, blank=True)
    
    # For debugging
    screenshot_path = models.CharField(max_length=500, blank=True)
    html_snapshot_path = models.CharField(max_length=500, blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'job_application_logs'
        ordering = ['timestamp']
    
    def __str__(self):
        return f"[{self.level}] {self.job.title}: {self.step}"


class SavedSearch(models.Model):
    """Saved job search criteria for automatic discovery."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_searches')
    
    name = models.CharField(max_length=100)
    
    # Search criteria
    keywords = models.JSONField(default=list)
    job_titles = models.JSONField(default=list)
    locations = models.JSONField(default=list)
    companies = models.JSONField(default=list, blank=True)
    exclude_companies = models.JSONField(default=list, blank=True)
    
    remote_only = models.BooleanField(default=False)
    min_salary = models.IntegerField(null=True, blank=True)
    experience_level = models.JSONField(default=list, blank=True)
    
    # Search settings
    is_active = models.BooleanField(default=True)
    auto_apply = models.BooleanField(default=False)
    min_relevance_score = models.FloatField(default=0.7)
    
    # Sources to search
    platforms = models.JSONField(default=list)  # ["linkedin", "indeed", "glassdoor"]
    
    last_run = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'saved_searches'
    
    def __str__(self):
        return self.name


class RecommendationCache(models.Model):
    """Cache for job recommendations to avoid redundant API calls."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recommendation_caches')
    
    cache_key = models.CharField(max_length=255, db_index=True)  # e.g., "software_engineer_usa"
    keywords = models.JSONField(default=list)
    location = models.CharField(max_length=200, blank=True)
    
    # Cache metadata
    last_refreshed = models.DateTimeField(auto_now_add=True)
    refresh_count = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'recommendation_cache'
        unique_together = ['user', 'cache_key']
    
    def __str__(self):
        return f"Recommendations for {self.user}: {self.cache_key}"
