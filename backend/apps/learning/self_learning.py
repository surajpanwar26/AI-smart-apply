"""
Self-Learning Answer System - Evolves and improves with each user interaction
"""
import hashlib
import re
import json
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from collections import defaultdict

from django.db import transaction
from django.utils import timezone
from django.db.models import F, Q


@dataclass
class AnswerSuggestion:
    """Suggested answer with confidence and source"""
    answer: str
    confidence: float
    source: str  # 'learned', 'profile', 'pattern', 'ai'
    question_hash: str = ''
    times_used: int = 0
    last_used: Optional[datetime] = None


class SelfLearningSystem:
    """
    Main self-learning system that evolves with user interactions.
    
    Features:
    - Learns from every form submission
    - Improves answer confidence over time
    - Detects patterns in questions
    - Adapts to different platforms (LinkedIn, Indeed, etc.)
    - Exports/imports learned data
    """
    
    # Question type patterns for automatic categorization
    QUESTION_PATTERNS = {
        'name': [r'(first|last|full|middle)\s*name', r'your\s+name', r'legal\s+name'],
        'email': [r'email\s*(address)?', r'e-mail'],
        'phone': [r'phone\s*(number)?', r'mobile', r'contact\s*number', r'telephone'],
        'address': [r'(street|home)\s*address', r'address\s*line'],
        'city': [r'\bcity\b', r'current\s*city', r'location'],
        'state': [r'\bstate\b', r'province', r'region'],
        'zipcode': [r'zip\s*(code)?', r'postal\s*code', r'pincode'],
        'country': [r'\bcountry\b', r'nation'],
        'linkedin': [r'linkedin', r'linked\s*in'],
        'github': [r'github', r'git\s*hub'],
        'portfolio': [r'portfolio', r'personal\s*site', r'website'],
        'experience_years': [r'years?\s*(of)?\s*experience', r'how\s+many\s+years'],
        'salary': [r'salary', r'compensation', r'expected\s*ctc', r'desired\s*pay'],
        'current_ctc': [r'current\s*(salary|ctc)', r'present\s*(salary|ctc)'],
        'notice_period': [r'notice\s*period', r'joining\s*time'],
        'visa': [r'visa', r'sponsorship', r'work\s*authorization'],
        'relocation': [r'relocat', r'willing\s*to\s*move'],
        'remote': [r'remote', r'work\s*from\s*home', r'hybrid', r'on-?site'],
        'education': [r'education', r'degree', r'qualification', r'university', r'college'],
        'gender': [r'\bgender\b', r'\bsex\b'],
        'ethnicity': [r'ethnic', r'race', r'origin'],
        'veteran': [r'veteran', r'military', r'armed\s*forces'],
        'disability': [r'disabilit', r'accommodation'],
        'cover_letter': [r'cover\s*letter', r'why\s*this\s*(job|company|role)'],
        'availability': [r'availab', r'start\s*date', r'when\s*can\s*you\s*(start|join)'],
    }
    
    # Profile field mappings
    PROFILE_MAPPINGS = {
        'name': 'full_name',
        'first_name': 'first_name',
        'last_name': 'last_name',
        'email': 'email',
        'phone': 'phone_number',
        'address': 'street',
        'city': 'city',
        'state': 'state',
        'zipcode': 'zipcode',
        'country': 'country',
        'linkedin': 'linkedin_url',
        'github': 'github_url',
        'portfolio': 'portfolio_url',
        'experience_years': 'years_of_experience',
        'salary': 'desired_salary',
        'current_ctc': 'current_salary',
        'notice_period': 'notice_period_days',
        'visa': 'requires_visa_sponsorship',
        'gender': 'gender',
        'ethnicity': 'ethnicity',
        'veteran': 'veteran_status',
        'disability': 'disability_status',
    }
    
    def __init__(self, user):
        self.user = user
        self._profile_cache = None
        self._answers_cache = None
        self._patterns_cache = None
    
    def normalize_question(self, question: str) -> str:
        """Normalize question text for matching"""
        # Lowercase and strip
        normalized = question.lower().strip()
        # Remove extra whitespace
        normalized = re.sub(r'\s+', ' ', normalized)
        # Remove common prefixes
        prefixes = ['please', 'kindly', 'enter', 'provide', 'what is', 'what are']
        for prefix in prefixes:
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix):].strip()
        # Remove punctuation at end
        normalized = re.sub(r'[?:.,!]+$', '', normalized)
        return normalized
    
    def compute_question_hash(self, question: str) -> str:
        """Compute hash for quick lookup"""
        normalized = self.normalize_question(question)
        return hashlib.sha256(normalized.encode()).hexdigest()[:32]
    
    def detect_question_type(self, question: str) -> Optional[str]:
        """Detect the type of question based on patterns"""
        normalized = self.normalize_question(question)
        
        for q_type, patterns in self.QUESTION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, normalized, re.IGNORECASE):
                    return q_type
        
        return None
    
    def extract_keywords(self, question: str) -> List[str]:
        """Extract meaningful keywords from question"""
        # Remove common words
        stop_words = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'your', 'you', 'my', 'me', 'i', 'we', 'our', 'their', 'this',
            'that', 'these', 'those', 'what', 'which', 'who', 'whom',
            'please', 'kindly', 'enter', 'provide', 'fill', 'select',
            'do', 'does', 'did', 'have', 'has', 'had', 'will', 'would',
            'can', 'could', 'should', 'may', 'might', 'must', 'shall'
        }
        
        # Extract words
        words = re.findall(r'\b[a-zA-Z]{2,}\b', question.lower())
        
        # Filter stop words and return unique
        keywords = list(set(w for w in words if w not in stop_words))
        return keywords
    
    def get_answer_from_profile(self, question_type: str) -> Optional[str]:
        """Get answer from user profile based on question type"""
        if self._profile_cache is None:
            from .models import UserProfile
            try:
                profile = UserProfile.objects.get(user=self.user)
                self._profile_cache = profile.to_config_dict()
            except UserProfile.DoesNotExist:
                self._profile_cache = {}
        
        field_name = self.PROFILE_MAPPINGS.get(question_type)
        if field_name and field_name in self._profile_cache:
            value = self._profile_cache[field_name]
            if value:
                return str(value)
        
        return None
    
    def get_learned_answer(self, question: str) -> Optional[AnswerSuggestion]:
        """Get answer from learned answers database"""
        from .models import LearnedAnswer
        
        question_hash = self.compute_question_hash(question)
        
        # Try exact match first
        try:
            answer = LearnedAnswer.objects.get(
                user=self.user,
                question_hash=question_hash
            )
            return AnswerSuggestion(
                answer=answer.answer_value,
                confidence=answer.confidence,
                source='learned',
                question_hash=question_hash,
                times_used=answer.times_used,
                last_used=answer.last_used
            )
        except LearnedAnswer.DoesNotExist:
            pass
        
        return None
    
    def get_similar_answers(self, question: str, threshold: float = 0.75) -> List[AnswerSuggestion]:
        """Get answers from similar questions using semantic similarity"""
        from .models import LearnedAnswer
        from .engine import LearningEngine
        
        # Get all learned answers for this user
        learned = LearnedAnswer.objects.filter(user=self.user).values(
            'question_text', 'answer_value', 'question_hash', 'times_used', 'confidence'
        )
        
        if not learned:
            return []
        
        engine = LearningEngine()
        similar = engine.find_similar_questions(
            question,
            list(learned),
            threshold=threshold
        )
        
        return [
            AnswerSuggestion(
                answer=s.answer_value,
                confidence=s.similarity_score * 0.9,  # Slightly lower confidence for similar
                source='learned',
                question_hash=s.question_hash,
                times_used=s.times_used
            )
            for s in similar
        ]
    
    def suggest_answer(self, question: str, context: Dict = None) -> Optional[AnswerSuggestion]:
        """
        Get the best answer suggestion for a question.
        
        Priority:
        1. Exact learned answer (highest confidence)
        2. Profile-based answer
        3. Similar question answer
        4. AI-generated answer (if enabled)
        """
        context = context or {}
        
        # 1. Try exact learned answer
        learned = self.get_learned_answer(question)
        if learned and learned.confidence >= 0.8:
            return learned
        
        # 2. Try profile-based answer
        question_type = self.detect_question_type(question)
        if question_type:
            profile_answer = self.get_answer_from_profile(question_type)
            if profile_answer:
                return AnswerSuggestion(
                    answer=profile_answer,
                    confidence=0.95,
                    source='profile'
                )
        
        # 3. Try similar answers
        similar = self.get_similar_answers(question)
        if similar:
            return similar[0]  # Best match
        
        # 4. Return learned answer even with lower confidence
        if learned:
            return learned
        
        return None
    
    @transaction.atomic
    def learn_answer(
        self,
        question: str,
        answer: str,
        context: Dict = None,
        source: str = 'human_input'
    ) -> bool:
        """
        Learn a new answer or update existing one.
        
        Args:
            question: The question text
            answer: The answer provided
            context: Additional context (platform, company, job_title)
            source: Source of the answer
        
        Returns:
            True if new answer was learned, False if existing was updated
        """
        from .models import LearnedAnswer, EvolutionLog
        
        context = context or {}
        question_hash = self.compute_question_hash(question)
        keywords = self.extract_keywords(question)
        question_type = self.detect_question_type(question)
        
        # Try to find existing answer
        answer_obj, created = LearnedAnswer.objects.update_or_create(
            user=self.user,
            question_hash=question_hash,
            defaults={
                'question_text': question,
                'question_normalized': self.normalize_question(question),
                'question_keywords': keywords,
                'question_context': context,
                'answer_value': answer,
                'canonical_field': question_type or '',
                'source': source,
            }
        )
        
        if not created:
            # Update existing - increase confidence if same answer
            if answer_obj.answer_value == answer:
                answer_obj.confidence = min(1.0, answer_obj.confidence + 0.05)
                answer_obj.times_used = F('times_used') + 1
            else:
                # Different answer - user corrected
                answer_obj.answer_value = answer
                answer_obj.confidence = 0.85  # Reset to medium-high
                answer_obj.times_modified = F('times_modified') + 1
            
            answer_obj.last_used = timezone.now()
            answer_obj.save()
        
        # Log the evolution
        EvolutionLog.objects.create(
            user=self.user,
            event_type='answer_learned' if created else 'answer_updated',
            event_description=f"{'Learned' if created else 'Updated'} answer for: {question[:100]}",
            event_data={
                'question_hash': question_hash,
                'question_type': question_type,
                'answer_preview': answer[:100],
                'context': context
            },
            questions_affected=1
        )
        
        return created
    
    def record_answer_usage(self, question_hash: str, was_successful: bool, was_modified: bool = False):
        """Record that an answer was used in a form submission"""
        from .models import LearnedAnswer
        
        try:
            answer = LearnedAnswer.objects.get(user=self.user, question_hash=question_hash)
            answer.record_usage(was_successful, was_modified)
        except LearnedAnswer.DoesNotExist:
            pass
    
    def bulk_learn_from_session(self, session_data: Dict) -> int:
        """
        Learn from a complete form submission session.
        
        Args:
            session_data: Dictionary with question-answer pairs and context
        
        Returns:
            Number of new answers learned
        """
        questions = session_data.get('questions', [])
        context = {
            'platform': session_data.get('platform', ''),
            'company': session_data.get('company', ''),
            'job_title': session_data.get('job_title', ''),
        }
        
        new_learned = 0
        for qa in questions:
            question = qa.get('question', '')
            answer = qa.get('answer', '')
            if question and answer:
                if self.learn_answer(question, answer, context):
                    new_learned += 1
        
        return new_learned
    
    def export_learned_data(self) -> Dict:
        """Export all learned data for backup or transfer"""
        from .models import LearnedAnswer
        
        answers = LearnedAnswer.objects.filter(user=self.user)
        
        export_data = {
            '_description': 'AI Smart Apply - Learned Answers Export',
            '_exported_at': timezone.now().isoformat(),
            '_version': '1.0',
            'text_answers': {},
            'select_answers': {},
            'radio_answers': {},
            'textarea_answers': {},
            'checkbox_answers': {},
        }
        
        for answer in answers:
            q_type = answer.question_type if hasattr(answer, 'question_type') else 'text'
            category = f'{q_type}_answers' if f'{q_type}_answers' in export_data else 'text_answers'
            
            export_data[category][answer.question_hash] = {
                'question': answer.question_text,
                'answer': answer.answer_value,
                'confidence': answer.confidence,
                'times_used': answer.times_used,
            }
        
        return export_data
    
    def import_learned_data(self, import_data: Dict) -> Tuple[int, int]:
        """
        Import learned data from backup.
        
        Returns:
            Tuple of (new_imported, updated)
        """
        new_imported = 0
        updated = 0
        
        for category in ['text_answers', 'select_answers', 'radio_answers', 
                         'textarea_answers', 'checkbox_answers']:
            answers = import_data.get(category, {})
            for q_hash, data in answers.items():
                question = data.get('question', '')
                answer = data.get('answer', '')
                if question and answer:
                    if self.learn_answer(question, answer, source='imported'):
                        new_imported += 1
                    else:
                        updated += 1
        
        return new_imported, updated
    
    def get_learning_stats(self) -> Dict:
        """Get statistics about learning progress"""
        from .models import LearnedAnswer, EvolutionLog
        
        answers = LearnedAnswer.objects.filter(user=self.user)
        
        # Confidence distribution
        high_confidence = answers.filter(confidence__gte=0.9).count()
        medium_confidence = answers.filter(confidence__gte=0.7, confidence__lt=0.9).count()
        low_confidence = answers.filter(confidence__lt=0.7).count()
        
        # Recent activity
        week_ago = timezone.now() - timedelta(days=7)
        recent_learned = answers.filter(created_at__gte=week_ago).count()
        recent_used = answers.filter(last_used__gte=week_ago).count()
        
        # Evolution
        evolutions = EvolutionLog.objects.filter(user=self.user, created_at__gte=week_ago).count()
        
        return {
            'total_answers': answers.count(),
            'confidence_distribution': {
                'high': high_confidence,
                'medium': medium_confidence,
                'low': low_confidence,
            },
            'recent_activity': {
                'new_answers_week': recent_learned,
                'answers_used_week': recent_used,
                'evolutions_week': evolutions,
            },
            'most_used': list(answers.order_by('-times_used')[:5].values(
                'question_text', 'answer_value', 'times_used'
            )),
        }


