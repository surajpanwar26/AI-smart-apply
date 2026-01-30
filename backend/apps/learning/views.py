"""
Views for Learning app.
"""

from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import LearnedAnswer, QuestionCluster, AnswerTemplate, ApplicationFeedback
from .serializers import (
    LearnedAnswerSerializer, LearnedAnswerCreateSerializer,
    QuestionClusterSerializer, AnswerTemplateSerializer,
    ApplicationFeedbackSerializer, FindSimilarRequestSerializer,
    SimilarQuestionSerializer
)
from .engine import LearningEngine


class LearnedAnswerViewSet(viewsets.ModelViewSet):
    """Manage learned answers."""
    
    def get_queryset(self):
        return LearnedAnswer.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        if self.action == 'create':
            return LearnedAnswerCreateSerializer
        return LearnedAnswerSerializer
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def find_similar(self, request):
        """Find similar questions to get suggested answer."""
        serializer = FindSimilarRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        question_text = serializer.validated_data['question_text']
        threshold = serializer.validated_data.get('threshold', 0.75)
        
        # Get all learned answers for user
        learned = list(self.get_queryset().filter(is_active=True).values(
            'question_text', 'answer_value', 'question_hash', 'times_used'
        ))
        
        # Find similar questions
        engine = LearningEngine()
        similar = engine.find_similar_questions(question_text, learned, threshold)
        
        return Response({
            'query': question_text,
            'similar': SimilarQuestionSerializer(similar, many=True).data
        })
    
    @action(detail=False, methods=['post'])
    def bulk_import(self, request):
        """Bulk import answers from a template or export."""
        answers_data = request.data.get('answers', [])
        created = []
        
        for answer_data in answers_data:
            serializer = LearnedAnswerCreateSerializer(data=answer_data)
            if serializer.is_valid():
                obj = serializer.save(user=request.user, source='imported')
                created.append(LearnedAnswerSerializer(obj).data)
        
        return Response({
            'created': len(created),
            'answers': created
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def export(self, request):
        """Export all learned answers."""
        answers = self.get_queryset().filter(is_active=True)
        return Response({
            'count': answers.count(),
            'answers': LearnedAnswerSerializer(answers, many=True).data
        })
    
    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        """Archive (deactivate) a learned answer."""
        answer = self.get_object()
        answer.is_active = False
        answer.save()
        return Response(LearnedAnswerSerializer(answer).data)


class QuestionClusterViewSet(viewsets.ModelViewSet):
    """Manage question clusters."""
    
    serializer_class = QuestionClusterSerializer
    
    def get_queryset(self):
        return QuestionCluster.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def auto_cluster(self, request):
        """Automatically cluster similar questions."""
        engine = LearningEngine()
        
        # Get all questions
        answers = LearnedAnswer.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('question_text', flat=True)
        
        questions = list(answers)
        
        if len(questions) < 2:
            return Response({'message': 'Not enough questions to cluster'})
        
        # Cluster questions
        clusters = engine.cluster_questions(questions)
        
        # Create cluster objects
        created_clusters = []
        for cluster_id, indices in clusters.items():
            cluster_questions = [questions[i] for i in indices]
            patterns = engine.extract_question_patterns(cluster_questions)
            
            cluster = QuestionCluster.objects.create(
                user=request.user,
                name=f"Cluster {cluster_id + 1}",
                question_patterns=patterns
            )
            created_clusters.append(QuestionClusterSerializer(cluster).data)
        
        return Response({
            'clusters_created': len(created_clusters),
            'clusters': created_clusters
        })


class AnswerTemplateViewSet(viewsets.ModelViewSet):
    """Manage answer templates."""
    
    serializer_class = AnswerTemplateSerializer
    
    def get_queryset(self):
        return AnswerTemplate.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def render(self, request, pk=None):
        """Render a template with provided values."""
        template = self.get_object()
        values = request.data.get('values', {})
        
        content = template.template_content
        for placeholder in template.placeholders:
            if placeholder in values:
                content = content.replace(f'{{{placeholder}}}', values[placeholder])
        
        return Response({'rendered': content})


class ApplicationFeedbackViewSet(viewsets.ModelViewSet):
    """Manage application feedback."""
    
    serializer_class = ApplicationFeedbackSerializer
    
    def get_queryset(self):
        return ApplicationFeedback.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get feedback statistics."""
        feedback = self.get_queryset()
        
        total = feedback.count()
        by_outcome = {}
        
        for code, name in ApplicationFeedback.OUTCOME_CHOICES:
            by_outcome[code] = feedback.filter(outcome=code).count()
        
        # Calculate success rate
        positive_outcomes = feedback.filter(
            outcome__in=['interview', 'offer', 'accepted']
        ).count()
        success_rate = positive_outcomes / total if total > 0 else 0
        
        return Response({
            'total_feedback': total,
            'by_outcome': by_outcome,
            'success_rate': round(success_rate, 3)
        })
