"""
URL Configuration for the AI Smart Apply API
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

# Import viewsets
from apps.resumes.api_views import ResumeViewSet
from apps.jobs.api_views import AnalyticsViewSet, NotificationsViewSet
from apps.automation.api_views import (
    GmailViewSet, 
    ReferralEmailViewSet, 
    FollowUpEmailViewSet, 
    ThankYouEmailViewSet
)


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Health check endpoint to verify backend is running."""
    return Response({
        'status': 'ok',
        'message': 'AI Smart Apply backend is running',
        'version': '1.0.0'
    })


# Create router
router = DefaultRouter()

# Register viewsets
router.register(r'resumes', ResumeViewSet, basename='resume')
router.register(r'analytics', AnalyticsViewSet, basename='analytics')
router.register(r'notifications', NotificationsViewSet, basename='notification')

# Automation routes
router.register(r'automation/gmail', GmailViewSet, basename='gmail')
router.register(r'automation/referral-email', ReferralEmailViewSet, basename='referral-email')
router.register(r'automation/follow-up-email', FollowUpEmailViewSet, basename='follow-up-email')
router.register(r'automation/thank-you-email', ThankYouEmailViewSet, basename='thank-you-email')

urlpatterns = [
    path('health/', health_check, name='health-check'),
    path('', include(router.urls)),
]