class ConfigManager:
    """
    Manages configuration files for form filling.
    Syncs with database and allows import/export.
    """
    
    def __init__(self, user):
        self.user = user
    
    def load_from_files(self, config_path: str) -> Dict:
        """Load configuration from Python config files"""
        import importlib.util
        
        config = {}
        
        # Load personals.py
        personals_path = f"{config_path}/personals.py"
        try:
            spec = importlib.util.spec_from_file_location("personals", personals_path)
            personals = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(personals)
            
            for attr in dir(personals):
                if not attr.startswith('_'):
                    config[attr] = getattr(personals, attr)
        except Exception as e:
            print(f"Error loading personals.py: {e}")
        
        # Load questions.py
        questions_path = f"{config_path}/questions.py"
        try:
            spec = importlib.util.spec_from_file_location("questions", questions_path)
            questions = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(questions)
            
            for attr in dir(questions):
                if not attr.startswith('_'):
                    config[attr] = getattr(questions, attr)
        except Exception as e:
            print(f"Error loading questions.py: {e}")
        
        return config
    
    def sync_to_profile(self, config: Dict) -> bool:
        """Sync loaded config to user profile"""
        from .models import UserProfile
        
        profile, created = UserProfile.objects.get_or_create(user=self.user)
        
        # Map config keys to profile fields
        mappings = {
            'first_name': 'first_name',
            'middle_name': 'middle_name',
            'last_name': 'last_name',
            'phone_number': 'phone_number',
            'current_city': 'city',
            'street': 'street',
            'state': 'state',
            'zipcode': 'zipcode',
            'country': 'country',
            'ethnicity': 'ethnicity',
            'gender': 'gender',
            'disability_status': 'disability_status',
            'veteran_status': 'veteran_status',
            'years_of_experience': 'years_of_experience',
            'require_visa': 'requires_visa_sponsorship',
            'us_citizenship': 'citizenship_status',
            'desired_salary': 'desired_salary',
            'current_ctc': 'current_salary',
            'notice_period': 'notice_period_days',
            'linkedIn': 'linkedin_url',
            'website': 'portfolio_url',
        }
        
        for config_key, profile_field in mappings.items():
            if config_key in config and hasattr(profile, profile_field):
                value = config[config_key]
                
                # Handle special cases
                if profile_field == 'requires_visa_sponsorship':
                    value = str(value).lower() == 'yes'
                elif profile_field in ['desired_salary', 'current_salary', 'notice_period_days', 'years_of_experience']:
                    try:
                        value = int(value) if value else None
                    except (ValueError, TypeError):
                        value = None
                
                if value is not None:
                    setattr(profile, profile_field, value)
        
        profile.save()
        return True
    
    def export_to_config_format(self) -> str:
        """Export profile as Python config file format"""
        from .models import UserProfile
        
        try:
            profile = UserProfile.objects.get(user=self.user)
        except UserProfile.DoesNotExist:
            return "# No profile found"
        
        config_str = '''# Personal Information Configuration
# Generated by AI Smart Apply

# Basic Information
first_name = "{first_name}"
middle_name = "{middle_name}"
last_name = "{last_name}"

# Contact Information
phone_number = "{phone_number}"

# Location Information
current_city = "{city}"
street = "{street}"
state = "{state}"
zipcode = "{zipcode}"
country = "{country}"

# Demographic Information
ethnicity = "{ethnicity}"
gender = "{gender}"
disability_status = "{disability_status}"
veteran_status = "{veteran_status}"

# Professional Information
years_of_experience = "{years_of_experience}"
desired_salary = {desired_salary}
current_ctc = {current_salary}
notice_period = {notice_period_days}
require_visa = "{require_visa}"
us_citizenship = "{citizenship_status}"

# Links
linkedIn = "{linkedin_url}"
website = "{portfolio_url}"
github = "{github_url}"
'''.format(
            first_name=profile.first_name,
            middle_name=profile.middle_name,
            last_name=profile.last_name,
            phone_number=profile.phone_number,
            city=profile.city,
            street=profile.street,
            state=profile.state,
            zipcode=profile.zipcode,
            country=profile.country,
            ethnicity=profile.ethnicity,
            gender=profile.gender,
            disability_status=profile.disability_status,
            veteran_status=profile.veteran_status,
            years_of_experience=profile.years_of_experience,
            desired_salary=profile.desired_salary or 0,
            current_salary=profile.current_salary or 0,
            notice_period_days=profile.notice_period_days,
            require_visa='Yes' if profile.requires_visa_sponsorship else 'No',
            citizenship_status=profile.citizenship_status,
            linkedin_url=profile.linkedin_url,
            portfolio_url=profile.portfolio_url,
            github_url=profile.github_url,
        )
        
        return config_str
