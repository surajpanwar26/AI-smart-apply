"""
Advanced Job Scheduling System for AI Smart Apply
Automated job searching, application scheduling, and batch processing
"""
import os
import json
import threading
import schedule
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
import logging
from queue import Queue, PriorityQueue
import asyncio

logger = logging.getLogger(__name__)


class ScheduleType(Enum):
    """Types of scheduled tasks"""
    JOB_SEARCH = "job_search"
    APPLICATION_BATCH = "application_batch"
    FOLLOW_UP = "follow_up"
    REPORT_GENERATION = "report_generation"
    RESUME_OPTIMIZATION = "resume_optimization"
    STATUS_CHECK = "status_check"
    CLEANUP = "cleanup"
    SYNC = "sync"


class ScheduleFrequency(Enum):
    """Frequency of scheduled tasks"""
    ONCE = "once"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"


@dataclass
class ScheduledTask:
    """Represents a scheduled task"""
    id: str
    name: str
    task_type: ScheduleType
    frequency: ScheduleFrequency
    config: Dict[str, Any]
    next_run: datetime
    last_run: Optional[datetime] = None
    is_active: bool = True
    run_count: int = 0
    error_count: int = 0
    last_error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'task_type': self.task_type.value,
            'frequency': self.frequency.value,
            'config': self.config,
            'next_run': self.next_run.isoformat(),
            'last_run': self.last_run.isoformat() if self.last_run else None,
            'is_active': self.is_active,
            'run_count': self.run_count,
            'error_count': self.error_count,
            'last_error': self.last_error,
            'created_at': self.created_at.isoformat(),
        }


class JobSearchConfig:
    """Configuration for automated job searching"""
    
    def __init__(
        self,
        keywords: List[str],
        locations: List[str],
        job_types: List[str] = None,
        experience_levels: List[str] = None,
        salary_min: int = None,
        salary_max: int = None,
        remote_only: bool = False,
        companies_blacklist: List[str] = None,
        companies_whitelist: List[str] = None,
        max_results_per_search: int = 50,
        platforms: List[str] = None
    ):
        self.keywords = keywords
        self.locations = locations
        self.job_types = job_types or ['full-time']
        self.experience_levels = experience_levels or ['entry', 'mid', 'senior']
        self.salary_min = salary_min
        self.salary_max = salary_max
        self.remote_only = remote_only
        self.companies_blacklist = companies_blacklist or []
        self.companies_whitelist = companies_whitelist or []
        self.max_results_per_search = max_results_per_search
        self.platforms = platforms or ['linkedin', 'indeed', 'glassdoor']
    
    def to_dict(self) -> Dict:
        return {
            'keywords': self.keywords,
            'locations': self.locations,
            'job_types': self.job_types,
            'experience_levels': self.experience_levels,
            'salary_min': self.salary_min,
            'salary_max': self.salary_max,
            'remote_only': self.remote_only,
            'companies_blacklist': self.companies_blacklist,
            'companies_whitelist': self.companies_whitelist,
            'max_results_per_search': self.max_results_per_search,
            'platforms': self.platforms,
        }


class ApplicationBatchConfig:
    """Configuration for batch application processing"""
    
    def __init__(
        self,
        max_applications_per_batch: int = 10,
        min_match_score: float = 70.0,
        auto_apply_threshold: float = 85.0,
        require_review_threshold: float = 70.0,
        delay_between_applications: int = 30,  # seconds
        max_daily_applications: int = 50,
        preferred_application_hours: tuple = (9, 17),  # 9 AM to 5 PM
        skip_easy_apply: bool = False,
        include_cover_letter: bool = True,
        customize_resume: bool = True
    ):
        self.max_applications_per_batch = max_applications_per_batch
        self.min_match_score = min_match_score
        self.auto_apply_threshold = auto_apply_threshold
        self.require_review_threshold = require_review_threshold
        self.delay_between_applications = delay_between_applications
        self.max_daily_applications = max_daily_applications
        self.preferred_application_hours = preferred_application_hours
        self.skip_easy_apply = skip_easy_apply
        self.include_cover_letter = include_cover_letter
        self.customize_resume = customize_resume
    
    def to_dict(self) -> Dict:
        return vars(self)


