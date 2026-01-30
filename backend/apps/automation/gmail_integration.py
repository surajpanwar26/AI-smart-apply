"""
Gmail Integration Module
Handles email drafting, sending, and referral request automation.
"""

import os
import base64
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

from django.conf import settings

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    HAS_GOOGLE = True
except ImportError:
    HAS_GOOGLE = False


@dataclass
class EmailDraft:
    """Email draft data structure."""
    to: str
    subject: str
    body_html: str
    body_text: str
    cc: List[str] = field(default_factory=list)
    bcc: List[str] = field(default_factory=list)
    attachments: List[Dict] = field(default_factory=list)
    reply_to: str = ''
    draft_id: str = ''
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ReferralRequest:
    """Referral request template data."""
    company_name: str
    job_title: str
    job_url: str
    referrer_name: str
    referrer_email: str
    requester_name: str
    custom_message: str = ''
    resume_attached: bool = True


class GmailIntegration:
    """
    Gmail integration for email automation.
    Supports draft creation, sending, and referral requests.
    """
    
    SCOPES = [
        'https://www.googleapis.com/auth/gmail.compose',
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/gmail.readonly'
    ]
    
    def __init__(self, user=None):
        self.user = user
        self.service = None
        self.credentials = None
        
        if HAS_GOOGLE:
            self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Gmail API service."""
        creds = None
        token_path = self._get_token_path()
        
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, self.SCOPES)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                # User needs to authenticate
                self.credentials = None
                return
        
        self.credentials = creds
        self.service = build('gmail', 'v1', credentials=creds)
    
    def _get_token_path(self) -> str:
        """Get the token file path for the user."""
        if self.user:
            return os.path.join(
                settings.BASE_DIR, 
                'data', 
                'tokens', 
                f'gmail_token_{self.user.id}.json'
            )
        return os.path.join(settings.BASE_DIR, 'data', 'tokens', 'gmail_token.json')
    
    def get_auth_url(self) -> str:
        """Get the OAuth2 authorization URL."""
        if not HAS_GOOGLE:
            return ''
        
        credentials_path = os.path.join(
            settings.BASE_DIR, 'credentials', 'gmail_credentials.json'
        )
        
        if not os.path.exists(credentials_path):
            return ''
        
        flow = InstalledAppFlow.from_client_secrets_file(
            credentials_path, self.SCOPES
        )
        flow.redirect_uri = settings.GMAIL_REDIRECT_URI
        
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'
        )
        
        return auth_url
    
    def complete_auth(self, auth_code: str) -> bool:
        """Complete OAuth2 authentication with the auth code."""
        if not HAS_GOOGLE:
            return False
        
        credentials_path = os.path.join(
            settings.BASE_DIR, 'credentials', 'gmail_credentials.json'
        )
        
        flow = InstalledAppFlow.from_client_secrets_file(
            credentials_path, self.SCOPES
        )
        flow.redirect_uri = settings.GMAIL_REDIRECT_URI
        flow.fetch_token(code=auth_code)
        
        creds = flow.credentials
        token_path = self._get_token_path()
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(token_path), exist_ok=True)
        
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
        
        self.credentials = creds
        self.service = build('gmail', 'v1', credentials=creds)
        
        return True
    
    def is_authenticated(self) -> bool:
        """Check if Gmail is authenticated."""
        return self.service is not None
    
    def create_draft(self, draft: EmailDraft) -> Optional[str]:
        """
        Create a draft email in Gmail.
        
        Args:
            draft: EmailDraft object with email data
            
        Returns:
            Draft ID if successful, None otherwise
        """
        if not self.service:
            return None
        
        message = MIMEMultipart('alternative')
        message['to'] = draft.to
        message['subject'] = draft.subject
        
        if draft.cc:
            message['cc'] = ', '.join(draft.cc)
        if draft.bcc:
            message['bcc'] = ', '.join(draft.bcc)
        if draft.reply_to:
            message['reply-to'] = draft.reply_to
        
        # Add text and HTML parts
        part1 = MIMEText(draft.body_text, 'plain')
        part2 = MIMEText(draft.body_html, 'html')
        message.attach(part1)
        message.attach(part2)
        
        # Add attachments
        for attachment in draft.attachments:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment['content'])
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f"attachment; filename={attachment['filename']}"
            )
            message.attach(part)
        
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        try:
            draft_response = self.service.users().drafts().create(
                userId='me',
                body={'message': {'raw': raw}}
            ).execute()
            
            return draft_response['id']
        except Exception as e:
            print(f"Error creating draft: {e}")
            return None
    
    def send_email(self, draft: EmailDraft) -> bool:
        """
        Send an email directly.
        
        Args:
            draft: EmailDraft object with email data
            
        Returns:
            True if sent successfully
        """
        if not self.service:
            return False
        
        message = MIMEMultipart('alternative')
        message['to'] = draft.to
        message['subject'] = draft.subject
        
        if draft.cc:
            message['cc'] = ', '.join(draft.cc)
        
        part1 = MIMEText(draft.body_text, 'plain')
        part2 = MIMEText(draft.body_html, 'html')
        message.attach(part1)
        message.attach(part2)
        
        # Add attachments
        for attachment in draft.attachments:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment['content'])
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f"attachment; filename={attachment['filename']}"
            )
            message.attach(part)
        
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        try:
            self.service.users().messages().send(
                userId='me',
                body={'raw': raw}
            ).execute()
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False
    
    def get_drafts(self) -> List[Dict]:
        """Get list of draft emails."""
        if not self.service:
            return []
        
        try:
            results = self.service.users().drafts().list(userId='me').execute()
            return results.get('drafts', [])
        except Exception:
            return []


class ReferralRequestGenerator:
    """
    Generate professional referral request emails.
    """
    
    TEMPLATES = {
        'professional': {
            'subject': "Referral Request - {job_title} at {company_name}",
            'greeting': "Hi {referrer_first_name},",
            'tone': 'professional and respectful'
        },
        'casual': {
            'subject': "Quick favor - {company_name} opportunity",
            'greeting': "Hey {referrer_first_name},",
            'tone': 'friendly and casual'
        },
        'formal': {
            'subject': "Request for Professional Referral - {job_title} Position",
            'greeting': "Dear {referrer_name},",
            'tone': 'formal and business-like'
        }
    }
    
    def __init__(self):
        self.gmail = None
    
    def set_gmail_integration(self, gmail: GmailIntegration):
        """Set the Gmail integration for sending."""
        self.gmail = gmail
    
    def generate_referral_email(
        self,
        request: ReferralRequest,
        template: str = 'professional',
        user_data: Dict = None
    ) -> EmailDraft:
        """
        Generate a referral request email.
        
        Args:
            request: ReferralRequest data
            template: Template style to use
            user_data: Additional user data
            
        Returns:
            EmailDraft ready to send or save
        """
        template_config = self.TEMPLATES.get(template, self.TEMPLATES['professional'])
        
        # Parse referrer name
        referrer_parts = request.referrer_name.split()
        referrer_first = referrer_parts[0] if referrer_parts else 'there'
        
        # Generate subject
        subject = template_config['subject'].format(
            job_title=request.job_title,
            company_name=request.company_name
        )
        
        # Generate greeting
        greeting = template_config['greeting'].format(
            referrer_first_name=referrer_first,
            referrer_name=request.referrer_name
        )
        
        # Generate body based on template
        if template == 'casual':
            body_text = self._generate_casual_body(request, referrer_first)
        elif template == 'formal':
            body_text = self._generate_formal_body(request)
        else:
            body_text = self._generate_professional_body(request, referrer_first)
        
        # Full text body
        full_text = f"""{greeting}

