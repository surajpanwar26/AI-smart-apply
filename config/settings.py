"""
Application Settings Configuration
"""

# Resume Settings
master_resume_folder = "resumes/master/"
tailored_resume_folder = "resumes/tailored/"
auto_tailor_resume = True
resume_format = "pdf"  # "pdf", "docx", or "both"

# Cover Letter Settings
generate_cover_letter = True
cover_letter_style = "professional"  # "professional", "casual", "creative"
include_salary_expectations = False

# Application Settings
max_daily_applications = 50
delay_between_applications = 30  # seconds
auto_apply_threshold = 85  # ATS score threshold for auto-apply
require_review_threshold = 70  # Applications below this need manual review

# Job Search Settings
search_keywords = []  # e.g., ["software engineer", "python developer"]
search_locations = []  # e.g., ["Remote", "New York, NY"]
excluded_companies = []  # Companies to skip
preferred_companies = []  # Priority companies

# Notification Settings
enable_desktop_notifications = True
enable_email_notifications = True
enable_sms_notifications = False
notification_email = ""
notification_phone = ""

# Schedule Settings
job_search_time = "09:00"  # When to run daily job search
daily_report_time = "18:00"  # When to send daily report
weekly_report_day = "friday"  # Day for weekly report

# Data Settings
auto_backup = True
backup_frequency = "daily"
keep_backups = 30  # Number of backups to keep

# Privacy Settings
anonymize_data = False
delete_after_days = 365  # Delete old application data after X days
