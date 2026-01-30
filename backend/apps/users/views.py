"""
Views for User app.
"""

from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User, WorkExperience, Education, Skill, Certification, Project
from .serializers import (
    UserProfileSerializer, UserRegistrationSerializer,
    WorkExperienceSerializer, EducationSerializer,
    SkillSerializer, CertificationSerializer, ProjectSerializer
)


class UserRegistrationView(generics.CreateAPIView):
    """Register a new user."""
    
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Get and update current user's profile."""
    
    serializer_class = UserProfileSerializer
    
    def get_object(self):
        return self.request.user


class WorkExperienceViewSet(viewsets.ModelViewSet):
    """CRUD for work experiences."""
    
    serializer_class = WorkExperienceSerializer
    
    def get_queryset(self):
        return WorkExperience.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class EducationViewSet(viewsets.ModelViewSet):
    """CRUD for education entries."""
    
    serializer_class = EducationSerializer
    
    def get_queryset(self):
        return Education.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SkillViewSet(viewsets.ModelViewSet):
    """CRUD for skills."""
    
    serializer_class = SkillSerializer
    
    def get_queryset(self):
        return Skill.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """Bulk create skills."""
        skills_data = request.data.get('skills', [])
        created = []
        for skill_data in skills_data:
            serializer = self.get_serializer(data=skill_data)
            if serializer.is_valid():
                serializer.save(user=request.user)
                created.append(serializer.data)
        return Response({'created': created}, status=status.HTTP_201_CREATED)


class CertificationViewSet(viewsets.ModelViewSet):
    """CRUD for certifications."""
    
    serializer_class = CertificationSerializer
    
    def get_queryset(self):
        return Certification.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ProjectViewSet(viewsets.ModelViewSet):
    """CRUD for projects."""
    
    serializer_class = ProjectSerializer
    
    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
