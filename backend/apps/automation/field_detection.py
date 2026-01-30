"""
Form Field Detection Engine - Intelligent form field identification and mapping.
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from django.conf import settings


class FieldType(Enum):
    TEXT = 'text'
    TEXTAREA = 'textarea'
    EMAIL = 'email'
    PHONE = 'phone'
    URL = 'url'
    NUMBER = 'number'
    DATE = 'date'
    SELECT = 'select'
    RADIO = 'radio'
    CHECKBOX = 'checkbox'
    FILE = 'file'
    HIDDEN = 'hidden'


class CanonicalField(Enum):
    NAME = 'name'
    FIRST_NAME = 'first_name'
    LAST_NAME = 'last_name'
    EMAIL = 'email'
    PHONE = 'phone'
    LOCATION = 'location'
    CITY = 'city'
    STATE = 'state'
    COUNTRY = 'country'
    ZIP_CODE = 'zip_code'
    LINKEDIN = 'linkedin'
    GITHUB = 'github'
    PORTFOLIO = 'portfolio'
    WEBSITE = 'website'
    RESUME_UPLOAD = 'resume_upload'
    COVER_LETTER_UPLOAD = 'cover_letter_upload'
    COVER_LETTER_TEXT = 'cover_letter_text'
    WORK_AUTHORIZATION = 'work_authorization'
    VISA_SPONSORSHIP = 'visa_sponsorship'
    SALARY_EXPECTATION = 'salary_expectation'
    START_DATE = 'start_date'
    YEARS_EXPERIENCE = 'years_experience'
    EDUCATION_LEVEL = 'education_level'
    CURRENT_COMPANY = 'current_company'
    CURRENT_TITLE = 'current_title'
    REFERRAL = 'referral'
    HOW_HEARD = 'how_heard'
    VETERAN_STATUS = 'veteran_status'
    DISABILITY_STATUS = 'disability_status'
    GENDER = 'gender'
    ETHNICITY = 'ethnicity'
    CUSTOM = 'custom'


@dataclass
class DetectedField:
    """A detected form field with all relevant information."""
    element_id: str
    selector: str
    field_type: FieldType
    canonical_field: Optional[CanonicalField]
    label: str
    placeholder: str
    name_attr: str
    aria_label: str
    required: bool
    options: List[str]  # For select/radio/checkbox
    confidence: float
    detection_reasons: List[str]


# Field detection patterns
FIELD_PATTERNS = {
    CanonicalField.FIRST_NAME: {
        'labels': [
            r'first\s*name',
            r'given\s*name',
            r'forename',
        ],
        'names': [
            r'first[-_]?name',
            r'fname',
            r'given[-_]?name',
        ],
        'placeholders': [
            r'first\s*name',
            r'given\s*name',
        ]
    },
    CanonicalField.LAST_NAME: {
        'labels': [
            r'last\s*name',
            r'family\s*name',
            r'surname',
        ],
        'names': [
            r'last[-_]?name',
            r'lname',
            r'surname',
            r'family[-_]?name',
        ],
        'placeholders': [
            r'last\s*name',
            r'family\s*name',
            r'surname',
        ]
    },
    CanonicalField.NAME: {
        'labels': [
            r'^name$',
            r'full\s*name',
            r'your\s*name',
            r'legal\s*name',
        ],
        'names': [
            r'^name$',
            r'full[-_]?name',
            r'candidate[-_]?name',
        ],
        'placeholders': [
            r'full\s*name',
            r'your\s*name',
            r'^name$',
        ]
    },
    CanonicalField.EMAIL: {
        'labels': [
            r'e?-?mail',
            r'email\s*address',
        ],
        'names': [
            r'e?-?mail',
            r'email[-_]?address',
        ],
        'placeholders': [
            r'e?-?mail',
            r'your\s*email',
        ],
        'input_types': ['email']
    },
    CanonicalField.PHONE: {
        'labels': [
            r'phone',
            r'telephone',
            r'mobile',
            r'cell',
            r'contact\s*number',
        ],
        'names': [
            r'phone',
            r'telephone',
            r'mobile',
            r'cell',
        ],
        'placeholders': [
            r'phone',
            r'\(\d{3}\)',  # (123) format
        ],
        'input_types': ['tel']
    },
    CanonicalField.LINKEDIN: {
        'labels': [
            r'linkedin',
            r'linked\s*in',
        ],
        'names': [
            r'linkedin',
        ],
        'placeholders': [
            r'linkedin\.com',
            r'linkedin\s*url',
            r'linkedin\s*profile',
        ]
    },
    CanonicalField.GITHUB: {
        'labels': [
            r'github',
            r'git\s*hub',
        ],
        'names': [
            r'github',
        ],
        'placeholders': [
            r'github\.com',
            r'github\s*url',
        ]
    },
    CanonicalField.PORTFOLIO: {
        'labels': [
            r'portfolio',
            r'personal\s*website',
            r'personal\s*site',
        ],
        'names': [
            r'portfolio',
            r'website',
        ],
        'placeholders': [
            r'portfolio',
            r'your\s*website',
        ]
    },
    CanonicalField.RESUME_UPLOAD: {
        'labels': [
            r'resume',
            r'cv',
            r'curriculum\s*vitae',
            r'upload.*resume',
            r'attach.*resume',
        ],
        'names': [
            r'resume',
            r'cv',
        ],
        'accept_types': ['.pdf', '.doc', '.docx']
    },
    CanonicalField.COVER_LETTER_UPLOAD: {
        'labels': [
            r'cover\s*letter',
            r'covering\s*letter',
        ],
        'names': [
            r'cover[-_]?letter',
        ],
        'accept_types': ['.pdf', '.doc', '.docx']
    },
    CanonicalField.COVER_LETTER_TEXT: {
        'labels': [
            r'cover\s*letter',
            r'why\s*(are\s*you|do\s*you\s*want)',
            r'tell\s*us\s*about',
            r'introduce\s*yourself',
        ],
        'field_types': [FieldType.TEXTAREA]
    },
    CanonicalField.LOCATION: {
        'labels': [
            r'location',
            r'address',
            r'where\s*(are\s*you|do\s*you)\s*located',
        ],
        'names': [
            r'location',
            r'address',
        ],
    },
    CanonicalField.CITY: {
        'labels': [r'^city$', r'city\s*name'],
        'names': [r'^city$'],
    },
    CanonicalField.STATE: {
        'labels': [r'^state$', r'province', r'state/province'],
        'names': [r'^state$', r'province'],
    },
    CanonicalField.COUNTRY: {
        'labels': [r'^country$', r'nation'],
        'names': [r'^country$', r'nation'],
    },
    CanonicalField.ZIP_CODE: {
        'labels': [r'zip', r'postal', r'postcode', r'zip\s*code'],
        'names': [r'zip', r'postal', r'postcode'],
    },
    CanonicalField.WORK_AUTHORIZATION: {
        'labels': [
            r'work\s*authorization',
            r'authorized\s*to\s*work',
            r'legally\s*authorized',
            r'eligible\s*to\s*work',
            r'right\s*to\s*work',
        ],
    },
    CanonicalField.VISA_SPONSORSHIP: {
        'labels': [
            r'visa\s*sponsor',
            r'sponsorship',
            r'require.*visa',
            r'need.*sponsorship',
        ],
    },
    CanonicalField.SALARY_EXPECTATION: {
        'labels': [
            r'salary',
            r'compensation',
            r'pay\s*expectation',
            r'desired\s*salary',
            r'expected\s*salary',
        ],
    },
    CanonicalField.START_DATE: {
        'labels': [
            r'start\s*date',
            r'available\s*to\s*start',
            r'when\s*can\s*you\s*start',
            r'earliest\s*start',
        ],
    },
    CanonicalField.YEARS_EXPERIENCE: {
        'labels': [
            r'years?\s*(of\s*)?experience',
            r'experience\s*level',
            r'how\s*many\s*years',
        ],
    },
    CanonicalField.CURRENT_COMPANY: {
        'labels': [
            r'current\s*(employer|company)',
            r'present\s*(employer|company)',
        ],
    },
    CanonicalField.CURRENT_TITLE: {
        'labels': [
            r'current\s*(title|position|role)',
            r'present\s*(title|position|role)',
            r'job\s*title',
        ],
    },
    CanonicalField.HOW_HEARD: {
        'labels': [
            r'how\s*did\s*you\s*(hear|learn|find)',
            r'where\s*did\s*you\s*(hear|learn|find)',
            r'source',
        ],
    },
    CanonicalField.REFERRAL: {
        'labels': [
            r'referr(al|ed)',
            r'who\s*referred',
            r'employee\s*referral',
        ],
    },
    # EEO/Demographic fields (sensitive)
    CanonicalField.VETERAN_STATUS: {
        'labels': [
            r'veteran',
            r'military',
            r'served\s*in',
        ],
    },
    CanonicalField.DISABILITY_STATUS: {
        'labels': [
            r'disability',
            r'disabled',
            r'accommodation',
        ],
    },
    CanonicalField.GENDER: {
        'labels': [
            r'^gender$',
            r'^sex$',
            r'gender\s*identity',
        ],
    },
    CanonicalField.ETHNICITY: {
        'labels': [
            r'ethnicity',
            r'race',
            r'ethnic\s*background',
        ],
    },
}

# Sensitive fields that require explicit human approval
SENSITIVE_FIELDS = {
    CanonicalField.WORK_AUTHORIZATION,
    CanonicalField.VISA_SPONSORSHIP,
    CanonicalField.VETERAN_STATUS,
    CanonicalField.DISABILITY_STATUS,
    CanonicalField.GENDER,
    CanonicalField.ETHNICITY,
    CanonicalField.SALARY_EXPECTATION,
}


class FieldDetectionEngine:
    """
    Engine for detecting and classifying form fields.
    Uses semantic analysis, DOM heuristics, and pattern matching.
    """
    
    def __init__(self):
        self.confidence_threshold = settings.AUTOMATION_CONFIDENCE_THRESHOLD
    
    def detect_field(self, field_data: Dict) -> DetectedField:
        """
        Detect the canonical type of a form field.
        
        Args:
            field_data: Dict containing field attributes from the browser
                - id: Element ID
                - name: Name attribute
                - type: Input type
                - label: Associated label text
                - placeholder: Placeholder text
                - aria_label: ARIA label
                - required: Whether field is required
                - options: Options for select/radio/checkbox
                - surrounding_text: Text around the field
        
        Returns:
            DetectedField with classification and confidence
        """
        # Extract field data
        element_id = field_data.get('id', '')
        name_attr = field_data.get('name', '')
        input_type = field_data.get('type', 'text')
        label = field_data.get('label', '')
        placeholder = field_data.get('placeholder', '')
        aria_label = field_data.get('aria_label', '')
        required = field_data.get('required', False)
        options = field_data.get('options', [])
        
        # Determine field type
        field_type = self._determine_field_type(input_type, field_data)
        
        # Build search text from all available sources
        search_text = ' '.join([
            label, placeholder, aria_label, name_attr, element_id
        ]).lower()
        
        # Try to match against canonical fields
        canonical_field, confidence, reasons = self._match_canonical_field(
            search_text,
            name_attr,
            input_type,
            field_type,
            field_data
        )
        
        # Build selector
        selector = self._build_selector(field_data)
        
        return DetectedField(
            element_id=element_id,
            selector=selector,
            field_type=field_type,
            canonical_field=canonical_field,
            label=label,
            placeholder=placeholder,
            name_attr=name_attr,
            aria_label=aria_label,
            required=required,
            options=options,
            confidence=confidence,
            detection_reasons=reasons
        )
    
    def _determine_field_type(self, input_type: str, field_data: Dict) -> FieldType:
        """Determine the field type from input type and other attributes."""
        type_mapping = {
            'text': FieldType.TEXT,
            'email': FieldType.EMAIL,
            'tel': FieldType.PHONE,
            'url': FieldType.URL,
            'number': FieldType.NUMBER,
            'date': FieldType.DATE,
            'file': FieldType.FILE,
            'hidden': FieldType.HIDDEN,
            'checkbox': FieldType.CHECKBOX,
            'radio': FieldType.RADIO,
        }
        
        # Check if it's a textarea
        if field_data.get('tag_name', '').lower() == 'textarea':
            return FieldType.TEXTAREA
        
        # Check if it's a select
        if field_data.get('tag_name', '').lower() == 'select':
            return FieldType.SELECT
        
        return type_mapping.get(input_type.lower(), FieldType.TEXT)
    
    def _match_canonical_field(
        self,
        search_text: str,
        name_attr: str,
        input_type: str,
        field_type: FieldType,
        field_data: Dict
    ) -> Tuple[Optional[CanonicalField], float, List[str]]:
        """
        Match the field against canonical field patterns.
        Returns (canonical_field, confidence, reasons).
        """
        best_match = None
        best_confidence = 0.0
        best_reasons = []
        
        for canonical_field, patterns in FIELD_PATTERNS.items():
            confidence, reasons = self._calculate_match_confidence(
                canonical_field, patterns, search_text, name_attr, 
                input_type, field_type, field_data
            )
            
            if confidence > best_confidence:
                best_confidence = confidence
                best_match = canonical_field
                best_reasons = reasons
        
        # If confidence is too low, mark as custom
        if best_confidence < 0.4:
            return CanonicalField.CUSTOM, best_confidence, ['No confident match found']
        
        return best_match, best_confidence, best_reasons
    
    def _calculate_match_confidence(
        self,
        canonical_field: CanonicalField,
        patterns: Dict,
        search_text: str,
        name_attr: str,
        input_type: str,
        field_type: FieldType,
        field_data: Dict
    ) -> Tuple[float, List[str]]:
        """Calculate confidence score for a specific canonical field match."""
        score = 0.0
        reasons = []
        
        # Check label patterns
        label_patterns = patterns.get('labels', [])
        for pattern in label_patterns:
            if re.search(pattern, search_text, re.IGNORECASE):
                score += 0.4
                reasons.append(f"Label matches pattern: {pattern}")
                break
        
        # Check name attribute patterns
        name_patterns = patterns.get('names', [])
        for pattern in name_patterns:
            if re.search(pattern, name_attr, re.IGNORECASE):
                score += 0.3
                reasons.append(f"Name attribute matches: {pattern}")
                break
        
        # Check placeholder patterns
        placeholder_patterns = patterns.get('placeholders', [])
        placeholder = field_data.get('placeholder', '')
        for pattern in placeholder_patterns:
            if re.search(pattern, placeholder, re.IGNORECASE):
                score += 0.2
                reasons.append(f"Placeholder matches: {pattern}")
                break
        
        # Check input type
        expected_types = patterns.get('input_types', [])
        if expected_types and input_type in expected_types:
            score += 0.1
            reasons.append(f"Input type matches: {input_type}")
        
        # Check field type
        expected_field_types = patterns.get('field_types', [])
        if expected_field_types and field_type in expected_field_types:
            score += 0.1
            reasons.append(f"Field type matches: {field_type.value}")
        
        # Check file accept types
        accept_types = patterns.get('accept_types', [])
        if accept_types and field_type == FieldType.FILE:
            accept_attr = field_data.get('accept', '')
            if any(t in accept_attr for t in accept_types):
                score += 0.1
                reasons.append("File accept type matches")
        
        return min(score, 1.0), reasons
    
    def _build_selector(self, field_data: Dict) -> str:
        """Build a CSS selector for the field."""
        element_id = field_data.get('id', '')
        name_attr = field_data.get('name', '')
        tag_name = field_data.get('tag_name', 'input').lower()
        
        # Prefer ID
        if element_id:
            return f"#{element_id}"
        
        # Fall back to name
        if name_attr:
            return f"{tag_name}[name='{name_attr}']"
        
        # Use data attribute if available
        data_id = field_data.get('data_id', '')
        if data_id:
            return f"{tag_name}[data-id='{data_id}']"
        
        # Last resort: use index
        return field_data.get('xpath', '')
    
    def is_sensitive_field(self, canonical_field: CanonicalField) -> bool:
        """Check if a field is sensitive and requires human approval."""
        return canonical_field in SENSITIVE_FIELDS
    
    def get_field_value(
        self,
        detected_field: DetectedField,
        user_data: Dict,
        learned_answers: Dict
    ) -> Tuple[Optional[str], float, str]:
        """
        Get the value to fill for a detected field.
        
        Returns: (value, confidence, source)
        """
        canonical = detected_field.canonical_field
        
        if canonical is None or canonical == CanonicalField.CUSTOM:
            # Check learned answers for similar questions
            similar_answer = self._find_similar_answer(
                detected_field.label,
                learned_answers
            )
            if similar_answer:
                return similar_answer['value'], similar_answer['confidence'], 'learned'
            return None, 0.0, 'unknown'
        
        # Map canonical fields to user data
        field_mapping = {
            CanonicalField.FIRST_NAME: user_data.get('first_name'),
            CanonicalField.LAST_NAME: user_data.get('last_name'),
            CanonicalField.NAME: user_data.get('full_name') or 
                f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip(),
            CanonicalField.EMAIL: user_data.get('email'),
            CanonicalField.PHONE: user_data.get('phone'),
            CanonicalField.LINKEDIN: user_data.get('linkedin_url'),
            CanonicalField.GITHUB: user_data.get('github_url'),
            CanonicalField.PORTFOLIO: user_data.get('portfolio_url'),
            CanonicalField.LOCATION: user_data.get('location'),
            CanonicalField.CITY: user_data.get('city'),
            CanonicalField.STATE: user_data.get('state'),
            CanonicalField.COUNTRY: user_data.get('country'),
            CanonicalField.ZIP_CODE: user_data.get('zip_code'),
            CanonicalField.CURRENT_COMPANY: user_data.get('current_company'),
            CanonicalField.CURRENT_TITLE: user_data.get('current_title'),
            CanonicalField.YEARS_EXPERIENCE: user_data.get('years_experience'),
        }
        
        value = field_mapping.get(canonical)
        
        if value:
            # High confidence for direct user data
            confidence = detected_field.confidence * 0.95
            return str(value), confidence, 'user_profile'
        
        # Check learned answers
        learned = learned_answers.get(canonical.value)
        if learned:
            return learned['value'], learned['confidence'], 'learned'
        
        return None, 0.0, 'no_data'
    
    def _find_similar_answer(
        self,
        question_text: str,
        learned_answers: Dict
    ) -> Optional[Dict]:
        """Find a similar previously answered question."""
        # This would use semantic similarity in production
        # For now, use simple keyword matching
        question_lower = question_text.lower()
        
        for key, answer_data in learned_answers.items():
            if isinstance(answer_data, dict) and 'question' in answer_data:
                if self._questions_similar(question_lower, answer_data['question'].lower()):
                    return answer_data
        
        return None
    
    def _questions_similar(self, q1: str, q2: str, threshold: float = 0.7) -> bool:
        """Check if two questions are similar."""
        # Simple word overlap similarity
        words1 = set(q1.split())
        words2 = set(q2.split())
        
        if not words1 or not words2:
            return False
        
        overlap = len(words1 & words2)
        similarity = overlap / max(len(words1), len(words2))
        
        return similarity >= threshold
