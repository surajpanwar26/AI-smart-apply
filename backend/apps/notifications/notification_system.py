"""
Advanced Notification System for AI Smart Apply
Multi-channel notifications: Desktop, Email, SMS, Webhooks
"""
import os
import json
import smtplib
import asyncio
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class NotificationType(Enum):
    """Types of notifications"""
    APPLICATION_SUBMITTED = "application_submitted"
    APPLICATION_STATUS_CHANGE = "application_status_change"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_REMINDER = "interview_reminder"
    FOLLOW_UP_REMINDER = "follow_up_reminder"
    JOB_MATCH_FOUND = "job_match_found"
    RESUME_SCORE_ALERT = "resume_score_alert"
    DAILY_SUMMARY = "daily_summary"
    WEEKLY_REPORT = "weekly_report"
    ERROR_ALERT = "error_alert"
    SYSTEM_UPDATE = "system_update"


class NotificationChannel(Enum):
    """Notification delivery channels"""
    DESKTOP = "desktop"
    EMAIL = "email"
    SMS = "sms"
    WEBHOOK = "webhook"
    IN_APP = "in_app"


@dataclass
class NotificationTemplate:
    """Template for notifications"""
    type: NotificationType
    title_template: str
    body_template: str
    priority: int = 1  # 1=low, 2=medium, 3=high
    channels: List[NotificationChannel] = field(default_factory=list)
    
    def render(self, data: Dict[str, Any]) -> tuple:
        """Render template with data"""
        title = self.title_template.format(**data)
        body = self.body_template.format(**data)
        return title, body


@dataclass
class Notification:
    """Individual notification"""
    id: str
    type: NotificationType
    title: str
    body: str
    data: Dict[str, Any]
    priority: int
    created_at: datetime
    sent_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    channels_sent: List[NotificationChannel] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'type': self.type.value,
            'title': self.title,
            'body': self.body,
            'data': self.data,
            'priority': self.priority,
            'created_at': self.created_at.isoformat(),
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'read_at': self.read_at.isoformat() if self.read_at else None,
            'channels_sent': [c.value for c in self.channels_sent],
        }