{body_text}

{request.custom_message if request.custom_message else ''}

Best regards,
{request.requester_name}"""
        
        # HTML version
        body_html = self._text_to_html(full_text)
        
        return EmailDraft(
            to=request.referrer_email,
            subject=subject,
            body_html=body_html,
            body_text=full_text
        )
    
    def _generate_professional_body(
        self,
        request: ReferralRequest,
        referrer_first: str
    ) -> str:
        """Generate professional tone body."""
        return f"""I hope this message finds you well. I noticed that you work at {request.company_name}, and I wanted to reach out regarding a {request.job_title} position that I recently came across.

I am very interested in this opportunity and believe my skills and experience align well with the role. I was wondering if you might be willing to refer me for this position or share any insights about the company culture and the team.

Here is the job listing for your reference:
{request.job_url}

I have attached my resume for your review. I would greatly appreciate any guidance or support you could offer.

Thank you so much for considering my request, {referrer_first}. I understand you may be busy, and I truly appreciate your time."""
    
    def _generate_casual_body(
        self,
        request: ReferralRequest,
        referrer_first: str
    ) -> str:
        """Generate casual tone body."""
        return f"""I hope you're doing well! I saw an interesting {request.job_title} role at {request.company_name} and immediately thought of reaching out to you.

I'm really excited about this opportunity and think I'd be a great fit. Would you be open to putting in a referral for me? No pressure at all if you're not comfortable with it!

Here's the job link:
{request.job_url}

I've attached my resume in case you'd like to take a look. Let me know if you need any other info from my end.

Thanks so much, {referrer_first}! I really appreciate it either way."""
    
    def _generate_formal_body(self, request: ReferralRequest) -> str:
        """Generate formal tone body."""
        return f"""I am writing to respectfully request your consideration for a professional referral for the {request.job_title} position currently available at {request.company_name}.

Having researched the role extensively, I am confident that my qualifications and professional experience align closely with the requirements of this position. I believe I could make a meaningful contribution to the team.

The position details can be found at the following link:
{request.job_url}

I have enclosed my resume for your review and would be most grateful for any assistance you might be able to provide in this matter.

