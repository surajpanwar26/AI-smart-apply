"""
Views for Automation app.
"""

import asyncio
from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone

from .models import (
    FormField, ApplicationPortal, AutomationSession,
    AutomationStep, HumanInterventionRequest
)
from .serializers import (
    FormFieldSerializer, ApplicationPortalSerializer,
    AutomationSessionListSerializer, AutomationSessionDetailSerializer,
    AutomationStepSerializer, HumanInterventionRequestSerializer,
    StartAutomationRequestSerializer, ProvideInterventionResponseSerializer,
    ResumeAutomationRequestSerializer, SubmitApplicationRequestSerializer
)
from .orchestrator import AutomationOrchestrator, AutomationConfig
from apps.jobs.models import Job
from apps.resumes.models import GeneratedResume, GeneratedCoverLetter


class FormFieldViewSet(viewsets.ReadOnlyModelViewSet):
    """View available form field mappings."""
    
    queryset = FormField.objects.all()
    serializer_class = FormFieldSerializer


class ApplicationPortalViewSet(viewsets.ReadOnlyModelViewSet):
    """View supported application portals."""
    
    queryset = ApplicationPortal.objects.filter(is_supported=True)
    serializer_class = ApplicationPortalSerializer


class AutomationSessionViewSet(viewsets.ModelViewSet):
    """Manage automation sessions."""
    
    def get_queryset(self):
        return AutomationSession.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        if self.action == 'list':
            return AutomationSessionListSerializer
        return AutomationSessionDetailSerializer
    
    @action(detail=False, methods=['post'])
    def start(self, request):
        """Start a new automation session."""
        serializer = StartAutomationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Get the job
        try:
            job = Job.objects.get(
                id=serializer.validated_data['job_id'],
                user=request.user
            )
        except Job.DoesNotExist:
            return Response(
                {'error': 'Job not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get resume if specified
        resume = None
        resume_path = None
        if 'resume_id' in serializer.validated_data:
            try:
                resume = GeneratedResume.objects.get(
                    id=serializer.validated_data['resume_id'],
                    user=request.user
                )
                resume_path = resume.pdf_file.path if resume.pdf_file else None
            except GeneratedResume.DoesNotExist:
                pass
        
        # Get cover letter if specified
        cover_letter = None
        cover_letter_path = None
        if 'cover_letter_id' in serializer.validated_data:
            try:
                cover_letter = GeneratedCoverLetter.objects.get(
                    id=serializer.validated_data['cover_letter_id'],
                    user=request.user
                )
                cover_letter_path = cover_letter.pdf_file.path if cover_letter.pdf_file else None
            except GeneratedCoverLetter.DoesNotExist:
                pass
        
        # Create the session
        session = AutomationSession.objects.create(
            user=request.user,
            job=job,
            resume=resume,
            cover_letter=cover_letter,
            status='pending'
        )
        
        # Build user data from profile
        user = request.user
        user_data = {
            'first_name': user.first_name,
            'last_name': user.last_name,
            'full_name': f"{user.first_name} {user.last_name}".strip(),
            'email': user.email,
            'phone': user.phone,
            'location': user.location,
            'linkedin_url': user.linkedin_url,
            'github_url': user.github_url,
            'portfolio_url': user.portfolio_url,
        }
        
        # Get most recent work experience
        recent_exp = user.work_experiences.first()
        if recent_exp:
            user_data['current_company'] = recent_exp.company
            user_data['current_title'] = recent_exp.title
        
        # Get learned answers from learning system
        from apps.learning.models import LearnedAnswer
        learned_answers = {}
        for answer in LearnedAnswer.objects.filter(user=user, is_active=True):
            learned_answers[answer.canonical_field or answer.question_hash] = {
                'value': answer.answer_value,
                'confidence': answer.confidence,
                'question': answer.question_text
            }
        
        # Configure automation
        config = AutomationConfig(
            headless=serializer.validated_data.get('headless', False)
        )
        
        # Run automation (in production, this would be a Celery task)
        orchestrator = AutomationOrchestrator(config)
        
        try:
            # Run async automation
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(
                orchestrator.start_session(
                    session,
                    user_data,
                    resume_path,
                    cover_letter_path,
                    learned_answers
                )
            )
            loop.close()
            
            # Refresh session from database
            session.refresh_from_db()
            
            return Response({
                'session': AutomationSessionDetailSerializer(session).data,
                'result': result
            })
            
        except Exception as e:
            session.status = 'failed'
            session.error_message = str(e)
            session.save()
            
            return Response(
                {
                    'error': str(e),
                    'session': AutomationSessionDetailSerializer(session).data
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        """Resume a paused automation session."""
        session = self.get_object()
        
        if session.status != 'paused':
            return Response(
                {'error': 'Session is not paused'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = ResumeAutomationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Process any intervention responses
        intervention_responses = serializer.validated_data.get('intervention_responses', [])
        for resp in intervention_responses:
            try:
                intervention = HumanInterventionRequest.objects.get(
                    id=resp['intervention_id'],
                    session=session
                )
                intervention.human_response = resp['response']
                intervention.status = 'answered'
                intervention.response_timestamp = timezone.now()
                intervention.save()
                
                # Save for future if requested
                if resp.get('save_for_future', True):
                    from apps.learning.models import LearnedAnswer
                    LearnedAnswer.objects.update_or_create(
                        user=request.user,
                        question_hash=hash(intervention.question_text),
                        defaults={
                            'question_text': intervention.question_text,
                            'question_context': intervention.question_context,
                            'answer_value': resp['response'],
                            'canonical_field': intervention.question_context.get('canonical'),
                            'confidence': 0.9,
                            'source': 'human_input'
                        }
                    )
                    
            except HumanInterventionRequest.DoesNotExist:
                pass
        
        # Resume automation (in production, this would be a Celery task)
        # ... similar to start, but continue from current state
        
        return Response({
            'message': 'Session resumed',
            'session': AutomationSessionDetailSerializer(session).data
        })
    
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Submit the application (requires explicit confirmation)."""
        session = self.get_object()
        
        serializer = SubmitApplicationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        if not serializer.validated_data.get('confirm'):
            return Response(
                {'error': 'Submission must be explicitly confirmed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Submit the application
        # ... implementation would use orchestrator.submit_application()
        
        return Response({
            'message': 'Application submitted',
            'session': AutomationSessionDetailSerializer(session).data
        })
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an automation session."""
        session = self.get_object()
        
        session.status = 'cancelled'
        session.save()
        
        return Response({
            'message': 'Session cancelled',
            'session': AutomationSessionDetailSerializer(session).data
        })
    
    @action(detail=True, methods=['get'])
    def steps(self, request, pk=None):
        """Get all steps for a session."""
        session = self.get_object()
        steps = session.steps.all()
        return Response(AutomationStepSerializer(steps, many=True).data)
    
    @action(detail=True, methods=['get'])
    def interventions(self, request, pk=None):
        """Get pending intervention requests."""
        session = self.get_object()
        interventions = session.intervention_requests.filter(status='pending')
        return Response(HumanInterventionRequestSerializer(interventions, many=True).data)


class HumanInterventionViewSet(viewsets.ModelViewSet):
    """Manage human intervention requests."""
    
    serializer_class = HumanInterventionRequestSerializer
    
    def get_queryset(self):
        return HumanInterventionRequest.objects.filter(
            session__user=self.request.user
        )
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get all pending intervention requests."""
        interventions = self.get_queryset().filter(status='pending')
        return Response(
            HumanInterventionRequestSerializer(interventions, many=True).data
        )
    
    @action(detail=True, methods=['post'])
    def respond(self, request, pk=None):
        """Respond to an intervention request."""
        intervention = self.get_object()
        
        response_value = request.data.get('response')
        if not response_value:
            return Response(
                {'error': 'Response is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        intervention.human_response = response_value
        intervention.status = 'answered'
        intervention.response_timestamp = timezone.now()
        intervention.save()
        
        # Optionally save for future
        if request.data.get('save_for_future', True):
            from apps.learning.models import LearnedAnswer
            LearnedAnswer.objects.update_or_create(
                user=request.user,
                question_hash=hash(intervention.question_text),
                defaults={
                    'question_text': intervention.question_text,
                    'question_context': intervention.question_context,
                    'answer_value': response_value,
                    'canonical_field': intervention.question_context.get('canonical'),
                    'confidence': 0.9,
                    'source': 'human_input'
                }
            )
        
        return Response(HumanInterventionRequestSerializer(intervention).data)