class SchedulerManager:
    """
    Advanced job scheduling and automation manager
    Handles automated job searches, application batching, and more
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.tasks: Dict[str, ScheduledTask] = {}
        self.task_handlers: Dict[ScheduleType, Callable] = {}
        self.task_queue: PriorityQueue = PriorityQueue()
        self._running = False
        self._scheduler_thread: Optional[threading.Thread] = None
        self._worker_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._task_counter = 0
        
        # Initialize handlers
        self._setup_handlers()
        
        # Load saved tasks
        self._load_tasks()
    
    def _setup_handlers(self):
        """Setup task type handlers"""
        self.task_handlers = {
            ScheduleType.JOB_SEARCH: self._handle_job_search,
            ScheduleType.APPLICATION_BATCH: self._handle_application_batch,
            ScheduleType.FOLLOW_UP: self._handle_follow_up,
            ScheduleType.REPORT_GENERATION: self._handle_report_generation,
            ScheduleType.RESUME_OPTIMIZATION: self._handle_resume_optimization,
            ScheduleType.STATUS_CHECK: self._handle_status_check,
            ScheduleType.CLEANUP: self._handle_cleanup,
            ScheduleType.SYNC: self._handle_sync,
        }
    
    def _generate_id(self) -> str:
        """Generate unique task ID"""
        with self._lock:
            self._task_counter += 1
            return f"task_{datetime.now().strftime('%Y%m%d%H%M%S')}_{self._task_counter}"
    
    def create_job_search_schedule(
        self,
        name: str,
        search_config: JobSearchConfig,
        frequency: ScheduleFrequency = ScheduleFrequency.DAILY,
        run_at: str = "09:00",
        days_of_week: List[str] = None
    ) -> ScheduledTask:
        """Create a scheduled job search task"""
        next_run = self._calculate_next_run(frequency, run_at, days_of_week)
        
        task = ScheduledTask(
            id=self._generate_id(),
            name=name,
            task_type=ScheduleType.JOB_SEARCH,
            frequency=frequency,
            config={
                'search_config': search_config.to_dict(),
                'run_at': run_at,
                'days_of_week': days_of_week or ['mon', 'tue', 'wed', 'thu', 'fri']
            },
            next_run=next_run
        )
        
        self._add_task(task)
        return task
    
    def create_application_batch_schedule(
        self,
        name: str,
        batch_config: ApplicationBatchConfig,
        frequency: ScheduleFrequency = ScheduleFrequency.DAILY,
        run_at: str = "10:00"
    ) -> ScheduledTask:
        """Create a scheduled application batch task"""
        next_run = self._calculate_next_run(frequency, run_at)
        
        task = ScheduledTask(
            id=self._generate_id(),
            name=name,
            task_type=ScheduleType.APPLICATION_BATCH,
            frequency=frequency,
            config={
                'batch_config': batch_config.to_dict(),
                'run_at': run_at
            },
            next_run=next_run
        )
        
        self._add_task(task)
        return task
    
    def create_follow_up_schedule(
        self,
        name: str = "Daily Follow-ups",
        days_after_application: int = 7,
        max_follow_ups: int = 10,
        run_at: str = "14:00"
    ) -> ScheduledTask:
        """Create a scheduled follow-up task"""
        next_run = self._calculate_next_run(ScheduleFrequency.DAILY, run_at)
        
        task = ScheduledTask(
            id=self._generate_id(),
            name=name,
            task_type=ScheduleType.FOLLOW_UP,
            frequency=ScheduleFrequency.DAILY,
            config={
                'days_after_application': days_after_application,
                'max_follow_ups': max_follow_ups,
                'run_at': run_at
            },
            next_run=next_run
        )
        
        self._add_task(task)
        return task
    
    def create_report_schedule(
        self,
        name: str = "Weekly Report",
        report_type: str = "weekly",
        run_at: str = "18:00",
        day_of_week: str = "fri"
    ) -> ScheduledTask:
        """Create a scheduled report generation task"""
        frequency = ScheduleFrequency.WEEKLY if report_type == "weekly" else ScheduleFrequency.DAILY
        next_run = self._calculate_next_run(frequency, run_at, [day_of_week] if report_type == "weekly" else None)
        
        task = ScheduledTask(
            id=self._generate_id(),
            name=name,
            task_type=ScheduleType.REPORT_GENERATION,
            frequency=frequency,
            config={
                'report_type': report_type,
                'run_at': run_at,
                'day_of_week': day_of_week
            },
            next_run=next_run
        )
        
        self._add_task(task)
        return task
    
    def create_one_time_task(
        self,
        name: str,
        task_type: ScheduleType,
        config: Dict[str, Any],
        run_at: datetime
    ) -> ScheduledTask:
        """Create a one-time task"""
        task = ScheduledTask(
            id=self._generate_id(),
            name=name,
            task_type=task_type,
            frequency=ScheduleFrequency.ONCE,
            config=config,
            next_run=run_at
        )
        
        self._add_task(task)
        return task
    
    def _add_task(self, task: ScheduledTask):
        """Add task to scheduler"""
        with self._lock:
            self.tasks[task.id] = task
            self.task_queue.put((task.next_run.timestamp(), task.id))
        
        self._save_tasks()
        logger.info(f"Task scheduled: {task.name} (next run: {task.next_run})")
    
    def _calculate_next_run(
        self,
        frequency: ScheduleFrequency,
        run_at: str,
        days_of_week: List[str] = None
    ) -> datetime:
        """Calculate next run time"""
        now = datetime.now()
        hour, minute = map(int, run_at.split(':'))
        
        next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        if next_run <= now:
            if frequency == ScheduleFrequency.HOURLY:
                next_run += timedelta(hours=1)
            else:
                next_run += timedelta(days=1)
        
        # Handle weekly scheduling
        if frequency == ScheduleFrequency.WEEKLY and days_of_week:
            day_map = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6}
            target_days = [day_map[d.lower()] for d in days_of_week]
            
            while next_run.weekday() not in target_days:
                next_run += timedelta(days=1)
        
        return next_run
    
    def update_next_run(self, task: ScheduledTask):
        """Update next run time after execution"""
        if task.frequency == ScheduleFrequency.ONCE:
            task.is_active = False
            return
        
        if task.frequency == ScheduleFrequency.HOURLY:
            task.next_run += timedelta(hours=1)
        elif task.frequency == ScheduleFrequency.DAILY:
            task.next_run += timedelta(days=1)
        elif task.frequency == ScheduleFrequency.WEEKLY:
            task.next_run += timedelta(weeks=1)
        elif task.frequency == ScheduleFrequency.MONTHLY:
            # Add approximately one month
            task.next_run += timedelta(days=30)
        
        # Re-queue the task
        with self._lock:
            self.task_queue.put((task.next_run.timestamp(), task.id))
    
    def pause_task(self, task_id: str) -> bool:
        """Pause a scheduled task"""
        if task_id in self.tasks:
            self.tasks[task_id].is_active = False
            self._save_tasks()
            return True
        return False
    
    def resume_task(self, task_id: str) -> bool:
        """Resume a paused task"""
        if task_id in self.tasks:
            task = self.tasks[task_id]
            task.is_active = True
            
            # Recalculate next run if in the past
            if task.next_run <= datetime.now():
                task.next_run = self._calculate_next_run(
                    task.frequency,
                    task.config.get('run_at', '09:00'),
                    task.config.get('days_of_week')
                )
            
            with self._lock:
                self.task_queue.put((task.next_run.timestamp(), task.id))
            
            self._save_tasks()
            return True
        return False
    
    def delete_task(self, task_id: str) -> bool:
        """Delete a scheduled task"""
        if task_id in self.tasks:
            del self.tasks[task_id]
            self._save_tasks()
            return True
        return False
    
    def get_task(self, task_id: str) -> Optional[ScheduledTask]:
        """Get task by ID"""
        return self.tasks.get(task_id)
    
    def get_all_tasks(self) -> List[ScheduledTask]:
        """Get all scheduled tasks"""
        return list(self.tasks.values())
    
    def get_upcoming_tasks(self, hours: int = 24) -> List[ScheduledTask]:
        """Get tasks scheduled to run in the next N hours"""
        cutoff = datetime.now() + timedelta(hours=hours)
        return [t for t in self.tasks.values() if t.is_active and t.next_run <= cutoff]
    
    # Task Handlers
    def _handle_job_search(self, task: ScheduledTask) -> Dict[str, Any]:
        """Execute job search task"""
        config = task.config.get('search_config', {})
        
        # This would integrate with actual job search APIs
        logger.info(f"Executing job search: {task.name}")
        
        results = {
            'jobs_found': 0,
            'new_jobs': 0,
            'matched_jobs': 0,
            'platforms_searched': config.get('platforms', [])
        }
        
        # Placeholder for actual implementation
        # Would call LinkedIn API, Indeed API, etc.
        
        return results
    
    def _handle_application_batch(self, task: ScheduledTask) -> Dict[str, Any]:
        """Execute application batch task"""
        config = task.config.get('batch_config', {})
        
        logger.info(f"Processing application batch: {task.name}")
        
        results = {
            'applications_processed': 0,
            'applications_submitted': 0,
            'applications_queued_for_review': 0,
            'errors': 0
        }
        
        # Placeholder for actual implementation
        # Would process queued applications
        
        return results
    
    def _handle_follow_up(self, task: ScheduledTask) -> Dict[str, Any]:
        """Execute follow-up task"""
        logger.info(f"Processing follow-ups: {task.name}")
        
        results = {
            'applications_checked': 0,
            'follow_ups_sent': 0,
            'reminders_created': 0
        }
        
        # Placeholder for actual implementation
        
        return results
    
    def _handle_report_generation(self, task: ScheduledTask) -> Dict[str, Any]:
        """Execute report generation task"""
        report_type = task.config.get('report_type', 'weekly')
        
        logger.info(f"Generating {report_type} report: {task.name}")
        
        results = {
            'report_type': report_type,
            'generated_at': datetime.now().isoformat()
        }
        
        # Placeholder for actual implementation
        
        return results
    
    def _handle_resume_optimization(self, task: ScheduledTask) -> Dict[str, Any]:
        """Execute resume optimization task"""
        logger.info(f"Optimizing resumes: {task.name}")
        
        return {'resumes_optimized': 0}
    
    def _handle_status_check(self, task: ScheduledTask) -> Dict[str, Any]:
        """Execute status check task"""
        logger.info(f"Checking application statuses: {task.name}")
        
        return {'statuses_updated': 0}
    
    def _handle_cleanup(self, task: ScheduledTask) -> Dict[str, Any]:
        """Execute cleanup task"""
        logger.info(f"Running cleanup: {task.name}")
        
        return {'items_cleaned': 0}
    
    def _handle_sync(self, task: ScheduledTask) -> Dict[str, Any]:
        """Execute sync task"""
        logger.info(f"Syncing data: {task.name}")
        
        return {'items_synced': 0}
    
    def _execute_task(self, task: ScheduledTask):
        """Execute a single task"""
        handler = self.task_handlers.get(task.task_type)
        
        if not handler:
            logger.error(f"No handler for task type: {task.task_type}")
            return
        
        try:
            task.last_run = datetime.now()
            task.run_count += 1
            
            result = handler(task)
            
            logger.info(f"Task completed: {task.name}, result: {result}")
            
        except Exception as e:
            task.error_count += 1
            task.last_error = str(e)
            logger.error(f"Task failed: {task.name}, error: {e}")
        
        finally:
            self.update_next_run(task)
            self._save_tasks()
    
    def start(self):
        """Start the scheduler"""
        if self._running:
            return
        
        self._running = True
        
        # Start scheduler thread
        self._scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self._scheduler_thread.start()
        
        logger.info("Scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        self._running = False
        
        if self._scheduler_thread:
            self._scheduler_thread.join(timeout=5)
        
        logger.info("Scheduler stopped")
    
    def _run_scheduler(self):
        """Main scheduler loop"""
        while self._running:
            now = datetime.now()
            
            # Check for tasks to execute
            tasks_to_run = []
            
            with self._lock:
                while not self.task_queue.empty():
                    timestamp, task_id = self.task_queue.get()
                    
                    if task_id not in self.tasks:
                        continue
                    
                    task = self.tasks[task_id]
                    
                    if not task.is_active:
                        continue
                    
                    if task.next_run <= now:
                        tasks_to_run.append(task)
                    else:
                        # Put back in queue
                        self.task_queue.put((timestamp, task_id))
                        break
            
            # Execute due tasks
            for task in tasks_to_run:
                self._execute_task(task)
            
            # Sleep for a minute
            for _ in range(60):
                if not self._running:
                    break
                time.sleep(1)
    
    def _load_tasks(self):
        """Load saved tasks"""
        tasks_file = self._get_storage_path()
        
        if os.path.exists(tasks_file):
            try:
                with open(tasks_file, 'r') as f:
                    data = json.load(f)
                
                for item in data.get('tasks', []):
                    task = ScheduledTask(
                        id=item['id'],
                        name=item['name'],
                        task_type=ScheduleType(item['task_type']),
                        frequency=ScheduleFrequency(item['frequency']),
                        config=item['config'],
                        next_run=datetime.fromisoformat(item['next_run']),
                        last_run=datetime.fromisoformat(item['last_run']) if item.get('last_run') else None,
                        is_active=item.get('is_active', True),
                        run_count=item.get('run_count', 0),
                        error_count=item.get('error_count', 0),
                        last_error=item.get('last_error'),
                        created_at=datetime.fromisoformat(item['created_at']) if item.get('created_at') else datetime.now()
                    )
                    
                    self.tasks[task.id] = task
                    
                    if task.is_active:
                        self.task_queue.put((task.next_run.timestamp(), task.id))
                
                self._task_counter = data.get('counter', 0)
                
            except Exception as e:
                logger.error(f"Failed to load tasks: {e}")
    
    def _save_tasks(self):
        """Save tasks to storage"""
        tasks_file = self._get_storage_path()
        
        try:
            data = {
                'tasks': [t.to_dict() for t in self.tasks.values()],
                'counter': self._task_counter
            }
            
            os.makedirs(os.path.dirname(tasks_file), exist_ok=True)
            
            with open(tasks_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save tasks: {e}")
    
    def _get_storage_path(self) -> str:
        """Get task storage path"""
        base_path = self.config.get('storage_path', os.path.expanduser('~/.aismartapply'))
        return os.path.join(base_path, 'scheduled_tasks.json')


# Singleton instance
_scheduler: Optional[SchedulerManager] = None


def get_scheduler(config: Dict[str, Any] = None) -> SchedulerManager:
    """Get or create scheduler singleton"""
    global _scheduler
    if _scheduler is None:
        _scheduler = SchedulerManager(config)
    return _scheduler
