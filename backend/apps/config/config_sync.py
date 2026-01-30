"""
Configuration Synchronization Service
Syncs between local config files and database, enabling seamless config management
"""
import os
import sys
import json
import importlib.util
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent
import logging

logger = logging.getLogger(__name__)


class ConfigType(Enum):
    """Types of configuration"""
    PERSONAL = "personal"
    QUESTIONS = "questions"
    SETTINGS = "settings"
    RESUME = "resume"
    LEARNED_ANSWERS = "learned_answers"


@dataclass
class ConfigFile:
    """Represents a configuration file"""
    type: ConfigType
    path: str
    last_modified: datetime
    last_synced: datetime = None
    data: Dict[str, Any] = field(default_factory=dict)


class ConfigSyncService:
    """
    Service for synchronizing configuration files with the application database
    Watches for file changes and automatically syncs
    """
    
    # Default config file mappings
    CONFIG_FILES = {
        ConfigType.PERSONAL: 'personals.py',
        ConfigType.QUESTIONS: 'questions.py',
        ConfigType.SETTINGS: 'settings.py',
        ConfigType.RESUME: 'resume.py',
        ConfigType.LEARNED_ANSWERS: 'learned_answers.json'
    }
    
    def __init__(self, config_dir: str = None, auto_watch: bool = True):
        self.config_dir = config_dir or self._find_config_dir()
        self.configs: Dict[ConfigType, ConfigFile] = {}
        self.callbacks: Dict[ConfigType, List[Callable]] = {t: [] for t in ConfigType}
        self._observer: Optional[Observer] = None
        self._lock = threading.Lock()
        
        # Load initial configs
        self._load_all_configs()
        
        # Start watching for changes
        if auto_watch and self.config_dir:
            self.start_watching()
    
    def _find_config_dir(self) -> Optional[str]:
        """Find the config directory"""
        possible_paths = [
            os.path.join(os.path.dirname(__file__), '..', '..', '..', 'config'),
            os.path.expanduser('~/.aismartapply/config'),
            os.path.join(os.getcwd(), 'config'),
        ]
        
        for path in possible_paths:
            if os.path.isdir(path):
                return os.path.abspath(path)
        
        return None
    
    def _load_all_configs(self):
        """Load all configuration files"""
        if not self.config_dir:
            logger.warning("No config directory found")
            return
        
        for config_type, filename in self.CONFIG_FILES.items():
            filepath = os.path.join(self.config_dir, filename)
            if os.path.exists(filepath):
                self._load_config_file(config_type, filepath)
    
    def _load_config_file(self, config_type: ConfigType, filepath: str):
        """Load a single configuration file"""
        try:
            if filepath.endswith('.py'):
                data = self._load_python_config(filepath)
            elif filepath.endswith('.json'):
                data = self._load_json_config(filepath)
            else:
                logger.warning(f"Unknown config file type: {filepath}")
                return
            
            with self._lock:
                self.configs[config_type] = ConfigFile(
                    type=config_type,
                    path=filepath,
                    last_modified=datetime.fromtimestamp(os.path.getmtime(filepath)),
                    last_synced=datetime.now(),
                    data=data
                )
            
            logger.info(f"Loaded config: {config_type.value} from {filepath}")
            
            # Trigger callbacks
            self._trigger_callbacks(config_type, data)
            
        except Exception as e:
            logger.error(f"Failed to load config {filepath}: {e}")
    
    def _load_python_config(self, filepath: str) -> Dict[str, Any]:
        """Load configuration from a Python file"""
        spec = importlib.util.spec_from_file_location("config_module", filepath)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        # Extract all public variables
        data = {}
        for name in dir(module):
            if not name.startswith('_'):
                value = getattr(module, name)
                # Only include simple types
                if isinstance(value, (str, int, float, bool, list, dict, type(None))):
                    data[name] = value
        
        return data
    
    def _load_json_config(self, filepath: str) -> Dict[str, Any]:
        """Load configuration from a JSON file"""
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_config(self, config_type: ConfigType) -> Optional[Dict[str, Any]]:
        """Get configuration data by type"""
        config = self.configs.get(config_type)
        return config.data if config else None
    
    def get_personal_info(self) -> Dict[str, Any]:
        """Get personal information from config"""
        return self.get_config(ConfigType.PERSONAL) or {}
    
    def get_questions_config(self) -> Dict[str, Any]:
        """Get questions configuration"""
        return self.get_config(ConfigType.QUESTIONS) or {}
    
    def get_settings(self) -> Dict[str, Any]:
        """Get application settings"""
        return self.get_config(ConfigType.SETTINGS) or {}
    
    def get_resume_config(self) -> Dict[str, Any]:
        """Get resume configuration"""
        return self.get_config(ConfigType.RESUME) or {}
    
    def get_learned_answers(self) -> Dict[str, Any]:
        """Get learned answers"""
        return self.get_config(ConfigType.LEARNED_ANSWERS) or {}
    
    def update_config(self, config_type: ConfigType, data: Dict[str, Any], save: bool = True):
        """Update configuration data"""
        with self._lock:
            if config_type in self.configs:
                self.configs[config_type].data.update(data)
                self.configs[config_type].last_modified = datetime.now()
            else:
                # Create new config
                filename = self.CONFIG_FILES.get(config_type)
                if filename:
                    filepath = os.path.join(self.config_dir, filename)
                    self.configs[config_type] = ConfigFile(
                        type=config_type,
                        path=filepath,
                        last_modified=datetime.now(),
                        data=data
                    )
        
        if save:
            self._save_config(config_type)
        
        self._trigger_callbacks(config_type, data)
    
    def save_learned_answer(
        self,
        question: str,
        answer: str,
        answer_type: str = "text"
    ):
        """Save a learned answer to the config"""
        learned = self.get_learned_answers()
        
        type_key = f"{answer_type}_answers"
        if type_key not in learned:
            learned[type_key] = {}
        
        learned[type_key][question] = {
            'answer': answer,
            'learned_at': datetime.now().isoformat(),
            'times_used': 0
        }
        
        self.update_config(ConfigType.LEARNED_ANSWERS, learned)
    
    def _save_config(self, config_type: ConfigType):
        """Save configuration to file"""
        config = self.configs.get(config_type)
        if not config:
            return
        
        try:
            if config.path.endswith('.json'):
                self._save_json_config(config.path, config.data)
            elif config.path.endswith('.py'):
                self._save_python_config(config.path, config.data)
            
            config.last_synced = datetime.now()
            logger.info(f"Saved config: {config_type.value}")
            
        except Exception as e:
            logger.error(f"Failed to save config {config_type.value}: {e}")
    
    def _save_json_config(self, filepath: str, data: Dict[str, Any]):
        """Save configuration to JSON file"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=str)
    
    def _save_python_config(self, filepath: str, data: Dict[str, Any]):
        """Save configuration to Python file"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        lines = ['"""Auto-generated configuration file"""\n\n']
        
        for key, value in data.items():
            if isinstance(value, str):
                lines.append(f'{key} = "{value}"\n')
            elif isinstance(value, (list, dict)):
                lines.append(f'{key} = {json.dumps(value, indent=2)}\n')
            else:
                lines.append(f'{key} = {value}\n')
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.writelines(lines)
    
    def register_callback(self, config_type: ConfigType, callback: Callable):
        """Register a callback for config changes"""
        self.callbacks[config_type].append(callback)
    
    def _trigger_callbacks(self, config_type: ConfigType, data: Dict[str, Any]):
        """Trigger registered callbacks"""
        for callback in self.callbacks[config_type]:
            try:
                callback(config_type, data)
            except Exception as e:
                logger.error(f"Callback error: {e}")
    
    def start_watching(self):
        """Start watching config directory for changes"""
        if not self.config_dir or self._observer:
            return
        
        event_handler = ConfigFileHandler(self)
        self._observer = Observer()
        self._observer.schedule(event_handler, self.config_dir, recursive=False)
        self._observer.start()
        
        logger.info(f"Started watching config directory: {self.config_dir}")
    
    def stop_watching(self):
        """Stop watching config directory"""
        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None
            logger.info("Stopped watching config directory")
    
    def sync_to_database(self, db_connection=None):
        """Sync all configs to database"""
        # This would integrate with Django models
        personal = self.get_personal_info()
        settings = self.get_settings()
        learned = self.get_learned_answers()
        
        sync_data = {
            'personal': personal,
            'settings': settings,
            'learned_answers': learned,
            'synced_at': datetime.now().isoformat()
        }
        
        logger.info(f"Syncing to database: {len(sync_data)} config sections")
        
        return sync_data
    
    def sync_from_database(self, db_data: Dict[str, Any]):
        """Sync configs from database"""
        if 'personal' in db_data:
            self.update_config(ConfigType.PERSONAL, db_data['personal'])
        
        if 'settings' in db_data:
            self.update_config(ConfigType.SETTINGS, db_data['settings'])
        
        if 'learned_answers' in db_data:
            self.update_config(ConfigType.LEARNED_ANSWERS, db_data['learned_answers'])
        
        logger.info("Synced from database")
    
    def export_all_configs(self, export_path: str = None) -> str:
        """Export all configs to a single JSON file"""
        export_data = {
            'exported_at': datetime.now().isoformat(),
            'configs': {}
        }
        
        for config_type, config in self.configs.items():
            export_data['configs'][config_type.value] = {
                'data': config.data,
                'last_modified': config.last_modified.isoformat()
            }
        
        if not export_path:
            export_path = os.path.join(
                self.config_dir or os.getcwd(),
                f'config_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            )
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2)
        
        logger.info(f"Exported configs to: {export_path}")
        return export_path
    
    def import_configs(self, import_path: str):
        """Import configs from an exported file"""
        with open(import_path, 'r', encoding='utf-8') as f:
            import_data = json.load(f)
        
        for config_type_str, config_data in import_data.get('configs', {}).items():
            try:
                config_type = ConfigType(config_type_str)
                self.update_config(config_type, config_data['data'])
            except ValueError:
                logger.warning(f"Unknown config type: {config_type_str}")
        
        logger.info(f"Imported configs from: {import_path}")
    
    def get_config_status(self) -> Dict[str, Any]:
        """Get status of all configuration files"""
        status = {
            'config_dir': self.config_dir,
            'watching': self._observer is not None,
            'configs': {}
        }
        
        for config_type, config in self.configs.items():
            status['configs'][config_type.value] = {
                'path': config.path,
                'last_modified': config.last_modified.isoformat(),
                'last_synced': config.last_synced.isoformat() if config.last_synced else None,
                'fields_count': len(config.data)
            }
        
        return status


class ConfigFileHandler(FileSystemEventHandler):
    """Handles file system events for config files"""
    
    def __init__(self, sync_service: ConfigSyncService):
        self.sync_service = sync_service
        super().__init__()
    
    def on_modified(self, event):
        """Handle file modification events"""
        if event.is_directory:
            return
        
        filename = os.path.basename(event.src_path)
        
        # Find matching config type
        for config_type, config_filename in ConfigSyncService.CONFIG_FILES.items():
            if filename == config_filename:
                logger.info(f"Config file modified: {filename}")
                self.sync_service._load_config_file(config_type, event.src_path)
                break


class ProfileManager:
    """
    Manages user profile data across the application
    Provides unified access to personal information
    """
    
    def __init__(self, sync_service: ConfigSyncService = None):
        self.sync_service = sync_service or ConfigSyncService()
    
    def get_profile(self) -> Dict[str, Any]:
        """Get complete user profile"""
        personal = self.sync_service.get_personal_info()
        questions = self.sync_service.get_questions_config()
        
        profile = {
            # Personal Info
            'first_name': personal.get('first_name', ''),
            'middle_name': personal.get('middle_name', ''),
            'last_name': personal.get('last_name', ''),
            'full_name': f"{personal.get('first_name', '')} {personal.get('last_name', '')}".strip(),
            'email': personal.get('email', ''),
            'phone': personal.get('phone', ''),
            'phone_prefix': personal.get('phone_prefix', '+91'),
            
            # Location
            'address': personal.get('address', ''),
            'city': personal.get('city', ''),
            'state': personal.get('state', ''),
            'zipcode': personal.get('zipcode', ''),
            'country': personal.get('country', ''),
            
            # Professional
            'linkedin': personal.get('linkedin', ''),
            'github': personal.get('github', ''),
            'portfolio': personal.get('website', ''),
            
            # Demographics (optional)
            'ethnicity': personal.get('ethnicity', ''),
            'gender': personal.get('gender', ''),
            'disability_status': personal.get('disability_status', ''),
            'veteran_status': personal.get('veteran_status', ''),
            
            # Work Preferences
            'years_of_experience': questions.get('years_of_experience', 0),
            'desired_salary': questions.get('desired_salary', 0),
            'current_ctc': questions.get('current_ctc', 0),
            'notice_period': questions.get('notice_period', 0),
            'require_visa': questions.get('require_visa', ''),
            'us_citizenship': questions.get('us_citizenship', ''),
            'work_authorization': questions.get('us_citizenship', ''),
            
            # Availability
            'available_start_date': questions.get('available_start_date', ''),
            'willing_to_relocate': questions.get('willing_to_relocate', True),
            'remote_preference': questions.get('remote_preference', 'hybrid'),
        }
        
        return profile
    
    def update_profile(self, updates: Dict[str, Any]):
        """Update profile fields"""
        # Separate personal and questions updates
        personal_fields = [
            'first_name', 'middle_name', 'last_name', 'email', 'phone',
            'address', 'city', 'state', 'zipcode', 'country',
            'linkedin', 'github', 'website', 'ethnicity', 'gender',
            'disability_status', 'veteran_status'
        ]
        
        questions_fields = [
            'years_of_experience', 'desired_salary', 'current_ctc',
            'notice_period', 'require_visa', 'us_citizenship',
            'available_start_date', 'willing_to_relocate', 'remote_preference'
        ]
        
        personal_updates = {k: v for k, v in updates.items() if k in personal_fields}
        questions_updates = {k: v for k, v in updates.items() if k in questions_fields}
        
        if personal_updates:
            self.sync_service.update_config(ConfigType.PERSONAL, personal_updates)
        
        if questions_updates:
            self.sync_service.update_config(ConfigType.QUESTIONS, questions_updates)
    
    def get_field(self, field_name: str, default: Any = None) -> Any:
        """Get a specific profile field"""
        profile = self.get_profile()
        return profile.get(field_name, default)


# Singleton instances
_sync_service: Optional[ConfigSyncService] = None
_profile_manager: Optional[ProfileManager] = None


def get_config_sync(config_dir: str = None) -> ConfigSyncService:
    """Get or create config sync service singleton"""
    global _sync_service
    if _sync_service is None:
        _sync_service = ConfigSyncService(config_dir)
    return _sync_service


def get_profile_manager() -> ProfileManager:
    """Get or create profile manager singleton"""
    global _profile_manager
    if _profile_manager is None:
        _profile_manager = ProfileManager(get_config_sync())
    return _profile_manager