class NotificationManager:
    """
    Comprehensive notification management system
    Handles multi-channel notifications with templates and scheduling
    """
    
    # Default notification templates
    TEMPLATES = {
        NotificationType.APPLICATION_SUBMITTED: NotificationTemplate(
            type=NotificationType.APPLICATION_SUBMITTED,
            title_template="Application Submitted: {company}",
            body_template="Your application for {job_title} at {company} has been submitted successfully!",
            priority=2,
            channels=[NotificationChannel.DESKTOP, NotificationChannel.IN_APP]
        ),
        NotificationType.APPLICATION_STATUS_CHANGE: NotificationTemplate(
            type=NotificationType.APPLICATION_STATUS_CHANGE,
            title_template="Status Update: {company}",
            body_template="Your application for {job_title} at {company} has been updated to: {new_status}",
            priority=3,
            channels=[NotificationChannel.DESKTOP, NotificationChannel.EMAIL, NotificationChannel.IN_APP]
        ),
        NotificationType.INTERVIEW_SCHEDULED: NotificationTemplate(
            type=NotificationType.INTERVIEW_SCHEDULED,
            title_template="🎉 Interview Scheduled: {company}",
            body_template="Congratulations! You have an interview for {job_title} at {company} on {interview_date}",
            priority=3,
            channels=[NotificationChannel.DESKTOP, NotificationChannel.EMAIL, NotificationChannel.SMS, NotificationChannel.IN_APP]
        ),
        NotificationType.INTERVIEW_REMINDER: NotificationTemplate(
            type=NotificationType.INTERVIEW_REMINDER,
            title_template="⏰ Interview Reminder: {company}",
            body_template="Reminder: Your interview for {job_title} at {company} is {time_until}",
            priority=3,
            channels=[NotificationChannel.DESKTOP, NotificationChannel.SMS, NotificationChannel.IN_APP]
        ),
        NotificationType.FOLLOW_UP_REMINDER: NotificationTemplate(
            type=NotificationType.FOLLOW_UP_REMINDER,
            title_template="📧 Follow-up Reminder",
            body_template="It's been {days} days since you applied to {company}. Consider sending a follow-up email.",
            priority=2,
            channels=[NotificationChannel.DESKTOP, NotificationChannel.IN_APP]
        ),
        NotificationType.JOB_MATCH_FOUND: NotificationTemplate(
            type=NotificationType.JOB_MATCH_FOUND,
            title_template="🎯 New Job Match Found!",
            body_template="We found {count} new jobs matching your profile with {match_score}%+ match score",
            priority=2,
            channels=[NotificationChannel.DESKTOP, NotificationChannel.IN_APP]
        ),
        NotificationType.RESUME_SCORE_ALERT: NotificationTemplate(
            type=NotificationType.RESUME_SCORE_ALERT,
            title_template="📊 Resume Score Alert",
            body_template="Your resume scores {score}% for {job_title}. Consider optimizing for better chances.",
            priority=1,
            channels=[NotificationChannel.IN_APP]
        ),
        NotificationType.DAILY_SUMMARY: NotificationTemplate(
            type=NotificationType.DAILY_SUMMARY,
            title_template="📈 Daily Summary - {date}",
            body_template="Today: {applications_sent} applications, {responses} responses, {interviews} interviews scheduled",
            priority=1,
            channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP]
        ),
        NotificationType.WEEKLY_REPORT: NotificationTemplate(
            type=NotificationType.WEEKLY_REPORT,
            title_template="📊 Weekly Job Search Report",
            body_template="This week: {total_applications} applications, {response_rate}% response rate, {interviews} interviews",
            priority=1,
            channels=[NotificationChannel.EMAIL]
        ),
        NotificationType.ERROR_ALERT: NotificationTemplate(
            type=NotificationType.ERROR_ALERT,
            title_template="⚠️ Error Alert",
            body_template="An error occurred: {error_message}",
            priority=3,
            channels=[NotificationChannel.DESKTOP, NotificationChannel.IN_APP]
        ),
    }
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.notifications: List[Notification] = []
        self.handlers: Dict[NotificationChannel, Callable] = {}
        self.notification_counter = 0
        self._lock = threading.Lock()
        
        # Initialize channel handlers
        self._setup_handlers()
        
        # Load notification history
        self._load_notifications()
    
    def _setup_handlers(self):
        """Setup notification channel handlers"""
        self.handlers[NotificationChannel.DESKTOP] = self._send_desktop_notification
        self.handlers[NotificationChannel.EMAIL] = self._send_email_notification
        self.handlers[NotificationChannel.SMS] = self._send_sms_notification
        self.handlers[NotificationChannel.WEBHOOK] = self._send_webhook_notification
        self.handlers[NotificationChannel.IN_APP] = self._send_inapp_notification
    
    def _generate_id(self) -> str:
        """Generate unique notification ID"""
        with self._lock:
            self.notification_counter += 1
            return f"notif_{datetime.now().strftime('%Y%m%d%H%M%S')}_{self.notification_counter}"
    
    def create_notification(
        self,
        notification_type: NotificationType,
        data: Dict[str, Any],
        custom_channels: List[NotificationChannel] = None
    ) -> Notification:
        """Create a new notification"""
        template = self.TEMPLATES.get(notification_type)
        
        if not template:
            raise ValueError(f"Unknown notification type: {notification_type}")
        
        title, body = template.render(data)
        
        notification = Notification(
            id=self._generate_id(),
            type=notification_type,
            title=title,
            body=body,
            data=data,
            priority=template.priority,
            created_at=datetime.now()
        )
        
        # Determine channels
        channels = custom_channels or template.channels
        
        # Send to all channels
        for channel in channels:
            if self._is_channel_enabled(channel):
                try:
                    handler = self.handlers.get(channel)
                    if handler:
                        handler(notification)
                        notification.channels_sent.append(channel)
                except Exception as e:
                    logger.error(f"Failed to send notification via {channel}: {e}")
        
        notification.sent_at = datetime.now()
        
        # Store notification
        with self._lock:
            self.notifications.append(notification)
        
        self._save_notifications()
        
        return notification
    
    def _is_channel_enabled(self, channel: NotificationChannel) -> bool:
        """Check if a notification channel is enabled"""
        channel_config = self.config.get('channels', {})
        return channel_config.get(channel.value, {}).get('enabled', True)
    
    def _send_desktop_notification(self, notification: Notification):
        """Send desktop notification"""
        try:
            # Try using Windows toast notifications
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            toaster.show_toast(
                notification.title,
                notification.body,
                duration=5,
                threaded=True
            )
        except ImportError:
            # Fallback to plyer for cross-platform
            try:
                from plyer import notification as plyer_notif
                plyer_notif.notify(
                    title=notification.title,
                    message=notification.body,
                    timeout=5
                )
            except ImportError:
                logger.warning("No desktop notification library available")
    
    def _send_email_notification(self, notification: Notification):
        """Send email notification"""
        email_config = self.config.get('channels', {}).get('email', {})
        
        if not email_config.get('enabled'):
            return
        
        smtp_server = email_config.get('smtp_server', 'smtp.gmail.com')
        smtp_port = email_config.get('smtp_port', 587)
        sender_email = email_config.get('sender_email')
        sender_password = email_config.get('sender_password')
        recipient_email = email_config.get('recipient_email')
        
        if not all([sender_email, sender_password, recipient_email]):
            logger.warning("Email configuration incomplete")
            return
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = notification.title
        msg['From'] = sender_email
        msg['To'] = recipient_email
        
        # Create HTML content
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: #f9f9f9; padding: 20px; border-radius: 10px;">
                <h2 style="color: #333; margin-bottom: 10px;">{notification.title}</h2>
                <p style="color: #666; line-height: 1.6;">{notification.body}</p>
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                <p style="color: #999; font-size: 12px;">
                    Sent by AI Smart Apply - Your Job Application Assistant
                </p>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(notification.body, 'plain'))
        msg.attach(MIMEText(html_content, 'html'))
        
        try:
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.sendmail(sender_email, recipient_email, msg.as_string())
                logger.info(f"Email notification sent: {notification.id}")
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
    
    def _send_sms_notification(self, notification: Notification):
        """Send SMS notification via Twilio"""
        sms_config = self.config.get('channels', {}).get('sms', {})
        
        if not sms_config.get('enabled'):
            return
        
        try:
            from twilio.rest import Client
            
            account_sid = sms_config.get('twilio_account_sid')
            auth_token = sms_config.get('twilio_auth_token')
            from_number = sms_config.get('twilio_phone_number')
            to_number = sms_config.get('recipient_phone')
            
            if not all([account_sid, auth_token, from_number, to_number]):
                logger.warning("SMS configuration incomplete")
                return
            
            client = Client(account_sid, auth_token)
            
            message = client.messages.create(
                body=f"{notification.title}\n{notification.body}",
                from_=from_number,
                to=to_number
            )
            
            logger.info(f"SMS sent: {message.sid}")
        except ImportError:
            logger.warning("Twilio library not installed")
        except Exception as e:
            logger.error(f"Failed to send SMS: {e}")
    
    def _send_webhook_notification(self, notification: Notification):
        """Send notification to webhook (Slack, Discord, etc.)"""
        webhook_config = self.config.get('channels', {}).get('webhook', {})
        
        if not webhook_config.get('enabled'):
            return
        
        webhook_url = webhook_config.get('url')
        
        if not webhook_url:
            return
        
        try:
            import requests
            
            # Format for Slack/Discord
            payload = {
                "text": notification.title,
                "attachments": [{
                    "text": notification.body,
                    "color": "#36a64f" if notification.priority < 3 else "#ff0000"
                }]
            }
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"Webhook notification sent: {notification.id}")
        except Exception as e:
            logger.error(f"Failed to send webhook notification: {e}")
    
    def _send_inapp_notification(self, notification: Notification):
        """Store notification for in-app display"""
        # Already stored in self.notifications
        logger.info(f"In-app notification stored: {notification.id}")
    
    def get_unread_notifications(self) -> List[Notification]:
        """Get all unread notifications"""
        return [n for n in self.notifications if n.read_at is None]
    
    def mark_as_read(self, notification_id: str) -> bool:
        """Mark notification as read"""
        for notification in self.notifications:
            if notification.id == notification_id:
                notification.read_at = datetime.now()
                self._save_notifications()
                return True
        return False
    
    def mark_all_as_read(self):
        """Mark all notifications as read"""
        now = datetime.now()
        for notification in self.notifications:
            if notification.read_at is None:
                notification.read_at = now
        self._save_notifications()
    
    def get_notifications(
        self,
        notification_type: NotificationType = None,
        since: datetime = None,
        limit: int = 50
    ) -> List[Notification]:
        """Get notifications with optional filters"""
        result = self.notifications.copy()
        
        if notification_type:
            result = [n for n in result if n.type == notification_type]
        
        if since:
            result = [n for n in result if n.created_at >= since]
        
        result.sort(key=lambda n: n.created_at, reverse=True)
        
        return result[:limit]
    
    def _load_notifications(self):
        """Load notifications from storage"""
        notifications_file = self._get_storage_path()
        
        if os.path.exists(notifications_file):
            try:
                with open(notifications_file, 'r') as f:
                    data = json.load(f)
                    
                for item in data.get('notifications', []):
                    notification = Notification(
                        id=item['id'],
                        type=NotificationType(item['type']),
                        title=item['title'],
                        body=item['body'],
                        data=item['data'],
                        priority=item['priority'],
                        created_at=datetime.fromisoformat(item['created_at']),
                        sent_at=datetime.fromisoformat(item['sent_at']) if item.get('sent_at') else None,
                        read_at=datetime.fromisoformat(item['read_at']) if item.get('read_at') else None,
                        channels_sent=[NotificationChannel(c) for c in item.get('channels_sent', [])]
                    )
                    self.notifications.append(notification)
                    
                self.notification_counter = data.get('counter', 0)
            except Exception as e:
                logger.error(f"Failed to load notifications: {e}")
    
    def _save_notifications(self):
        """Save notifications to storage"""
        notifications_file = self._get_storage_path()
        
        # Keep only last 1000 notifications
        if len(self.notifications) > 1000:
            self.notifications = self.notifications[-1000:]
        
        try:
            data = {
                'notifications': [n.to_dict() for n in self.notifications],
                'counter': self.notification_counter
            }
            
            os.makedirs(os.path.dirname(notifications_file), exist_ok=True)
            
            with open(notifications_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save notifications: {e}")
    
    def _get_storage_path(self) -> str:
        """Get notification storage path"""
        base_path = self.config.get('storage_path', os.path.expanduser('~/.aismartapply'))
        return os.path.join(base_path, 'notifications.json')


class NotificationScheduler:
    """
    Schedule notifications like reminders and reports
    """
    
    def __init__(self, notification_manager: NotificationManager):
        self.manager = notification_manager
        self.scheduled_tasks: List[Dict] = []
        self._running = False
        self._thread: Optional[threading.Thread] = None
    
    def schedule_interview_reminder(
        self,
        interview_datetime: datetime,
        job_title: str,
        company: str,
        reminder_times: List[timedelta] = None
    ):
        """Schedule interview reminders"""
        if reminder_times is None:
            reminder_times = [
                timedelta(days=1),
                timedelta(hours=2),
                timedelta(minutes=30)
            ]
        
        for reminder_delta in reminder_times:
            reminder_time = interview_datetime - reminder_delta
            
            if reminder_time > datetime.now():
                self._add_scheduled_task(
                    execute_at=reminder_time,
                    notification_type=NotificationType.INTERVIEW_REMINDER,
                    data={
                        'job_title': job_title,
                        'company': company,
                        'interview_date': interview_datetime.strftime("%B %d, %Y at %I:%M %p"),
                        'time_until': self._format_time_delta(reminder_delta)
                    }
                )
    
    def schedule_follow_up_reminder(
        self,
        application_date: datetime,
        job_title: str,
        company: str,
        days_after: int = 7
    ):
        """Schedule follow-up reminder"""
        reminder_time = application_date + timedelta(days=days_after)
        
        if reminder_time > datetime.now():
            self._add_scheduled_task(
                execute_at=reminder_time,
                notification_type=NotificationType.FOLLOW_UP_REMINDER,
                data={
                    'job_title': job_title,
                    'company': company,
                    'days': days_after
                }
            )
    
    def schedule_daily_summary(self, time_of_day: str = "18:00"):
        """Schedule daily summary notification"""
        hour, minute = map(int, time_of_day.split(':'))
        
        now = datetime.now()
        next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        if next_run <= now:
            next_run += timedelta(days=1)
        
        self._add_scheduled_task(
            execute_at=next_run,
            notification_type=NotificationType.DAILY_SUMMARY,
            data={'date': next_run.strftime("%B %d, %Y")},
            recurring='daily'
        )
    
    def _add_scheduled_task(
        self,
        execute_at: datetime,
        notification_type: NotificationType,
        data: Dict[str, Any],
        recurring: str = None
    ):
        """Add a scheduled task"""
        task = {
            'execute_at': execute_at,
            'notification_type': notification_type,
            'data': data,
            'recurring': recurring
        }
        self.scheduled_tasks.append(task)
        self.scheduled_tasks.sort(key=lambda t: t['execute_at'])
    
    def _format_time_delta(self, delta: timedelta) -> str:
        """Format time delta for display"""
        if delta.days > 0:
            return f"in {delta.days} day(s)"
        elif delta.seconds >= 3600:
            hours = delta.seconds // 3600
            return f"in {hours} hour(s)"
        else:
            minutes = delta.seconds // 60
            return f"in {minutes} minute(s)"
    
    def start(self):
        """Start the scheduler"""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop the scheduler"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
    
    def _run_scheduler(self):
        """Main scheduler loop"""
        while self._running:
            now = datetime.now()
            
            tasks_to_execute = [t for t in self.scheduled_tasks if t['execute_at'] <= now]
            
            for task in tasks_to_execute:
                try:
                    self.manager.create_notification(
                        task['notification_type'],
                        task['data']
                    )
                    
                    # Handle recurring tasks
                    if task['recurring'] == 'daily':
                        task['execute_at'] += timedelta(days=1)
                    elif task['recurring'] == 'weekly':
                        task['execute_at'] += timedelta(weeks=1)
                    else:
                        self.scheduled_tasks.remove(task)
                        
                except Exception as e:
                    logger.error(f"Failed to execute scheduled notification: {e}")
            
            # Sleep for a minute
            for _ in range(60):
                if not self._running:
                    break
                threading.Event().wait(1)


# Convenience functions
_notification_manager: Optional[NotificationManager] = None
_notification_scheduler: Optional[NotificationScheduler] = None


def get_notification_manager(config: Dict[str, Any] = None) -> NotificationManager:
    """Get or create notification manager singleton"""
    global _notification_manager
    if _notification_manager is None:
        _notification_manager = NotificationManager(config)
    return _notification_manager


def get_notification_scheduler() -> NotificationScheduler:
    """Get or create notification scheduler singleton"""
    global _notification_scheduler
    if _notification_scheduler is None:
        _notification_scheduler = NotificationScheduler(get_notification_manager())
    return _notification_scheduler


def notify(notification_type: NotificationType, data: Dict[str, Any]) -> Notification:
    """Quick notification helper"""
    return get_notification_manager().create_notification(notification_type, data)
