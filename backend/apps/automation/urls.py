"""
URL patterns for Automation app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    FormFieldViewSet, ApplicationPortalViewSet,
    AutomationSessionViewSet, HumanInterventionViewSet
)

router = DefaultRouter()
router.register(r'fields', FormFieldViewSet, basename='form-field')
router.register(r'portals', ApplicationPortalViewSet, basename='application-portal')
router.register(r'sessions', AutomationSessionViewSet, basename='automation-session')
router.register(r'interventions', HumanInterventionViewSet, basename='intervention')

urlpatterns = [
    path('', include(router.urls)),
]
