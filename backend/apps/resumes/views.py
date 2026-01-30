"""
Views for Resumes app.
"""

from django.core.files.base import ContentFile
from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import (
    ResumeTemplate, MasterResume, GeneratedResume,
    CoverLetterTemplate, GeneratedCoverLetter
)
from .serializers import (
    ResumeTemplateSerializer, MasterResumeSerializer, GeneratedResumeSerializer,
    GenerateResumeRequestSerializer, CoverLetterTemplateSerializer,
    GeneratedCoverLetterSerializer, GenerateCoverLetterRequestSerializer
)
from .generation import ResumeGenerationEngine
from .cover_letter import CoverLetterGenerationEngine
from apps.jobs.models import Job


class ResumeTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    """List and retrieve resume templates."""
    
    queryset = ResumeTemplate.objects.filter(is_active=True)
    serializer_class = ResumeTemplateSerializer


class MasterResumeView(generics.RetrieveUpdateAPIView):
    """Get and update master resume settings."""
    
    serializer_class = MasterResumeSerializer
    
    def get_object(self):
        obj, created = MasterResume.objects.get_or_create(user=self.request.user)
        return obj


class GeneratedResumeViewSet(viewsets.ModelViewSet):
    """CRUD for generated resumes."""
    
    serializer_class = GeneratedResumeSerializer
    
    def get_queryset(self):
        return GeneratedResume.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate a new tailored resume for a job."""
        serializer = GenerateResumeRequestSerializer(data=request.data)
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
        
        # Get template (optional)
        template = None
        if 'template_id' in serializer.validated_data:
            try:
                template = ResumeTemplate.objects.get(
                    id=serializer.validated_data['template_id'],
                    is_active=True
                )
            except ResumeTemplate.DoesNotExist:
                pass
        
        # Generate resume
        engine = ResumeGenerationEngine()
        
        job_analysis = job.match_analysis or {}
        job_analysis['required_skills'] = job.required_skills or []
        job_analysis['keywords'] = job.keywords or []
        
        resume_data = engine.generate_tailored_resume(
            request.user,
            job,
            job_analysis,
            template
        )
        
        # Create the GeneratedResume record
        generated = GeneratedResume.objects.create(
            user=request.user,
            job=job,
            template=template,
            content={
                'contact': resume_data.contact,
                'summary': resume_data.summary,
                'experience': [
                    {
                        'company': exp.company,
                        'title': exp.title,
                        'location': exp.location,
                        'start_date': exp.start_date,
                        'end_date': exp.end_date,
                        'bullets': exp.bullets
                    }
                    for exp in resume_data.experience
                ],
                'education': resume_data.education,
                'skills': resume_data.skills,
                'certifications': resume_data.certifications,
                'projects': resume_data.projects,
            },
            keywords_included=resume_data.keywords,
            tailoring_details={
                'job_title': job.title,
                'company': job.company_name,
                'target_skills': job_analysis.get('required_skills', [])[:10]
            },
            status='ready'
        )
        
        # Generate files
        output_format = serializer.validated_data.get('format', 'both')
        
        if output_format in ['pdf', 'both']:
            pdf_buffer = engine.generate_pdf(resume_data)
            generated.pdf_file.save(
                f'resume_{generated.id}.pdf',
                ContentFile(pdf_buffer.read())
            )
        
        if output_format in ['docx', 'both']:
            docx_buffer = engine.generate_docx(resume_data)
            generated.docx_file.save(
                f'resume_{generated.id}.docx',
                ContentFile(docx_buffer.read())
            )
        
        generated.save()
        
        return Response(
            GeneratedResumeSerializer(generated).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'])
    def regenerate(self, request, pk=None):
        """Regenerate a resume with new version."""
        original = self.get_object()
        
        # Create new version
        original.pk = None
        original.version += 1
        original.status = 'generating'
        original.save()
        
        # Re-run generation
        # ... similar to generate() above
        
        return Response(GeneratedResumeSerializer(original).data)
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Get download URLs for resume files."""
        resume = self.get_object()
        
        return Response({
            'pdf_url': request.build_absolute_uri(resume.pdf_file.url) if resume.pdf_file else None,
            'docx_url': request.build_absolute_uri(resume.docx_file.url) if resume.docx_file else None,
        })


class CoverLetterTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    """List and retrieve cover letter templates."""
    
    queryset = CoverLetterTemplate.objects.filter(is_active=True)
    serializer_class = CoverLetterTemplateSerializer


class GeneratedCoverLetterViewSet(viewsets.ModelViewSet):
    """CRUD for generated cover letters."""
    
    serializer_class = GeneratedCoverLetterSerializer
    
    def get_queryset(self):
        return GeneratedCoverLetter.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate a new cover letter for a job."""
        serializer = GenerateCoverLetterRequestSerializer(data=request.data)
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
        
        # Generate cover letter
        engine = CoverLetterGenerationEngine()
        
        job_analysis = job.match_analysis or {}
        job_analysis['required_skills'] = job.required_skills or []
        job_analysis['keywords'] = job.keywords or []
        job_analysis['responsibilities'] = []
        job_analysis['seniority_level'] = job.seniority_level
        
        result = engine.generate_cover_letter(
            request.user,
            job,
            job_analysis,
            style=serializer.validated_data.get('style', 'formal'),
            referral_name=serializer.validated_data.get('referral_name'),
            custom_points=serializer.validated_data.get('custom_points')
        )
        
        # Create the GeneratedCoverLetter record
        generated = GeneratedCoverLetter.objects.create(
            user=request.user,
            job=job,
            content=result['content'],
            generation_explanation=result['explanation'],
            customizations={
                'style': result['style'],
                'metadata': result['metadata']
            },
            status='ready'
        )
        
        # Generate files
        output_format = serializer.validated_data.get('format', 'both')
        user_name = f"{request.user.first_name} {request.user.last_name}".strip()
        
        if output_format in ['pdf', 'both']:
            pdf_buffer = engine.generate_pdf(result['content'], user_name)
            generated.pdf_file.save(
                f'cover_letter_{generated.id}.pdf',
                ContentFile(pdf_buffer.read())
            )
        
        if output_format in ['docx', 'both']:
            docx_buffer = engine.generate_docx(result['content'], user_name)
            generated.docx_file.save(
                f'cover_letter_{generated.id}.docx',
                ContentFile(docx_buffer.read())
            )
        
        generated.save()
        
        return Response(
            GeneratedCoverLetterSerializer(generated).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'])
    def update_content(self, request, pk=None):
        """Update cover letter content (manual edits)."""
        cover_letter = self.get_object()
        new_content = request.data.get('content')
        
        if not new_content:
            return Response(
                {'error': 'Content is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        cover_letter.content = new_content
        cover_letter.save()
        
        return Response(GeneratedCoverLetterSerializer(cover_letter).data)
