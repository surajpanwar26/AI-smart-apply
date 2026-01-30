"""
URL patterns for Learning app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    LearnedAnswerViewSet, QuestionClusterViewSet,
    AnswerTemplateViewSet, ApplicationFeedbackViewSet
)

router = DefaultRouter()
router.register(r'answers', LearnedAnswerViewSet, basename='learned-answer')
router.register(r'clusters', QuestionClusterViewSet, basename='question-cluster')
router.register(r'templates', AnswerTemplateViewSet, basename='answer-template')
router.register(r'feedback', ApplicationFeedbackViewSet, basename='application-feedback')

urlpatterns = [
    path('', include(router.urls)),
]
