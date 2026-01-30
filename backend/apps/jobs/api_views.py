"""
API Views for Analytics operations
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from datetime import timedelta

from .analytics import AnalyticsEngine, NotificationManager


class AnalyticsViewSet(viewsets.ViewSet):
    """ViewSet for Analytics operations"""
    
    @action(detail=False, methods=['get'], url_path='dashboard')
    def dashboard(self, request):
        """Get dashboard statistics"""
        engine = AnalyticsEngine(request.user)
        stats = engine.get_dashboard_stats()
        return Response(stats)
    
    @action(detail=False, methods=['get'], url_path='timeline')
    def timeline(self, request):
        """Get application timeline data"""
        days = int(request.query_params.get('days', 30))
        engine = AnalyticsEngine(request.user)
        data = engine.get_timeline_data(days=days)
        return Response(data)
    
    @action(detail=False, methods=['get'], url_path='skills')
    def skills(self, request):
        """Get skills analysis"""
        engine = AnalyticsEngine(request.user)
        data = engine.get_skills_analysis()
        return Response(data)
    
    @action(detail=False, methods=['get'], url_path='companies')
    def companies(self, request):
        """Get company insights"""
        limit = int(request.query_params.get('limit', 10))
        engine = AnalyticsEngine(request.user)
        data = engine.get_company_insights(limit=limit)
        return Response(data)
    
    @action(detail=False, methods=['get'], url_path='sources')
    def sources(self, request):
        """Get job source analysis"""
        engine = AnalyticsEngine(request.user)
        data = engine.get_job_source_analysis()
        return Response(data)
    
    @action(detail=False, methods=['get'], url_path='ats-trends')
    def ats_trends(self, request):
        """Get ATS score trends"""
        engine = AnalyticsEngine(request.user)
        data = engine.get_ats_score_trends()
        return Response(data)
    
    @action(detail=False, methods=['get'], url_path='weekly-report')
    def weekly_report(self, request):
        """Get weekly report"""
        engine = AnalyticsEngine(request.user)
        data = engine.generate_weekly_report()
        return Response(data)


class NotificationsViewSet(viewsets.ViewSet):
    """ViewSet for Notifications"""
    
    def list(self, request):
        """Get all notifications for user"""
        unread_only = request.query_params.get('unread', 'false').lower() == 'true'
        limit = int(request.query_params.get('limit', 20))
        
        manager = NotificationManager(request.user)
        
        # Get pending follow-ups
        follow_ups = manager.get_pending_follow_ups()
        
        # Get upcoming interviews
        interviews = manager.get_upcoming_interviews()
        
        # Get recent updates
        updates = manager.get_recent_updates(days=7)
        
        # Combine and sort by date
        notifications = []
        
        for fu in follow_ups:
            notifications.append({
                'id': f'follow-up-{fu["job_id"]}',
                'type': 'follow_up',
                'title': f'Follow up with {fu["company_name"]}',
                'description': f'{fu["title"]} - Applied {fu["days_since_applied"]} days ago',
                'date': fu['applied_at'],
                'read': False,
                'action_url': f'/jobs/{fu["job_id"]}'
            })
        
        for interview in interviews:
            notifications.append({
                'id': f'interview-{interview["job_id"]}',
                'type': 'interview',
                'title': f'Upcoming interview: {interview["company_name"]}',
                'description': f'{interview["title"]}',
                'date': interview['interview_date'],
                'read': False,
                'action_url': f'/jobs/{interview["job_id"]}'
            })
        
        for update in updates:
            notifications.append({
                'id': f'update-{update["job_id"]}',
                'type': 'status_update',
                'title': f'Status update: {update["company_name"]}',
                'description': f'{update["title"]} - {update["status"]}',
                'date': update['updated_at'],
                'read': True,
                'action_url': f'/jobs/{update["job_id"]}'
            })
        
        # Sort by date descending
        notifications.sort(key=lambda x: x['date'], reverse=True)
        
        # Apply limit
        notifications = notifications[:limit]
        
        return Response({
            'count': len(notifications),
            'results': notifications
        })
    
    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        """Mark notification as read"""
        # Implementation would update notification status in database
        return Response({'success': True})
    
    @action(detail=False, methods=['post'], url_path='mark-all-read')
    def mark_all_read(self, request):
        """Mark all notifications as read"""
        return Response({'success': True})
