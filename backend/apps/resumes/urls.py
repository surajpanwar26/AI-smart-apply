"""
URL patterns for Resumes app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ResumeTemplateViewSet, MasterResumeView, GeneratedResumeViewSet,
    CoverLetterTemplateViewSet, GeneratedCoverLetterViewSet
)

router = DefaultRouter()
router.register(r'templates', ResumeTemplateViewSet, basename='resume-template')
router.register(r'generated', GeneratedResumeViewSet, basename='generated-resume')
router.register(r'cover-letter-templates', CoverLetterTemplateViewSet, basename='cover-letter-template')
router.register(r'cover-letters', GeneratedCoverLetterViewSet, basename='cover-letter')

urlpatterns = [
    path('master/', MasterResumeView.as_view(), name='master-resume'),
    path('', include(router.urls)),
]
