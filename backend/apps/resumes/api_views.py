"""
API Views for Resume-related operations including ATS scoring and master resume management
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.utils import timezone
import os
import json

from .models import Resume
from .serializers import ResumeSerializer
from .ats_scoring import ATSScoringEngine, ResumeComparison
from .master_resume import MasterResumeManager, ResumeDocumentGenerator


class ResumeViewSet(viewsets.ModelViewSet):
    """ViewSet for Resume operations"""
    serializer_class = ResumeSerializer
    parser_classes = [MultiPartParser, FormParser]
    
    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user).order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['post'], url_path='master/upload')
    def upload_master_resume(self, request):
        """Upload and parse master resume (DOCX, PDF, TXT)"""
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate file extension
        ext = os.path.splitext(file.name)[1].lower()
        if ext not in ['.docx', '.pdf', '.txt']:
            return Response(
                {'error': 'Unsupported file format. Please upload DOCX, PDF, or TXT.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Save file temporarily
            temp_path = f'/tmp/resume_{request.user.id}_{timezone.now().timestamp()}{ext}'
            with open(temp_path, 'wb+') as destination:
                for chunk in file.chunks():
                    destination.write(chunk)
            
            # Parse the resume
            manager = MasterResumeManager()
            parsed_data = manager.parse_master_resume(temp_path)
            
            # Clean up temp file
            os.remove(temp_path)
            
            # Create or update master resume in database
            resume, created = Resume.objects.update_or_create(
                user=request.user,
                is_master=True,
                defaults={
                    'name': file.name,
                    'content': json.dumps(parsed_data),
                    'raw_text': parsed_data.get('raw_text', '')
                }
            )
            
            return Response({
                'success': True,
                'message': 'Master resume uploaded and parsed successfully',
                'resume_id': resume.id,
                'parsed_data': parsed_data
            })
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'], url_path='calculate_ats_score')
    def calculate_ats_score(self, request):
        """Calculate ATS score for resume text against job description"""
        resume_text = request.data.get('resume_text')
        job_description = request.data.get('job_description')
        
        if not resume_text or not job_description:
            return Response(
                {'error': 'Both resume_text and job_description are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        engine = ATSScoringEngine()
        score = engine.calculate_score(resume_text, job_description)
        
        return Response({'score': score})
    
    @action(detail=False, methods=['post'], url_path='compare_resumes')
    def compare_resumes(self, request):
        """Compare original and tailored resumes"""
        original_text = request.data.get('original_text')
        tailored_text = request.data.get('tailored_text')
        job_description = request.data.get('job_description')
        
        if not all([original_text, tailored_text, job_description]):
            return Response(
                {'error': 'original_text, tailored_text, and job_description are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        comparison = ResumeComparison()
        result = comparison.compare(original_text, tailored_text, job_description)
        
        return Response({'comparison': result})
    
    @action(detail=False, methods=['post'], url_path='generate_tailored')
    def generate_tailored(self, request):
        """Generate a tailored resume for a specific job"""
        job_id = request.data.get('job_id')
        
        if not job_id:
            return Response({'error': 'job_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Get master resume
        try:
            master_resume = Resume.objects.get(user=request.user, is_master=True)
        except Resume.DoesNotExist:
            return Response(
                {'error': 'No master resume found. Please upload one first.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get job
        from apps.jobs.models import Job
        try:
            job = Job.objects.get(id=job_id)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Parse master resume content
        try:
            resume_data = json.loads(master_resume.content) if master_resume.content else {}
        except json.JSONDecodeError:
            resume_data = {}
        
        # Generate tailored resume using AI
        from apps.automation.ai_services import AIService
        ai_service = AIService()
        
        tailored_data = ai_service.tailor_resume(
            resume_data=resume_data,
            job_title=job.title,
            job_description=job.description or '',
            company_name=job.company_name,
            required_skills=job.required_skills or []
        )
        
        # Create the tailored resume record
        tailored_resume = Resume.objects.create(
            user=request.user,
            name=f"Resume for {job.title} at {job.company_name}",
            content=json.dumps(tailored_data),
            raw_text=tailored_data.get('raw_text', ''),
            job=job,
            is_master=False
        )
        
        return Response({
            'success': True,
            'resume_id': tailored_resume.id,
            'resume_data': tailored_data
        })
    
    @action(detail=True, methods=['get'], url_path='download_docx')
    def download_docx(self, request, pk=None):
        """Download resume as DOCX"""
        resume = self.get_object()
        
        try:
            resume_data = json.loads(resume.content) if resume.content else {}
        except json.JSONDecodeError:
            return Response({'error': 'Invalid resume data'}, status=status.HTTP_400_BAD_REQUEST)
        
        generator = ResumeDocumentGenerator()
        docx_content = generator.generate_docx(resume_data)
        
        from django.http import HttpResponse
        response = HttpResponse(
            docx_content,
            content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
        response['Content-Disposition'] = f'attachment; filename="{resume.name}.docx"'
        return response
    
    @action(detail=True, methods=['get'], url_path='download_pdf')
    def download_pdf(self, request, pk=None):
        """Download resume as PDF"""
        resume = self.get_object()
        
        try:
            resume_data = json.loads(resume.content) if resume.content else {}
        except json.JSONDecodeError:
            return Response({'error': 'Invalid resume data'}, status=status.HTTP_400_BAD_REQUEST)
        
        generator = ResumeDocumentGenerator()
        pdf_content = generator.generate_pdf(resume_data)
        
        from django.http import HttpResponse
        response = HttpResponse(pdf_content, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{resume.name}.pdf"'
        return response
    
    @action(detail=False, methods=['get'], url_path='latest/download_docx')
    def download_latest_docx(self, request):
        """Download the latest tailored resume as DOCX"""
        resume = self.get_queryset().filter(is_master=False).first()
        if not resume:
            return Response({'error': 'No tailored resume found'}, status=status.HTTP_404_NOT_FOUND)
        
        return self.download_docx(request, pk=resume.pk)
