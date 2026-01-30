"""
API Views for Email Automation operations including Gmail integration and referral emails
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.conf import settings
import os

from .gmail_integration import GmailIntegration, ReferralRequestGenerator, EmailTemplateManager


class GmailViewSet(viewsets.ViewSet):
    """ViewSet for Gmail operations"""
    
    def _get_gmail_client(self, request):
        """Get Gmail client for current user"""
        # In production, you would retrieve stored credentials from database
        credentials_path = getattr(settings, 'GMAIL_CREDENTIALS_PATH', None)
        token_path = f'/tmp/gmail_token_{request.user.id}.json'
        
        return GmailIntegration(
            credentials_path=credentials_path,
            token_path=token_path
        )
    
    @action(detail=False, methods=['get'], url_path='auth-url')
    def auth_url(self, request):
        """Get Gmail OAuth URL"""
        # This would return the OAuth URL for Gmail authorization
        # In production, implement proper OAuth flow
        return Response({
            'auth_url': f'https://accounts.google.com/oauth/authorize?...',
            'message': 'Redirect user to this URL to authorize Gmail access'
        })
    
    @action(detail=False, methods=['post'], url_path='callback')
    def oauth_callback(self, request):
        """Handle OAuth callback"""
        code = request.data.get('code')
        if not code:
            return Response({'error': 'Authorization code required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Exchange code for tokens and store them
        # Implementation depends on your OAuth setup
        return Response({'success': True, 'message': 'Gmail connected successfully'})
    
    @action(detail=False, methods=['post'], url_path='create-draft')
    def create_draft(self, request):
        """Create email draft in Gmail"""
        to = request.data.get('to')
        subject = request.data.get('subject')
        body_html = request.data.get('body_html')
        body_text = request.data.get('body_text')
        
        if not all([to, subject]):
            return Response(
                {'error': 'to and subject are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            gmail = self._get_gmail_client(request)
            if not gmail.authenticate():
                return Response(
                    {'error': 'Gmail not connected. Please authorize first.'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            draft_id = gmail.create_draft(
                to=to,
                subject=subject,
                body_html=body_html or body_text or ''
            )
            
            return Response({
                'success': True,
                'draft_id': draft_id,
                'draft_url': f'https://mail.google.com/mail/u/0/#drafts/{draft_id}'
            })
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'], url_path='send')
    def send_email(self, request):
        """Send email via Gmail"""
        to = request.data.get('to')
        subject = request.data.get('subject')
        body_html = request.data.get('body_html')
        body_text = request.data.get('body_text')
        
        if not all([to, subject]):
            return Response(
                {'error': 'to and subject are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            gmail = self._get_gmail_client(request)
            if not gmail.authenticate():
                return Response(
                    {'error': 'Gmail not connected. Please authorize first.'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            success = gmail.send_email(
                to=to,
                subject=subject,
                body_html=body_html or body_text or ''
            )
            
            if success:
                return Response({'success': True, 'message': 'Email sent successfully'})
            else:
                return Response({'error': 'Failed to send email'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ReferralEmailViewSet(viewsets.ViewSet):
    """ViewSet for Referral Email operations"""
    
    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        """Generate referral request email"""
        referrer_name = request.data.get('referrer_name')
        company_name = request.data.get('company_name')
        job_title = request.data.get('job_title')
        job_url = request.data.get('job_url', '')
        template = request.data.get('template', 'professional')
        custom_message = request.data.get('custom_message', '')
        
        if not all([referrer_name, company_name, job_title]):
            return Response(
                {'error': 'referrer_name, company_name, and job_title are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get requester name from user profile
        requester_name = request.user.get_full_name() or request.user.email
        
        generator = ReferralRequestGenerator()
        email = generator.generate_request(
            referrer_name=referrer_name,
            requester_name=requester_name,
            company_name=company_name,
            job_title=job_title,
            job_url=job_url,
            template_type=template
        )
        
        # Add custom message if provided
        if custom_message:
            email['body_text'] = email['body_text'].replace(
                'Would you be willing',
                f'{custom_message}\n\nWould you be willing'
            )
            email['body_html'] = email['body_html'].replace(
                'Would you be willing',
                f'{custom_message}<br><br>Would you be willing'
            )
        
        return Response({
            'email': {
                'to': request.data.get('referrer_email', ''),
                **email
            }
        })


class FollowUpEmailViewSet(viewsets.ViewSet):
    """ViewSet for Follow-up Email operations"""
    
    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        """Generate follow-up email"""
        company_name = request.data.get('company_name')
        job_title = request.data.get('job_title')
        application_date = request.data.get('application_date')
        
        if not all([company_name, job_title]):
            return Response(
                {'error': 'company_name and job_title are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        applicant_name = request.user.get_full_name() or request.user.email
        
        manager = EmailTemplateManager()
        email = manager.generate_follow_up(
            company_name=company_name,
            job_title=job_title,
            applicant_name=applicant_name,
            application_date=application_date
        )
        
        return Response({
            'email': {
                'to': request.data.get('recipient_email', ''),
                **email
            }
        })


class ThankYouEmailViewSet(viewsets.ViewSet):
    """ViewSet for Thank You Email operations"""
    
    @action(detail=False, methods=['post'], url_path='generate')
    def generate(self, request):
        """Generate thank you email"""
        interviewer_name = request.data.get('interviewer_name')
        company_name = request.data.get('company_name')
        job_title = request.data.get('job_title')
        key_points = request.data.get('key_points', [])
        
        if not all([interviewer_name, company_name, job_title]):
            return Response(
                {'error': 'interviewer_name, company_name, and job_title are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        applicant_name = request.user.get_full_name() or request.user.email
        
        manager = EmailTemplateManager()
        email = manager.generate_thank_you(
            interviewer_name=interviewer_name,
            company_name=company_name,
            job_title=job_title,
            applicant_name=applicant_name,
            key_points=key_points
        )
        
        return Response({
            'email': {
                'to': request.data.get('recipient_email', ''),
                **email
            }
        })
