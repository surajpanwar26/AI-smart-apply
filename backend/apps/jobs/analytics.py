"""
Analytics and Tracking System
Comprehensive analytics for job applications and performance tracking.
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict

from django.db.models import Count, Avg, Q, F
from django.db.models.functions import TruncDate, TruncWeek, TruncMonth
from django.utils import timezone


@dataclass
class ApplicationStats:
    """Statistics for job applications."""
    total_applications: int = 0
    pending: int = 0
    in_review: int = 0
    interviews: int = 0
    offers: int = 0
    rejected: int = 0
    withdrawn: int = 0
    response_rate: float = 0.0
    interview_rate: float = 0.0
    offer_rate: float = 0.0
    avg_response_time_days: float = 0.0


@dataclass
class TimelineData:
    """Time series data for charts."""
    dates: List[str] = field(default_factory=list)
    applications: List[int] = field(default_factory=list)
    responses: List[int] = field(default_factory=list)
    interviews: List[int] = field(default_factory=list)


@dataclass
class SkillsAnalysis:
    """Analysis of skills and job requirements."""
    most_requested_skills: List[Dict[str, Any]] = field(default_factory=list)
    skill_match_scores: Dict[str, float] = field(default_factory=dict)
    skill_gaps: List[str] = field(default_factory=list)
    improvement_suggestions: List[str] = field(default_factory=list)


class AnalyticsEngine:
    """
    Production-grade analytics engine for job application tracking.
    """
    
    def __init__(self, user):
        self.user = user
    
    def get_dashboard_stats(
        self,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get comprehensive dashboard statistics.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with all dashboard metrics
        """
        from apps.jobs.models import JobApplication
        
        start_date = timezone.now() - timedelta(days=days)
        
        applications = JobApplication.objects.filter(
            user=self.user,
            created_at__gte=start_date
        )
        
        # Basic counts
        total = applications.count()
        by_status = dict(
            applications.values('status').annotate(count=Count('id')).values_list('status', 'count')
        )
        
        pending = by_status.get('pending', 0) + by_status.get('submitted', 0)
        in_review = by_status.get('in_review', 0) + by_status.get('screening', 0)
        interviews = by_status.get('interview', 0) + by_status.get('interviewing', 0)
        offers = by_status.get('offer', 0)
        rejected = by_status.get('rejected', 0)
        withdrawn = by_status.get('withdrawn', 0)
        
        # Calculate rates
        responded = interviews + offers + rejected
        response_rate = (responded / total * 100) if total > 0 else 0
        interview_rate = (interviews / total * 100) if total > 0 else 0
        offer_rate = (offers / total * 100) if total > 0 else 0
        
        # Calculate average response time
        with_response = applications.filter(
            response_date__isnull=False
        ).annotate(
            response_days=F('response_date') - F('applied_date')
        )
        
        avg_response_days = 0
        if with_response.exists():
            total_days = sum(
                (app.response_date - app.applied_date).days 
                for app in with_response 
                if app.response_date and app.applied_date
            )
            avg_response_days = total_days / with_response.count()
        
        stats = ApplicationStats(
            total_applications=total,
            pending=pending,
            in_review=in_review,
            interviews=interviews,
            offers=offers,
            rejected=rejected,
            withdrawn=withdrawn,
            response_rate=round(response_rate, 1),
            interview_rate=round(interview_rate, 1),
            offer_rate=round(offer_rate, 1),
            avg_response_time_days=round(avg_response_days, 1)
        )
        
        return {
            'stats': stats.__dict__,
            'period_days': days,
            'generated_at': timezone.now().isoformat()
        }
    
    def get_timeline_data(
        self,
        days: int = 30,
        granularity: str = 'day'
    ) -> TimelineData:
        """
        Get time series data for charts.
        
        Args:
            days: Number of days to analyze
            granularity: 'day', 'week', or 'month'
            
        Returns:
            TimelineData for charting
        """
        from apps.jobs.models import JobApplication
        
        start_date = timezone.now() - timedelta(days=days)
        
        # Choose truncation function
        if granularity == 'week':
            trunc_func = TruncWeek
            date_format = '%Y-W%W'
        elif granularity == 'month':
            trunc_func = TruncMonth
            date_format = '%Y-%m'
        else:
            trunc_func = TruncDate
            date_format = '%Y-%m-%d'
        
        # Applications over time
        applications = JobApplication.objects.filter(
            user=self.user,
            created_at__gte=start_date
        ).annotate(
            period=trunc_func('created_at')
        ).values('period').annotate(
            count=Count('id')
        ).order_by('period')
        
        # Responses over time
        responses = JobApplication.objects.filter(
            user=self.user,
            response_date__gte=start_date
        ).annotate(
            period=trunc_func('response_date')
        ).values('period').annotate(
            count=Count('id')
        ).order_by('period')
        
        # Interviews over time
        interviews = JobApplication.objects.filter(
            user=self.user,
            status__in=['interview', 'interviewing'],
            updated_at__gte=start_date
        ).annotate(
            period=trunc_func('updated_at')
        ).values('period').annotate(
            count=Count('id')
        ).order_by('period')
        
        # Build timeline
        dates = []
        app_counts = []
        response_counts = []
        interview_counts = []
        
        # Create lookup dicts
        app_lookup = {str(a['period']): a['count'] for a in applications}
        response_lookup = {str(r['period']): r['count'] for r in responses}
        interview_lookup = {str(i['period']): i['count'] for i in interviews}
        
        # Generate date range
        current = start_date.date()
        end = timezone.now().date()
        
        while current <= end:
            date_str = current.strftime(date_format)
            dates.append(date_str)
            app_counts.append(app_lookup.get(date_str, 0))
            response_counts.append(response_lookup.get(date_str, 0))
            interview_counts.append(interview_lookup.get(date_str, 0))
            
            if granularity == 'week':
                current += timedelta(weeks=1)
            elif granularity == 'month':
                current += timedelta(days=30)
            else:
                current += timedelta(days=1)
        
        return TimelineData(
            dates=dates,
            applications=app_counts,
            responses=response_counts,
            interviews=interview_counts
        )
    
    def get_skills_analysis(self) -> SkillsAnalysis:
        """
        Analyze skills from applied jobs and user profile.
        
        Returns:
            SkillsAnalysis with recommendations
        """
        from apps.jobs.models import JobApplication, Job
        
        # Get all jobs user applied to
        applied_jobs = Job.objects.filter(
            applications__user=self.user
        ).distinct()
        
        # Aggregate required skills
        skill_frequency = defaultdict(int)
        for job in applied_jobs:
            if job.required_skills:
                for skill in job.required_skills:
                    skill_frequency[skill.lower()] += 1
        
        # Sort by frequency
        most_requested = sorted(
            skill_frequency.items(),
            key=lambda x: x[1],
            reverse=True
        )[:20]
        
        most_requested_skills = [
            {'skill': skill, 'count': count, 'percentage': round(count / len(applied_jobs) * 100, 1)}
            for skill, count in most_requested
        ] if applied_jobs else []
        
        # Get user skills
        user_skills = set()
        if hasattr(self.user, 'skills'):
            user_skills = set(s.name.lower() for s in self.user.skills.all())
        
        # Calculate match scores and gaps
        skill_match_scores = {}
        skill_gaps = []
        
        for skill, count in most_requested[:10]:
            if skill in user_skills:
                skill_match_scores[skill] = 100
            else:
                skill_match_scores[skill] = 0
                skill_gaps.append(skill)
        
        # Generate suggestions
        suggestions = []
        if skill_gaps:
            suggestions.append(f"Consider learning: {', '.join(skill_gaps[:5])}")
            suggestions.append("These skills appear frequently in jobs you're interested in")
        
        return SkillsAnalysis(
            most_requested_skills=most_requested_skills,
            skill_match_scores=skill_match_scores,
            skill_gaps=skill_gaps[:10],
            improvement_suggestions=suggestions
        )
    
    def get_company_insights(self) -> Dict[str, Any]:
        """
        Get insights about companies user has applied to.
        
        Returns:
            Dictionary with company analytics
        """
        from apps.jobs.models import JobApplication
        
        applications = JobApplication.objects.filter(user=self.user)
        
        # Top companies by applications
        by_company = applications.values(
            'job__company_name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Response rates by company
        company_responses = applications.values(
            'job__company_name'
        ).annotate(
            total=Count('id'),
            responded=Count('id', filter=Q(status__in=['interview', 'offer', 'rejected']))
        )
        
        company_stats = []
        for company in company_responses:
            if company['total'] > 0:
                company_stats.append({
                    'company': company['job__company_name'],
                    'applications': company['total'],
                    'response_rate': round(company['responded'] / company['total'] * 100, 1)
                })
        
        # Sort by response rate
        company_stats.sort(key=lambda x: x['response_rate'], reverse=True)
        
        return {
            'top_companies': list(by_company),
            'company_response_rates': company_stats[:15],
            'total_unique_companies': applications.values('job__company_name').distinct().count()
        }
    
    def get_job_source_analysis(self) -> Dict[str, Any]:
        """
        Analyze job sources and their effectiveness.
        
        Returns:
            Dictionary with source analytics
        """
        from apps.jobs.models import JobApplication
        
        applications = JobApplication.objects.filter(user=self.user)
        
        # Count by source
        by_source = applications.values(
            'job__source'
        ).annotate(
            total=Count('id'),
            interviews=Count('id', filter=Q(status__in=['interview', 'interviewing'])),
            offers=Count('id', filter=Q(status='offer'))
        )
        
        source_stats = []
        for source in by_source:
            source_name = source['job__source'] or 'Unknown'
            total = source['total']
            if total > 0:
                source_stats.append({
                    'source': source_name,
                    'applications': total,
                    'interviews': source['interviews'],
                    'offers': source['offers'],
                    'interview_rate': round(source['interviews'] / total * 100, 1),
                    'offer_rate': round(source['offers'] / total * 100, 1)
                })
        
        # Sort by effectiveness (interview rate)
        source_stats.sort(key=lambda x: x['interview_rate'], reverse=True)
        
        return {
            'sources': source_stats,
            'most_effective': source_stats[0] if source_stats else None,
            'total_sources': len(source_stats)
        }
    
    def get_ats_score_trends(self) -> Dict[str, Any]:
        """
        Track ATS score trends over time.
        
        Returns:
            Dictionary with ATS score analytics
        """
        from apps.jobs.models import JobApplication
        from apps.resumes.models import Resume
        
        # Get resumes with ATS scores
        resumes = Resume.objects.filter(
            user=self.user,
            ats_score__isnull=False
        ).order_by('created_at')
        
        scores = [{'date': r.created_at.isoformat(), 'score': r.ats_score} for r in resumes]
        
        # Calculate averages
        if scores:
            avg_score = sum(s['score'] for s in scores) / len(scores)
            latest_score = scores[-1]['score']
            first_score = scores[0]['score']
            improvement = latest_score - first_score
        else:
            avg_score = 0
            latest_score = 0
            first_score = 0
            improvement = 0
        
        return {
            'scores': scores,
            'average_score': round(avg_score, 1),
            'latest_score': latest_score,
            'total_improvement': improvement,
            'total_resumes': len(scores)
        }
    
    def generate_weekly_report(self) -> Dict[str, Any]:
        """
        Generate a comprehensive weekly report.
        
        Returns:
            Dictionary with weekly summary
        """
        stats = self.get_dashboard_stats(days=7)
        timeline = self.get_timeline_data(days=7)
        
        # Calculate week-over-week changes
        prev_stats = self.get_dashboard_stats(days=14)
        
        current_total = stats['stats']['total_applications']
        prev_week_total = prev_stats['stats']['total_applications'] - current_total
        
        if prev_week_total > 0:
            change_percent = ((current_total - prev_week_total) / prev_week_total) * 100
        else:
            change_percent = 100 if current_total > 0 else 0
        
        return {
            'period': 'weekly',
            'generated_at': timezone.now().isoformat(),
            'stats': stats['stats'],
            'timeline': {
                'dates': timeline.dates,
                'applications': timeline.applications,
                'responses': timeline.responses,
                'interviews': timeline.interviews
            },
            'week_over_week': {
                'applications_change': change_percent,
                'previous_week_total': prev_week_total,
                'current_week_total': current_total
            },
            'recommendations': self._generate_recommendations(stats['stats'])
        }
    
    def _generate_recommendations(self, stats: Dict) -> List[str]:
        """Generate actionable recommendations based on stats."""
        recommendations = []
        
        if stats['total_applications'] < 5:
            recommendations.append("Try to apply to at least 10-15 jobs per week for best results")
        
        if stats['response_rate'] < 20:
            recommendations.append("Low response rate - consider tailoring your resume more for each job")
        
        if stats['interview_rate'] < 10:
            recommendations.append("Focus on jobs that closely match your skills and experience")
        
        if stats['rejected'] > stats['interviews']:
            recommendations.append("Consider getting your resume reviewed or updating your skills section")
        
        return recommendations


class NotificationManager:
    """
    Manage application status notifications and reminders.
    """
    
    def __init__(self, user):
        self.user = user
    
    def get_pending_follow_ups(self) -> List[Dict]:
        """Get applications that need follow-up."""
        from apps.jobs.models import JobApplication
        
        # Applications submitted more than 7 days ago without response
        follow_up_threshold = timezone.now() - timedelta(days=7)
        
        pending = JobApplication.objects.filter(
            user=self.user,
            status__in=['submitted', 'pending'],
            created_at__lt=follow_up_threshold,
            followed_up=False
        ).select_related('job')
        
        return [
            {
                'id': app.id,
                'job_title': app.job.title,
                'company': app.job.company_name,
                'applied_date': app.created_at.isoformat(),
                'days_since_applied': (timezone.now() - app.created_at).days
            }
            for app in pending
        ]
    
    def get_upcoming_interviews(self, days: int = 7) -> List[Dict]:
        """Get upcoming interviews."""
        from apps.jobs.models import Interview
        
        upcoming = Interview.objects.filter(
            application__user=self.user,
            scheduled_at__gte=timezone.now(),
            scheduled_at__lte=timezone.now() + timedelta(days=days)
        ).select_related('application__job').order_by('scheduled_at')
        
        return [
            {
                'id': interview.id,
                'job_title': interview.application.job.title,
                'company': interview.application.job.company_name,
                'scheduled_at': interview.scheduled_at.isoformat(),
                'interview_type': interview.interview_type,
                'days_until': (interview.scheduled_at.date() - timezone.now().date()).days
            }
            for interview in upcoming
        ]
    
    def get_recent_updates(self, days: int = 7) -> List[Dict]:
        """Get recent application status updates."""
        from apps.jobs.models import JobApplication
        
        recent = JobApplication.objects.filter(
            user=self.user,
            updated_at__gte=timezone.now() - timedelta(days=days)
        ).exclude(
            status='pending'
        ).select_related('job').order_by('-updated_at')[:20]
        
        return [
            {
                'id': app.id,
                'job_title': app.job.title,
                'company': app.job.company_name,
                'status': app.status,
                'updated_at': app.updated_at.isoformat()
            }
            for app in recent
        ]