Thank you for your time and consideration. I look forward to your response at your earliest convenience."""
    
    def _text_to_html(self, text: str) -> str:
        """Convert plain text to HTML."""
        # Escape HTML entities
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        
        # Convert line breaks
        paragraphs = text.split('\n\n')
        html_paragraphs = [f'<p>{p.replace(chr(10), "<br>")}</p>' for p in paragraphs]
        
        # Convert URLs to links
        import re
        url_pattern = r'(https?://[^\s<]+)'
        for i, p in enumerate(html_paragraphs):
            html_paragraphs[i] = re.sub(
                url_pattern,
                r'<a href="\1">\1</a>',
                p
            )
        
        return f"""<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6; }}
        p {{ margin-bottom: 15px; }}
        a {{ color: #0066cc; }}
    </style>
</head>
<body>
{''.join(html_paragraphs)}
</body>
</html>"""
    
    def create_draft_and_get_link(
        self,
        request: ReferralRequest,
        template: str = 'professional',
        user_data: Dict = None
    ) -> Optional[str]:
        """
        Create a draft and return a link to open it in Gmail.
        
        Returns:
            Gmail compose URL or None
        """
        draft = self.generate_referral_email(request, template, user_data)
        
        if self.gmail and self.gmail.is_authenticated():
            draft_id = self.gmail.create_draft(draft)
            if draft_id:
                return f"https://mail.google.com/mail/u/0/#drafts/{draft_id}"
        
        # Fallback: return mailto link
        import urllib.parse
        params = {
            'to': draft.to,
            'subject': draft.subject,
            'body': draft.body_text
        }
        return f"mailto:{draft.to}?{urllib.parse.urlencode(params)}"


class EmailTemplateManager:
    """
    Manage email templates for various purposes.
    """
    
    TEMPLATES = {
        'referral_request': {
            'name': 'Referral Request',
            'description': 'Request a referral from a connection',
            'variables': ['company_name', 'job_title', 'job_url', 'referrer_name']
        },
        'follow_up': {
            'name': 'Application Follow-up',
            'description': 'Follow up on a submitted application',
            'variables': ['company_name', 'job_title', 'application_date']
        },
        'thank_you': {
            'name': 'Thank You Note',
            'description': 'Send a thank you note after an interview',
            'variables': ['interviewer_name', 'company_name', 'job_title', 'interview_date']
        },
        'networking': {
            'name': 'Networking Request',
            'description': 'Request an informational interview',
            'variables': ['recipient_name', 'company_name', 'your_background']
        }
    }
    
    def get_template(self, template_name: str) -> Optional[Dict]:
        """Get a template by name."""
        return self.TEMPLATES.get(template_name)
    
    def list_templates(self) -> List[Dict]:
        """List all available templates."""
        return [
            {'id': k, **v}
            for k, v in self.TEMPLATES.items()
        ]
    
    def generate_follow_up_email(
        self,
        company_name: str,
        job_title: str,
        application_date: str,
        recipient_email: str,
        sender_name: str
    ) -> EmailDraft:
        """Generate a follow-up email."""
        subject = f"Following Up - {job_title} Application"
        
        body_text = f"""Dear Hiring Team,

I hope this email finds you well. I recently submitted my application for the {job_title} position at {company_name} on {application_date}, and I wanted to follow up to express my continued interest in the role.

I am very excited about the opportunity to contribute to {company_name} and believe my skills and experience would be a great fit for the team.

If there are any additional materials or information I can provide to support my application, please don't hesitate to let me know.

Thank you for your time and consideration. I look forward to hearing from you.

Best regards,
{sender_name}"""

        return EmailDraft(
            to=recipient_email,
            subject=subject,
            body_html=self._text_to_html(body_text),
            body_text=body_text
        )
    
    def generate_thank_you_email(
        self,
        interviewer_name: str,
        company_name: str,
        job_title: str,
        sender_name: str,
        recipient_email: str,
        key_points: List[str] = None
    ) -> EmailDraft:
        """Generate a thank you email after an interview."""
        subject = f"Thank You - {job_title} Interview"
        
        points_text = ""
        if key_points:
            points_text = "\n\nI particularly enjoyed discussing " + ", ".join(key_points[:-1])
            if len(key_points) > 1:
                points_text += f", and {key_points[-1]}"
            else:
                points_text += key_points[0]
            points_text += "."
        
        body_text = f"""Dear {interviewer_name},

Thank you so much for taking the time to speak with me today about the {job_title} position at {company_name}. I truly enjoyed our conversation and learning more about the team and the exciting work you're doing.{points_text}

Our discussion reinforced my enthusiasm for this opportunity, and I am confident that my skills and experience align well with what you're looking for.

Please don't hesitate to reach out if you need any additional information from me. I look forward to hearing from you regarding the next steps.

Thank you again for the opportunity.

Best regards,
{sender_name}"""

        return EmailDraft(
            to=recipient_email,
            subject=subject,
            body_html=self._text_to_html(body_text),
            body_text=body_text
        )
    
    def _text_to_html(self, text: str) -> str:
        """Convert plain text to HTML."""
        paragraphs = text.split('\n\n')
        html_paragraphs = [f'<p>{p.replace(chr(10), "<br>")}</p>' for p in paragraphs]
        
        return f"""<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6;">
{''.join(html_paragraphs)}
</body>
</html>"""
