"""
Main Application Entry Point for AI Smart Apply
Combines all systems into a unified application
"""
import os

import argparse
import logging
from datetime import datetime
from typing import Dict, Any, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.expanduser('~/.aismartapply/app.log'))
    ]
)
logger = logging.getLogger(__name__)


class AISmartApply:
    """
    Main AI Smart Apply Application
    Unified interface for all features
    """
    
    VERSION = "1.0.0"
    APP_NAME = "AI Smart Apply"
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self._initialized = False
        
        # Service references
        self._learning_system = None
        self._notification_manager = None
        self._scheduler = None
        self._analytics_engine = None
        self._interview_prep = None
        self._company_research = None
        self._config_sync = None
        self._profile_manager = None
        
        # AI client
        self._ai_client = None
        
        # Ensure data directory exists
        self._ensure_data_dir()
    
    def _ensure_data_dir(self):
        """Ensure application data directory exists"""
        data_dir = os.path.expanduser('~/.aismartapply')
        os.makedirs(data_dir, exist_ok=True)
        
        # Create subdirectories
        for subdir in ['config', 'resumes', 'logs', 'cache']:
            os.makedirs(os.path.join(data_dir, subdir), exist_ok=True)
    
    def initialize(self, api_key: Optional[str] = None):
        """Initialize all services"""
        logger.info(f"Initializing {self.APP_NAME} v{self.VERSION}")
        
        # Setup AI client if API key provided
        if api_key:
            self._setup_ai_client(api_key)
        elif os.environ.get('OPENAI_API_KEY'):
            self._setup_ai_client(os.environ['OPENAI_API_KEY'])
        
        # Initialize config sync first
        self._init_config_sync()
        
        # Initialize other services
        self._init_learning_system()
        self._init_notifications()
        self._init_scheduler()
        self._init_analytics()
        self._init_interview_prep()
        self._init_company_research()
        
        self._initialized = True
        logger.info("All services initialized successfully")
    
    def _setup_ai_client(self, api_key: str):
        """Setup OpenAI client"""
        try:
            import openai
            self._ai_client = openai.OpenAI(api_key=api_key)
            logger.info("AI client initialized")
        except ImportError:
            logger.warning("OpenAI library not installed")
        except Exception as e:
            logger.error(f"Failed to initialize AI client: {e}")
    
    def _init_config_sync(self):
        """Initialize configuration sync service"""
        try:
            from backend.apps.config.config_sync import get_config_sync, get_profile_manager
            self._config_sync = get_config_sync()
            self._profile_manager = get_profile_manager()
            logger.info("Config sync service initialized")
        except ImportError as e:
            logger.warning(f"Config sync not available: {e}")
    
    def _init_learning_system(self):
        """Initialize self-learning system"""
        try:
            from backend.apps.learning.self_learning import SelfLearningSystem
            self._learning_system = SelfLearningSystem(
                config=self.config,
                profile_data=self.get_profile() if self._profile_manager else None
            )
            logger.info("Self-learning system initialized")
        except ImportError as e:
            logger.warning(f"Learning system not available: {e}")
    
    def _init_notifications(self):
        """Initialize notification system"""
        try:
            from backend.apps.notifications.notification_system import (
                get_notification_manager, get_notification_scheduler
            )
            self._notification_manager = get_notification_manager(self.config)
            notification_scheduler = get_notification_scheduler()
            notification_scheduler.start()
            logger.info("Notification system initialized")
        except ImportError as e:
            logger.warning(f"Notification system not available: {e}")
    
    def _init_scheduler(self):
        """Initialize job scheduler"""
        try:
            from backend.apps.automation.scheduler import get_scheduler
            self._scheduler = get_scheduler(self.config)
            self._scheduler.start()
            logger.info("Scheduler initialized")
        except ImportError as e:
            logger.warning(f"Scheduler not available: {e}")
    
    def _init_analytics(self):
        """Initialize analytics engine"""
        try:
            from backend.apps.analytics.analytics_engine import get_analytics_engine
            self._analytics_engine = get_analytics_engine(self.config)
            logger.info("Analytics engine initialized")
        except ImportError as e:
            logger.warning(f"Analytics engine not available: {e}")
    
    def _init_interview_prep(self):
        """Initialize interview prep system"""
        try:
            from backend.apps.interviews.interview_prep import get_interview_prep
            self._interview_prep = get_interview_prep(self.config, self._ai_client)
            logger.info("Interview prep system initialized")
        except ImportError as e:
            logger.warning(f"Interview prep not available: {e}")
    
    def _init_company_research(self):
        """Initialize company research system"""
        try:
            from backend.apps.companies.company_research import get_company_research
            self._company_research = get_company_research(self.config, self._ai_client)
            logger.info("Company research system initialized")
        except ImportError as e:
            logger.warning(f"Company research not available: {e}")
    
    # ============ Profile Management ============
    
    def get_profile(self) -> Dict[str, Any]:
        """Get user profile"""
        if self._profile_manager:
            return self._profile_manager.get_profile()
        return {}
    
    def update_profile(self, updates: Dict[str, Any]):
        """Update user profile"""
        if self._profile_manager:
            self._profile_manager.update_profile(updates)
    
    # ============ Form Filling (Self-Learning) ============
    
    def suggest_answer(self, question: str, field_type: str = "text") -> Dict[str, Any]:
        """Suggest an answer for a form question"""
        if not self._learning_system:
            return {'answer': '', 'confidence': 0, 'source': 'none'}
        
        return self._learning_system.suggest_answer(question, field_type)
    
    def learn_answer(self, question: str, answer: str, source: str = "user"):
        """Learn a new answer for a question"""
        if self._learning_system:
            self._learning_system.learn_answer(question, answer, source)
    
    def bulk_learn(self, qa_pairs: Dict[str, str]):
        """Bulk learn multiple question-answer pairs"""
        if self._learning_system:
            self._learning_system.bulk_learn_from_session(qa_pairs)
    
    # ============ Job Applications ============
    
    def track_application(
        self,
        company: str,
        job_title: str,
        platform: str = "direct",
        ats_score: Optional[float] = None
    ):
        """Track a job application"""
        if self._analytics_engine:
            self._analytics_engine.track_event(
                application_id=f"app_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                event_type='application_submitted',
                metadata={
                    'company': company,
                    'job_title': job_title,
                    'platform': platform,
                    'ats_score': ats_score
                }
            )
        
        # Send notification
        if self._notification_manager:
            from backend.apps.notifications.notification_system import NotificationType
            self._notification_manager.create_notification(
                NotificationType.APPLICATION_SUBMITTED,
                {'company': company, 'job_title': job_title}
            )
    
    def track_response(self, company: str, job_title: str, response_type: str):
        """Track a response to an application"""
        if self._analytics_engine:
            event_type = 'response_received'
            if response_type == 'interview':
                event_type = 'interview_scheduled'
            elif response_type == 'rejection':
                event_type = 'rejection_received'
            elif response_type == 'offer':
                event_type = 'offer_received'
            
            self._analytics_engine.track_event(
                application_id=f"app_{company.lower().replace(' ', '_')}",
                event_type=event_type,
                metadata={'company': company, 'job_title': job_title}
            )
    
    # ============ Analytics ============
    
    def get_dashboard_stats(self, time_range: str = "last_30_days") -> Dict[str, Any]:
        """Get dashboard statistics"""
        if not self._analytics_engine:
            return {}
        
        from backend.apps.analytics.analytics_engine import TimeRange
        tr = TimeRange(time_range) if hasattr(TimeRange, time_range.upper()) else TimeRange.LAST_30_DAYS
        
        return self._analytics_engine.get_dashboard_data(tr)
    
    def generate_report(self, format: str = "markdown") -> str:
        """Generate analytics report"""
        if not self._analytics_engine:
            return "Analytics not available"
        
        return self._analytics_engine.generate_report(format=format)
    
    # ============ Interview Preparation ============
    
    def start_interview_practice(
        self,
        company: str,
        job_title: str,
        job_description: str = ""
    ) -> Dict[str, Any]:
        """Start an interview practice session"""
        if not self._interview_prep:
            return {'error': 'Interview prep not available'}
        
        session = self._interview_prep.create_practice_session(
            job_title=job_title,
            company=company,
            job_description=job_description
        )
        
        return session.to_dict()
    
    def submit_practice_answer(
        self,
        session_id: str,
        question_id: str,
        answer: str
    ) -> Dict[str, Any]:
        """Submit an answer for evaluation"""
        if not self._interview_prep:
            return {'error': 'Interview prep not available'}
        
        return self._interview_prep.submit_response(session_id, question_id, answer)
    
    def get_interview_progress(self) -> Dict[str, Any]:
        """Get interview practice progress"""
        if not self._interview_prep:
            return {}
        
        return self._interview_prep.get_progress_stats()
    
    # ============ Company Research ============
    
    def research_company(self, company_name: str) -> Dict[str, Any]:
        """Research a company"""
        if not self._company_research:
            return {}
        
        profile = self._company_research.research_company(company_name)
        return profile.to_dict()
    
    def get_company_insights(
        self,
        company_name: str,
        job_title: str = ""
    ) -> Dict[str, Any]:
        """Get insights for a company"""
        if not self._company_research:
            return {}
        
        insight = self._company_research.generate_insights(
            company_name=company_name,
            job_title=job_title,
            user_profile=self.get_profile()
        )
        return insight.to_dict()
    
    # ============ Scheduling ============
    
    def schedule_job_search(
        self,
        keywords: list,
        locations: list,
        frequency: str = "daily",
        run_at: str = "09:00"
    ):
        """Schedule automated job searching"""
        if not self._scheduler:
            return {'error': 'Scheduler not available'}
        
        from backend.apps.automation.scheduler import (
            JobSearchConfig, ScheduleFrequency
        )
        
        config = JobSearchConfig(keywords=keywords, locations=locations)
        freq = ScheduleFrequency(frequency)
        
        task = self._scheduler.create_job_search_schedule(
            name=f"Job Search: {', '.join(keywords[:2])}",
            search_config=config,
            frequency=freq,
            run_at=run_at
        )
        
        return task.to_dict()
    
    def get_scheduled_tasks(self) -> list:
        """Get all scheduled tasks"""
        if not self._scheduler:
            return []
        
        return [t.to_dict() for t in self._scheduler.get_all_tasks()]
    
    # ============ Notifications ============
    
    def get_notifications(self, unread_only: bool = False) -> list:
        """Get notifications"""
        if not self._notification_manager:
            return []
        
        if unread_only:
            notifications = self._notification_manager.get_unread_notifications()
        else:
            notifications = self._notification_manager.get_notifications()
        
        return [n.to_dict() for n in notifications]
    
    def mark_notification_read(self, notification_id: str):
        """Mark notification as read"""
        if self._notification_manager:
            self._notification_manager.mark_as_read(notification_id)
    
    # ============ System ============
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get system status"""
        return {
            'app_name': self.APP_NAME,
            'version': self.VERSION,
            'initialized': self._initialized,
            'services': {
                'config_sync': self._config_sync is not None,
                'learning_system': self._learning_system is not None,
                'notifications': self._notification_manager is not None,
                'scheduler': self._scheduler is not None,
                'analytics': self._analytics_engine is not None,
                'interview_prep': self._interview_prep is not None,
                'company_research': self._company_research is not None,
                'ai_client': self._ai_client is not None,
            },
            'config_status': self._config_sync.get_config_status() if self._config_sync else {},
            'timestamp': datetime.now().isoformat()
        }
    
    def shutdown(self):
        """Shutdown all services"""
        logger.info("Shutting down AI Smart Apply...")
        
        if self._scheduler:
            self._scheduler.stop()
        
        if self._config_sync:
            self._config_sync.stop_watching()
        
        logger.info("Shutdown complete")


# Global application instance
_app: Optional[AISmartApply] = None


def get_app() -> AISmartApply:
    """Get or create application singleton"""
    global _app
    if _app is None:
        _app = AISmartApply()
    return _app


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description=f"{AISmartApply.APP_NAME} - AI-Powered Job Application Assistant")
    parser.add_argument('--api-key', help='OpenAI API key')
    parser.add_argument('--config-dir', help='Configuration directory path')
    parser.add_argument('--status', action='store_true', help='Show system status')
    parser.add_argument('--version', action='store_true', help='Show version')
    parser.add_argument('--server', action='store_true', help='Start the web server')
    parser.add_argument('--port', type=int, default=8000, help='Server port')
    
    args = parser.parse_args()
    
    if args.version:
        print(f"{AISmartApply.APP_NAME} v{AISmartApply.VERSION}")
        return
    
    # Create and initialize app
    app = get_app()
    app.initialize(api_key=args.api_key)
    
    if args.status:
        import json
        status = app.get_system_status()
        print(json.dumps(status, indent=2))
        return
    
    if args.server:
        # Start Django server
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
        try:
            from django.core.management import execute_from_command_line
            execute_from_command_line(['manage.py', 'runserver', f'0.0.0.0:{args.port}'])
        except ImportError:
            logger.error("Django not installed. Install with: pip install django")
    else:
        # Interactive mode
        print(f"\n{'='*50}")
        print(f"  {AISmartApply.APP_NAME} v{AISmartApply.VERSION}")
        print(f"{'='*50}")
        print("\nSystem Status:")
        status = app.get_system_status()
        for service, available in status['services'].items():
            icon = "✓" if available else "✗"
            print(f"  {icon} {service}")
        print("\nUse --server to start the web server")
        print("Use --status to see full system status")


if __name__ == "__main__":
    main()
