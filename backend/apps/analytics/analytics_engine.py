"""
Advanced Analytics Dashboard Engine for AI Smart Apply
Comprehensive insights, visualizations, and reporting
"""
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
import statistics
import logging

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of metrics tracked"""
    APPLICATIONS_SUBMITTED = "applications_submitted"
    APPLICATIONS_VIEWED = "applications_viewed"
    RESPONSES_RECEIVED = "responses_received"
    INTERVIEWS_SCHEDULED = "interviews_scheduled"
    OFFERS_RECEIVED = "offers_received"
    REJECTIONS = "rejections"
    PENDING = "pending"
    RESPONSE_RATE = "response_rate"
    INTERVIEW_RATE = "interview_rate"
    OFFER_RATE = "offer_rate"
    AVERAGE_RESPONSE_TIME = "average_response_time"
    ATS_SCORE = "ats_score"
    RESUME_MATCH_SCORE = "resume_match_score"


class TimeRange(Enum):
    """Time ranges for analytics"""
    TODAY = "today"
    YESTERDAY = "yesterday"
    THIS_WEEK = "this_week"
    LAST_WEEK = "last_week"
    THIS_MONTH = "this_month"
    LAST_MONTH = "last_month"
    LAST_30_DAYS = "last_30_days"
    LAST_90_DAYS = "last_90_days"
    THIS_YEAR = "this_year"
    ALL_TIME = "all_time"
    CUSTOM = "custom"


@dataclass
class ApplicationEvent:
    """Event tracking for applications"""
    id: str
    application_id: str
    event_type: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'application_id': self.application_id,
            'event_type': self.event_type,
            'timestamp': self.timestamp.isoformat(),
            'metadata': self.metadata
        }


@dataclass
class DailyMetrics:
    """Daily aggregated metrics"""
    date: datetime
    applications_sent: int = 0
    responses: int = 0
    interviews: int = 0
    rejections: int = 0
    offers: int = 0
    avg_ats_score: float = 0.0
    total_time_spent: int = 0  # minutes
    
    def to_dict(self) -> Dict:
        return {
            'date': self.date.isoformat(),
            'applications_sent': self.applications_sent,
            'responses': self.responses,
            'interviews': self.interviews,
            'rejections': self.rejections,
            'offers': self.offers,
            'avg_ats_score': self.avg_ats_score,
            'total_time_spent': self.total_time_spent
        }


class AnalyticsEngine:
    """
    Comprehensive analytics engine for job application tracking
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.events: List[ApplicationEvent] = []
        self.daily_metrics: Dict[str, DailyMetrics] = {}
        self._event_counter = 0
        
        # Load historical data
        self._load_data()
    
    def _generate_event_id(self) -> str:
        """Generate unique event ID"""
        self._event_counter += 1
        return f"evt_{datetime.now().strftime('%Y%m%d%H%M%S')}_{self._event_counter}"
    
    def track_event(
        self,
        application_id: str,
        event_type: str,
        metadata: Dict[str, Any] = None
    ) -> ApplicationEvent:
        """Track an application event"""
        event = ApplicationEvent(
            id=self._generate_event_id(),
            application_id=application_id,
            event_type=event_type,
            timestamp=datetime.now(),
            metadata=metadata or {}
        )
        
        self.events.append(event)
        self._update_daily_metrics(event)
        self._save_data()
        
        return event
    
    def _update_daily_metrics(self, event: ApplicationEvent):
        """Update daily metrics based on event"""
        date_key = event.timestamp.strftime('%Y-%m-%d')
        
        if date_key not in self.daily_metrics:
            self.daily_metrics[date_key] = DailyMetrics(
                date=event.timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
            )
        
        metrics = self.daily_metrics[date_key]
        
        if event.event_type == 'application_submitted':
            metrics.applications_sent += 1
            if 'ats_score' in event.metadata:
                # Update running average
                total = metrics.avg_ats_score * (metrics.applications_sent - 1)
                metrics.avg_ats_score = (total + event.metadata['ats_score']) / metrics.applications_sent
        elif event.event_type == 'response_received':
            metrics.responses += 1
        elif event.event_type == 'interview_scheduled':
            metrics.interviews += 1
        elif event.event_type == 'rejection_received':
            metrics.rejections += 1
        elif event.event_type == 'offer_received':
            metrics.offers += 1
    
    def get_time_range_dates(self, time_range: TimeRange, custom_start: datetime = None, custom_end: datetime = None) -> Tuple[datetime, datetime]:
        """Get start and end dates for a time range"""
        now = datetime.now()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        ranges = {
            TimeRange.TODAY: (today, now),
            TimeRange.YESTERDAY: (today - timedelta(days=1), today),
            TimeRange.THIS_WEEK: (today - timedelta(days=today.weekday()), now),
            TimeRange.LAST_WEEK: (
                today - timedelta(days=today.weekday() + 7),
                today - timedelta(days=today.weekday())
            ),
            TimeRange.THIS_MONTH: (today.replace(day=1), now),
            TimeRange.LAST_30_DAYS: (today - timedelta(days=30), now),
            TimeRange.LAST_90_DAYS: (today - timedelta(days=90), now),
            TimeRange.THIS_YEAR: (today.replace(month=1, day=1), now),
            TimeRange.ALL_TIME: (datetime.min, now),
            TimeRange.CUSTOM: (custom_start or today - timedelta(days=30), custom_end or now)
        }
        
        return ranges.get(time_range, (today - timedelta(days=30), now))
    
    def get_summary_stats(self, time_range: TimeRange = TimeRange.LAST_30_DAYS) -> Dict[str, Any]:
        """Get summary statistics for a time range"""
        start_date, end_date = self.get_time_range_dates(time_range)
        
        # Filter events by time range
        filtered_events = [
            e for e in self.events
            if start_date <= e.timestamp <= end_date
        ]
        
        # Count by event type
        event_counts = defaultdict(int)
        for event in filtered_events:
            event_counts[event.event_type] += 1
        
        applications = event_counts.get('application_submitted', 0)
        responses = event_counts.get('response_received', 0)
        interviews = event_counts.get('interview_scheduled', 0)
        offers = event_counts.get('offer_received', 0)
        rejections = event_counts.get('rejection_received', 0)
        
        return {
            'time_range': time_range.value,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'total_applications': applications,
            'total_responses': responses,
            'total_interviews': interviews,
            'total_offers': offers,
            'total_rejections': rejections,
            'pending': applications - responses - rejections,
            'response_rate': (responses / applications * 100) if applications > 0 else 0,
            'interview_rate': (interviews / applications * 100) if applications > 0 else 0,
            'offer_rate': (offers / interviews * 100) if interviews > 0 else 0,
            'rejection_rate': (rejections / applications * 100) if applications > 0 else 0,
        }
    
    def get_trend_data(
        self,
        metric: MetricType,
        time_range: TimeRange = TimeRange.LAST_30_DAYS,
        granularity: str = 'daily'
    ) -> List[Dict[str, Any]]:
        """Get trend data for a specific metric"""
        start_date, end_date = self.get_time_range_dates(time_range)
        
        # Generate date range
        dates = []
        current = start_date
        while current <= end_date:
            dates.append(current)
            if granularity == 'hourly':
                current += timedelta(hours=1)
            elif granularity == 'weekly':
                current += timedelta(weeks=1)
            else:  # daily
                current += timedelta(days=1)
        
        # Aggregate data by date
        trend_data = []
        for date in dates:
            date_key = date.strftime('%Y-%m-%d')
            metrics = self.daily_metrics.get(date_key, DailyMetrics(date=date))
            
            value = 0
            if metric == MetricType.APPLICATIONS_SUBMITTED:
                value = metrics.applications_sent
            elif metric == MetricType.RESPONSES_RECEIVED:
                value = metrics.responses
            elif metric == MetricType.INTERVIEWS_SCHEDULED:
                value = metrics.interviews
            elif metric == MetricType.OFFERS_RECEIVED:
                value = metrics.offers
            elif metric == MetricType.REJECTIONS:
                value = metrics.rejections
            elif metric == MetricType.ATS_SCORE:
                value = metrics.avg_ats_score
            
            trend_data.append({
                'date': date.isoformat(),
                'value': value
            })
        
        return trend_data
    
    def get_application_funnel(self, time_range: TimeRange = TimeRange.LAST_30_DAYS) -> Dict[str, Any]:
        """Get application funnel analysis"""
        stats = self.get_summary_stats(time_range)
        
        applications = stats['total_applications']
        responses = stats['total_responses']
        interviews = stats['total_interviews']
        offers = stats['total_offers']
        
        return {
            'stages': [
                {
                    'name': 'Applications',
                    'count': applications,
                    'percentage': 100
                },
                {
                    'name': 'Responses',
                    'count': responses,
                    'percentage': (responses / applications * 100) if applications > 0 else 0
                },
                {
                    'name': 'Interviews',
                    'count': interviews,
                    'percentage': (interviews / applications * 100) if applications > 0 else 0
                },
                {
                    'name': 'Offers',
                    'count': offers,
                    'percentage': (offers / applications * 100) if applications > 0 else 0
                }
            ],
            'conversion_rates': {
                'application_to_response': (responses / applications * 100) if applications > 0 else 0,
                'response_to_interview': (interviews / responses * 100) if responses > 0 else 0,
                'interview_to_offer': (offers / interviews * 100) if interviews > 0 else 0,
                'overall': (offers / applications * 100) if applications > 0 else 0
            }
        }
    
    def get_company_breakdown(self, time_range: TimeRange = TimeRange.LAST_30_DAYS) -> List[Dict[str, Any]]:
        """Get breakdown by company"""
        start_date, end_date = self.get_time_range_dates(time_range)
        
        company_stats = defaultdict(lambda: {
            'applications': 0,
            'responses': 0,
            'interviews': 0,
            'offers': 0,
            'rejections': 0
        })
        
        for event in self.events:
            if not (start_date <= event.timestamp <= end_date):
                continue
            
            company = event.metadata.get('company', 'Unknown')
            
            if event.event_type == 'application_submitted':
                company_stats[company]['applications'] += 1
            elif event.event_type == 'response_received':
                company_stats[company]['responses'] += 1
            elif event.event_type == 'interview_scheduled':
                company_stats[company]['interviews'] += 1
            elif event.event_type == 'offer_received':
                company_stats[company]['offers'] += 1
            elif event.event_type == 'rejection_received':
                company_stats[company]['rejections'] += 1
        
        result = []
        for company, stats in company_stats.items():
            result.append({
                'company': company,
                **stats,
                'response_rate': (stats['responses'] / stats['applications'] * 100) if stats['applications'] > 0 else 0
            })
        
        # Sort by applications count
        result.sort(key=lambda x: x['applications'], reverse=True)
        
        return result
    
    def get_job_type_breakdown(self, time_range: TimeRange = TimeRange.LAST_30_DAYS) -> List[Dict[str, Any]]:
        """Get breakdown by job type/role"""
        start_date, end_date = self.get_time_range_dates(time_range)
        
        job_stats = defaultdict(lambda: {
            'applications': 0,
            'responses': 0,
            'interviews': 0,
            'avg_ats_score': 0,
            'scores': []
        })
        
        for event in self.events:
            if not (start_date <= event.timestamp <= end_date):
                continue
            
            job_title = event.metadata.get('job_title', 'Unknown')
            
            if event.event_type == 'application_submitted':
                job_stats[job_title]['applications'] += 1
                if 'ats_score' in event.metadata:
                    job_stats[job_title]['scores'].append(event.metadata['ats_score'])
            elif event.event_type == 'response_received':
                job_stats[job_title]['responses'] += 1
            elif event.event_type == 'interview_scheduled':
                job_stats[job_title]['interviews'] += 1
        
        result = []
        for job_title, stats in job_stats.items():
            avg_score = statistics.mean(stats['scores']) if stats['scores'] else 0
            result.append({
                'job_title': job_title,
                'applications': stats['applications'],
                'responses': stats['responses'],
                'interviews': stats['interviews'],
                'avg_ats_score': round(avg_score, 1),
                'response_rate': (stats['responses'] / stats['applications'] * 100) if stats['applications'] > 0 else 0
            })
        
        result.sort(key=lambda x: x['applications'], reverse=True)
        
        return result
    
    def get_platform_breakdown(self, time_range: TimeRange = TimeRange.LAST_30_DAYS) -> List[Dict[str, Any]]:
        """Get breakdown by application platform"""
        start_date, end_date = self.get_time_range_dates(time_range)
        
        platform_stats = defaultdict(lambda: {
            'applications': 0,
            'responses': 0,
            'interviews': 0,
            'offers': 0
        })
        
        for event in self.events:
            if not (start_date <= event.timestamp <= end_date):
                continue
            
            platform = event.metadata.get('platform', 'Direct')
            
            if event.event_type == 'application_submitted':
                platform_stats[platform]['applications'] += 1
            elif event.event_type == 'response_received':
                platform_stats[platform]['responses'] += 1
            elif event.event_type == 'interview_scheduled':
                platform_stats[platform]['interviews'] += 1
            elif event.event_type == 'offer_received':
                platform_stats[platform]['offers'] += 1
        
        result = []
        for platform, stats in platform_stats.items():
            result.append({
                'platform': platform,
                **stats,
                'response_rate': (stats['responses'] / stats['applications'] * 100) if stats['applications'] > 0 else 0,
                'interview_rate': (stats['interviews'] / stats['applications'] * 100) if stats['applications'] > 0 else 0
            })
        
        result.sort(key=lambda x: x['applications'], reverse=True)
        
        return result
    
    def get_weekly_comparison(self) -> Dict[str, Any]:
        """Compare this week vs last week"""
        this_week = self.get_summary_stats(TimeRange.THIS_WEEK)
        last_week = self.get_summary_stats(TimeRange.LAST_WEEK)
        
        def calc_change(current, previous):
            if previous == 0:
                return 100 if current > 0 else 0
            return ((current - previous) / previous) * 100
        
        return {
            'this_week': this_week,
            'last_week': last_week,
            'changes': {
                'applications': calc_change(this_week['total_applications'], last_week['total_applications']),
                'responses': calc_change(this_week['total_responses'], last_week['total_responses']),
                'interviews': calc_change(this_week['total_interviews'], last_week['total_interviews']),
                'response_rate': this_week['response_rate'] - last_week['response_rate']
            }
        }
    
    def get_response_time_analysis(self, time_range: TimeRange = TimeRange.LAST_30_DAYS) -> Dict[str, Any]:
        """Analyze response times"""
        start_date, end_date = self.get_time_range_dates(time_range)
        
        # Group events by application
        application_events = defaultdict(list)
        for event in self.events:
            if start_date <= event.timestamp <= end_date:
                application_events[event.application_id].append(event)
        
        response_times = []
        
        for app_id, events in application_events.items():
            events.sort(key=lambda e: e.timestamp)
            
            submission_time = None
            for event in events:
                if event.event_type == 'application_submitted':
                    submission_time = event.timestamp
                elif event.event_type == 'response_received' and submission_time:
                    days = (event.timestamp - submission_time).days
                    response_times.append(days)
                    break
        
        if not response_times:
            return {
                'average_days': 0,
                'median_days': 0,
                'min_days': 0,
                'max_days': 0,
                'distribution': []
            }
        
        # Create distribution
        distribution = defaultdict(int)
        for days in response_times:
            bucket = min(days // 7, 4)  # 0-7, 7-14, 14-21, 21-28, 28+
            distribution[bucket] += 1
        
        return {
            'average_days': round(statistics.mean(response_times), 1),
            'median_days': round(statistics.median(response_times), 1),
            'min_days': min(response_times),
            'max_days': max(response_times),
            'distribution': [
                {'range': '0-7 days', 'count': distribution[0]},
                {'range': '7-14 days', 'count': distribution[1]},
                {'range': '14-21 days', 'count': distribution[2]},
                {'range': '21-28 days', 'count': distribution[3]},
                {'range': '28+ days', 'count': distribution[4]},
            ]
        }
    
    def get_ats_score_analysis(self, time_range: TimeRange = TimeRange.LAST_30_DAYS) -> Dict[str, Any]:
        """Analyze ATS scores"""
        start_date, end_date = self.get_time_range_dates(time_range)
        
        scores = []
        scores_with_response = []
        scores_without_response = []
        
        # Group events by application
        application_events = defaultdict(list)
        for event in self.events:
            if start_date <= event.timestamp <= end_date:
                application_events[event.application_id].append(event)
        
        for app_id, events in application_events.items():
            ats_score = None
            got_response = False
            
            for event in events:
                if event.event_type == 'application_submitted' and 'ats_score' in event.metadata:
                    ats_score = event.metadata['ats_score']
                    scores.append(ats_score)
                elif event.event_type == 'response_received':
                    got_response = True
            
            if ats_score is not None:
                if got_response:
                    scores_with_response.append(ats_score)
                else:
                    scores_without_response.append(ats_score)
        
        if not scores:
            return {
                'average_score': 0,
                'median_score': 0,
                'score_distribution': [],
                'correlation_with_response': {}
            }
        
        # Create score distribution
        distribution = defaultdict(int)
        for score in scores:
            bucket = int(score // 10) * 10
            distribution[bucket] += 1
        
        return {
            'average_score': round(statistics.mean(scores), 1),
            'median_score': round(statistics.median(scores), 1),
            'min_score': min(scores),
            'max_score': max(scores),
            'score_distribution': [
                {'range': f'{i}-{i+9}%', 'count': distribution.get(i, 0)}
                for i in range(0, 100, 10)
            ],
            'correlation_with_response': {
                'avg_score_with_response': round(statistics.mean(scores_with_response), 1) if scores_with_response else 0,
                'avg_score_without_response': round(statistics.mean(scores_without_response), 1) if scores_without_response else 0,
                'response_count': len(scores_with_response),
                'no_response_count': len(scores_without_response)
            }
        }
    
    def get_dashboard_data(self, time_range: TimeRange = TimeRange.LAST_30_DAYS) -> Dict[str, Any]:
        """Get all dashboard data in one call"""
        return {
            'summary': self.get_summary_stats(time_range),
            'funnel': self.get_application_funnel(time_range),
            'trends': {
                'applications': self.get_trend_data(MetricType.APPLICATIONS_SUBMITTED, time_range),
                'responses': self.get_trend_data(MetricType.RESPONSES_RECEIVED, time_range),
                'interviews': self.get_trend_data(MetricType.INTERVIEWS_SCHEDULED, time_range),
            },
            'breakdowns': {
                'by_company': self.get_company_breakdown(time_range)[:10],
                'by_job_type': self.get_job_type_breakdown(time_range)[:10],
                'by_platform': self.get_platform_breakdown(time_range),
            },
            'weekly_comparison': self.get_weekly_comparison(),
            'response_time': self.get_response_time_analysis(time_range),
            'ats_analysis': self.get_ats_score_analysis(time_range),
            'generated_at': datetime.now().isoformat()
        }
    
    def generate_report(
        self,
        time_range: TimeRange = TimeRange.LAST_30_DAYS,
        format: str = 'json'
    ) -> str:
        """Generate a comprehensive report"""
        data = self.get_dashboard_data(time_range)
        
        if format == 'json':
            return json.dumps(data, indent=2)
        elif format == 'markdown':
            return self._generate_markdown_report(data)
        elif format == 'html':
            return self._generate_html_report(data)
        else:
            return json.dumps(data, indent=2)
    
    def _generate_markdown_report(self, data: Dict[str, Any]) -> str:
        """Generate markdown format report"""
        summary = data['summary']
        funnel = data['funnel']
        
        report = f"""# Job Application Report
Generated: {data['generated_at']}

## Summary ({summary['time_range']})

| Metric | Value |
|--------|-------|
| Total Applications | {summary['total_applications']} |
| Responses | {summary['total_responses']} |
| Interviews | {summary['total_interviews']} |
| Offers | {summary['total_offers']} |
| Response Rate | {summary['response_rate']:.1f}% |
| Interview Rate | {summary['interview_rate']:.1f}% |

## Application Funnel

"""
        for stage in funnel['stages']:
            report += f"- **{stage['name']}**: {stage['count']} ({stage['percentage']:.1f}%)\n"
        
        report += f"""
## Conversion Rates

- Application → Response: {funnel['conversion_rates']['application_to_response']:.1f}%
- Response → Interview: {funnel['conversion_rates']['response_to_interview']:.1f}%
- Interview → Offer: {funnel['conversion_rates']['interview_to_offer']:.1f}%
- Overall: {funnel['conversion_rates']['overall']:.1f}%

## Top Companies Applied To

| Company | Applications | Responses | Response Rate |
|---------|-------------|-----------|---------------|
"""
        for company in data['breakdowns']['by_company'][:5]:
            report += f"| {company['company']} | {company['applications']} | {company['responses']} | {company['response_rate']:.1f}% |\n"
        
        return report
    
    def _generate_html_report(self, data: Dict[str, Any]) -> str:
        """Generate HTML format report"""
        summary = data['summary']
        
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Job Application Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 900px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }}
        .stat-card {{ background: linear-gradient(135deg, #007bff, #0056b3); color: white; padding: 20px; border-radius: 10px; text-align: center; }}
        .stat-value {{ font-size: 36px; font-weight: bold; }}
        .stat-label {{ font-size: 14px; opacity: 0.9; margin-top: 5px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #f8f9fa; font-weight: 600; }}
        .success {{ color: #28a745; }}
        .warning {{ color: #ffc107; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Job Application Report</h1>
        <p>Generated: {data['generated_at']}</p>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value">{summary['total_applications']}</div>
                <div class="stat-label">Applications Sent</div>
            </div>
            <div class="stat-card" style="background: linear-gradient(135deg, #28a745, #1e7e34);">
                <div class="stat-value">{summary['total_responses']}</div>
                <div class="stat-label">Responses</div>
            </div>
            <div class="stat-card" style="background: linear-gradient(135deg, #17a2b8, #117a8b);">
                <div class="stat-value">{summary['total_interviews']}</div>
                <div class="stat-label">Interviews</div>
            </div>
            <div class="stat-card" style="background: linear-gradient(135deg, #ffc107, #e0a800);">
                <div class="stat-value">{summary['total_offers']}</div>
                <div class="stat-label">Offers</div>
            </div>
        </div>
        
        <h2>📈 Key Metrics</h2>
        <table>
            <tr><th>Metric</th><th>Value</th></tr>
            <tr><td>Response Rate</td><td>{summary['response_rate']:.1f}%</td></tr>
            <tr><td>Interview Rate</td><td>{summary['interview_rate']:.1f}%</td></tr>
            <tr><td>Offer Rate</td><td>{summary['offer_rate']:.1f}%</td></tr>
            <tr><td>Pending Applications</td><td>{summary['pending']}</td></tr>
        </table>
        
        <h2>🏢 Top Companies</h2>
        <table>
            <tr><th>Company</th><th>Applications</th><th>Responses</th><th>Response Rate</th></tr>
"""
        
        for company in data['breakdowns']['by_company'][:10]:
            html += f"<tr><td>{company['company']}</td><td>{company['applications']}</td><td>{company['responses']}</td><td>{company['response_rate']:.1f}%</td></tr>\n"
        
        html += """
        </table>
    </div>
</body>
</html>"""
        
        return html
    
    def _load_data(self):
        """Load saved analytics data"""
        data_file = self._get_storage_path()
        
        if os.path.exists(data_file):
            try:
                with open(data_file, 'r') as f:
                    data = json.load(f)
                
                for item in data.get('events', []):
                    event = ApplicationEvent(
                        id=item['id'],
                        application_id=item['application_id'],
                        event_type=item['event_type'],
                        timestamp=datetime.fromisoformat(item['timestamp']),
                        metadata=item.get('metadata', {})
                    )
                    self.events.append(event)
                
                for date_key, metrics in data.get('daily_metrics', {}).items():
                    self.daily_metrics[date_key] = DailyMetrics(
                        date=datetime.fromisoformat(metrics['date']),
                        applications_sent=metrics.get('applications_sent', 0),
                        responses=metrics.get('responses', 0),
                        interviews=metrics.get('interviews', 0),
                        rejections=metrics.get('rejections', 0),
                        offers=metrics.get('offers', 0),
                        avg_ats_score=metrics.get('avg_ats_score', 0),
                        total_time_spent=metrics.get('total_time_spent', 0)
                    )
                
                self._event_counter = data.get('counter', 0)
                
            except Exception as e:
                logger.error(f"Failed to load analytics data: {e}")
    
    def _save_data(self):
        """Save analytics data"""
        data_file = self._get_storage_path()
        
        # Keep only last 10000 events
        if len(self.events) > 10000:
            self.events = self.events[-10000:]
        
        try:
            data = {
                'events': [e.to_dict() for e in self.events],
                'daily_metrics': {k: v.to_dict() for k, v in self.daily_metrics.items()},
                'counter': self._event_counter
            }
            
            os.makedirs(os.path.dirname(data_file), exist_ok=True)
            
            with open(data_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save analytics data: {e}")
    
    def _get_storage_path(self) -> str:
        """Get analytics storage path"""
        base_path = self.config.get('storage_path', os.path.expanduser('~/.aismartapply'))
        return os.path.join(base_path, 'analytics_data.json')


# Singleton instance
_analytics_engine: Optional[AnalyticsEngine] = None


def get_analytics_engine(config: Dict[str, Any] = None) -> AnalyticsEngine:
    """Get or create analytics engine singleton"""
    global _analytics_engine
    if _analytics_engine is None:
        _analytics_engine = AnalyticsEngine(config)
    return _analytics_engine
