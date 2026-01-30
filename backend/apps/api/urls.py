"""
Main API URL configuration.
"""

from django.urls import path
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Health check endpoint."""
    return Response({
        'status': 'healthy',
        'version': '1.0.0',
        'service': 'AI Smart Apply'
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    """API root endpoint with available endpoints."""
    return Response({
        'health': '/api/v1/health/',
        'users': '/api/v1/users/',
        'jobs': '/api/v1/jobs/',
        'resumes': '/api/v1/resumes/',
        'automation': '/api/v1/automation/',
        'learning': '/api/v1/learning/',
    })


urlpatterns = [
    path('', api_root, name='api-root'),
    path('health/', health_check, name='health-check'),
]
