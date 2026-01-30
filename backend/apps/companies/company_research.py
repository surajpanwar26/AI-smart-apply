"""
Company Research & Intelligence System
Automated company research for better applications and interview prep
"""
import os
import json
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class CompanySize(Enum):
    """Company size categories"""
    STARTUP = "startup"  # 1-50
    SMALL = "small"  # 51-200
    MEDIUM = "medium"  # 201-1000
    LARGE = "large"  # 1001-5000
    ENTERPRISE = "enterprise"  # 5000+


class IndustryType(Enum):
    """Industry types"""
    TECHNOLOGY = "technology"
    HEALTHCARE = "healthcare"
    FINANCE = "finance"
    RETAIL = "retail"
    MANUFACTURING = "manufacturing"
    EDUCATION = "education"
    CONSULTING = "consulting"
    MEDIA = "media"
    NONPROFIT = "nonprofit"
    GOVERNMENT = "government"
    OTHER = "other"


@dataclass
class CompanyProfile:
    """Company profile data"""
    id: str
    name: str
    domain: str
    industry: IndustryType
    size: CompanySize
    founded: Optional[int] = None
    headquarters: str = ""
    description: str = ""
    mission: str = ""
    values: List[str] = field(default_factory=list)
    culture_highlights: List[str] = field(default_factory=list)
    tech_stack: List[str] = field(default_factory=list)
    benefits: List[str] = field(default_factory=list)
    glassdoor_rating: float = 0.0
    linkedin_followers: int = 0
    employee_count: int = 0
    funding_stage: str = ""
    total_funding: str = ""
    recent_news: List[Dict[str, str]] = field(default_factory=list)
    key_people: List[Dict[str, str]] = field(default_factory=list)
    competitors: List[str] = field(default_factory=list)
    interview_tips: List[str] = field(default_factory=list)
    common_interview_questions: List[str] = field(default_factory=list)
    last_updated: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'domain': self.domain,
            'industry': self.industry.value,
            'size': self.size.value,
            'founded': self.founded,
            'headquarters': self.headquarters,
            'description': self.description,
            'mission': self.mission,
            'values': self.values,
            'culture_highlights': self.culture_highlights,
            'tech_stack': self.tech_stack,
            'benefits': self.benefits,
            'glassdoor_rating': self.glassdoor_rating,
            'linkedin_followers': self.linkedin_followers,
            'employee_count': self.employee_count,
            'funding_stage': self.funding_stage,
            'total_funding': self.total_funding,
            'recent_news': self.recent_news,
            'key_people': self.key_people,
            'competitors': self.competitors,
            'interview_tips': self.interview_tips,
            'common_interview_questions': self.common_interview_questions,
            'last_updated': self.last_updated.isoformat()
        }


@dataclass
class CompanyInsight:
    """Insights about a company for application/interview"""
    company_id: str
    talking_points: List[str]
    why_work_here: List[str]
    questions_to_ask: List[str]
    potential_concerns: List[str]
    culture_fit_notes: str
    salary_range_estimate: Dict[str, Any]
    application_tips: List[str]
    generated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        return {
            'company_id': self.company_id,
            'talking_points': self.talking_points,
            'why_work_here': self.why_work_here,
            'questions_to_ask': self.questions_to_ask,
            'potential_concerns': self.potential_concerns,
            'culture_fit_notes': self.culture_fit_notes,
            'salary_range_estimate': self.salary_range_estimate,
            'application_tips': self.application_tips,
            'generated_at': self.generated_at.isoformat()
        }


class CompanyResearchSystem:
    """
    AI-powered company research and intelligence system
    Gathers and analyzes company information for better applications
    """
    
    # Well-known tech companies data (fallback)
    KNOWN_COMPANIES = {
        'google': {
            'name': 'Google',
            'domain': 'google.com',
            'industry': IndustryType.TECHNOLOGY,
            'size': CompanySize.ENTERPRISE,
            'founded': 1998,
            'headquarters': 'Mountain View, CA',
            'description': 'Multinational technology company specializing in Internet-related services and products.',
            'values': ['Innovation', 'User Focus', 'Data-Driven', 'Openness'],
            'tech_stack': ['Python', 'Go', 'Java', 'C++', 'Kubernetes', 'TensorFlow'],
            'glassdoor_rating': 4.4,
            'interview_tips': ['Focus on problem-solving', 'Know your algorithms', 'Show leadership']
        },
        'microsoft': {
            'name': 'Microsoft',
            'domain': 'microsoft.com',
            'industry': IndustryType.TECHNOLOGY,
            'size': CompanySize.ENTERPRISE,
            'founded': 1975,
            'headquarters': 'Redmond, WA',
            'description': 'Technology corporation that develops, manufactures, and supports software and services.',
            'values': ['Growth Mindset', 'Customer Obsession', 'Diversity', 'Innovation'],
            'tech_stack': ['C#', '.NET', 'Azure', 'TypeScript', 'Python'],
            'glassdoor_rating': 4.3,
            'interview_tips': ['Demonstrate growth mindset', 'Show collaboration skills']
        },
        'amazon': {
            'name': 'Amazon',
            'domain': 'amazon.com',
            'industry': IndustryType.TECHNOLOGY,
            'size': CompanySize.ENTERPRISE,
            'founded': 1994,
            'headquarters': 'Seattle, WA',
            'description': 'E-commerce, cloud computing, and technology company.',
            'values': ['Customer Obsession', 'Ownership', 'Invent and Simplify', 'Bias for Action'],
            'tech_stack': ['Java', 'Python', 'AWS', 'React', 'TypeScript'],
            'glassdoor_rating': 3.9,
            'interview_tips': ['Learn Leadership Principles', 'Use STAR method', 'Think big']
        },
        'meta': {
            'name': 'Meta',
            'domain': 'meta.com',
            'industry': IndustryType.TECHNOLOGY,
            'size': CompanySize.ENTERPRISE,
            'founded': 2004,
            'headquarters': 'Menlo Park, CA',
            'description': 'Social technology company that builds apps and technologies.',
            'values': ['Move Fast', 'Be Bold', 'Focus on Impact', 'Build Social Value'],
            'tech_stack': ['React', 'Hack', 'Python', 'C++', 'GraphQL'],
            'glassdoor_rating': 4.1,
            'interview_tips': ['Know product deeply', 'Show impact-driven thinking']
        },
        'apple': {
            'name': 'Apple',
            'domain': 'apple.com',
            'industry': IndustryType.TECHNOLOGY,
            'size': CompanySize.ENTERPRISE,
            'founded': 1976,
            'headquarters': 'Cupertino, CA',
            'description': 'Technology company that designs and develops consumer electronics and software.',
            'values': ['Innovation', 'Simplicity', 'Privacy', 'Excellence'],
            'tech_stack': ['Swift', 'Objective-C', 'Python', 'Machine Learning'],
            'glassdoor_rating': 4.2,
            'interview_tips': ['Passion for Apple products', 'Attention to detail']
        }
    }
    
    def __init__(self, config: Dict[str, Any] = None, ai_client=None):
        self.config = config or {}
        self.ai_client = ai_client
        self.company_cache: Dict[str, CompanyProfile] = {}
        self._company_counter = 0
        
        # Load cached companies
        self._load_cache()
    
    def _generate_id(self) -> str:
        """Generate unique company ID"""
        self._company_counter += 1
        return f"company_{self._company_counter}"
    
    def research_company(self, company_name: str, refresh: bool = False) -> CompanyProfile:
        """Research a company and return profile"""
        # Check cache first
        cache_key = company_name.lower().strip()
        
        if not refresh and cache_key in self.company_cache:
            cached = self.company_cache[cache_key]
            # Check if cache is still fresh (7 days)
            if datetime.now() - cached.last_updated < timedelta(days=7):
                return cached
        
        # Try to get from known companies
        profile = self._get_known_company(cache_key)
        
        if not profile:
            # Create new profile with AI research
            profile = self._research_new_company(company_name)
        
        # Cache the result
        self.company_cache[cache_key] = profile
        self._save_cache()
        
        return profile
    
    def _get_known_company(self, company_key: str) -> Optional[CompanyProfile]:
        """Get profile for known company"""
        for key, data in self.KNOWN_COMPANIES.items():
            if key in company_key or company_key in key:
                return CompanyProfile(
                    id=self._generate_id(),
                    name=data['name'],
                    domain=data['domain'],
                    industry=data['industry'],
                    size=data['size'],
                    founded=data.get('founded'),
                    headquarters=data.get('headquarters', ''),
                    description=data.get('description', ''),
                    values=data.get('values', []),
                    tech_stack=data.get('tech_stack', []),
                    glassdoor_rating=data.get('glassdoor_rating', 0),
                    interview_tips=data.get('interview_tips', [])
                )
        return None
    
    def _research_new_company(self, company_name: str) -> CompanyProfile:
        """Research a new company using AI"""
        profile = CompanyProfile(
            id=self._generate_id(),
            name=company_name,
            domain=self._guess_domain(company_name),
            industry=IndustryType.OTHER,
            size=CompanySize.MEDIUM
        )
        
        # Use AI to gather information
        if self.ai_client:
            ai_data = self._ai_research_company(company_name)
            if ai_data:
                profile.description = ai_data.get('description', '')
                profile.industry = IndustryType(ai_data.get('industry', 'other'))
                profile.values = ai_data.get('values', [])
                profile.culture_highlights = ai_data.get('culture_highlights', [])
                profile.interview_tips = ai_data.get('interview_tips', [])
        
        return profile
    
    def _guess_domain(self, company_name: str) -> str:
        """Guess company domain from name"""
        clean_name = re.sub(r'[^a-zA-Z0-9]', '', company_name.lower())
        return f"{clean_name}.com"
    
    def _ai_research_company(self, company_name: str) -> Optional[Dict[str, Any]]:
        """Use AI to research company"""
        try:
            prompt = f"""Research this company and provide information:

Company: {company_name}

Provide the following in JSON format:
1. description: Brief company description
2. industry: One of [technology, healthcare, finance, retail, manufacturing, education, consulting, media, nonprofit, government, other]
3. values: List of company values
4. culture_highlights: Key cultural aspects
5. interview_tips: Tips for interviewing at this company"""

            if hasattr(self.ai_client, 'chat') and hasattr(self.ai_client.chat, 'completions'):
                response = self.ai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": "You are a company research analyst. Provide accurate information."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3
                )
                
                content = response.choices[0].message.content
                
                # Parse JSON from response
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                    
        except Exception as e:
            logger.error(f"AI company research failed: {e}")
        
        return None
    
    def generate_insights(
        self,
        company_name: str,
        job_title: str = "",
        user_profile: Dict[str, Any] = None
    ) -> CompanyInsight:
        """Generate application/interview insights for a company"""
        profile = self.research_company(company_name)
        
        insight = CompanyInsight(
            company_id=profile.id,
            talking_points=[],
            why_work_here=[],
            questions_to_ask=[],
            potential_concerns=[],
            culture_fit_notes="",
            salary_range_estimate={},
            application_tips=[]
        )
        
        # Generate basic insights
        insight.talking_points = self._generate_talking_points(profile)
        insight.why_work_here = self._generate_why_work_here(profile)
        insight.questions_to_ask = self._generate_questions_to_ask(profile, job_title)
        insight.application_tips = profile.interview_tips.copy()
        
        # Use AI for advanced insights
        if self.ai_client and job_title:
            ai_insights = self._generate_ai_insights(profile, job_title, user_profile)
            if ai_insights:
                insight.talking_points.extend(ai_insights.get('talking_points', []))
                insight.why_work_here.extend(ai_insights.get('why_work_here', []))
                insight.questions_to_ask.extend(ai_insights.get('questions_to_ask', []))
                insight.potential_concerns = ai_insights.get('potential_concerns', [])
                insight.culture_fit_notes = ai_insights.get('culture_fit_notes', '')
                insight.salary_range_estimate = ai_insights.get('salary_range', {})
        
        return insight
    
    def _generate_talking_points(self, profile: CompanyProfile) -> List[str]:
        """Generate talking points about the company"""
        points = []
        
        if profile.values:
            points.append(f"Company values include {', '.join(profile.values[:3])}")
        
        if profile.founded:
            years = datetime.now().year - profile.founded
            points.append(f"Established company with {years}+ years of experience")
        
        if profile.tech_stack:
            points.append(f"Uses modern tech stack including {', '.join(profile.tech_stack[:3])}")
        
        if profile.glassdoor_rating > 4.0:
            points.append(f"High employee satisfaction with {profile.glassdoor_rating} Glassdoor rating")
        
        return points
    
    def _generate_why_work_here(self, profile: CompanyProfile) -> List[str]:
        """Generate reasons to work at the company"""
        reasons = []
        
        if profile.culture_highlights:
            reasons.extend(profile.culture_highlights[:2])
        
        if profile.glassdoor_rating >= 4.0:
            reasons.append("Strong employee satisfaction and culture")
        
        if profile.size == CompanySize.STARTUP:
            reasons.append("Opportunity for high impact and growth")
        elif profile.size == CompanySize.ENTERPRISE:
            reasons.append("Stability and resources of a large organization")
        
        if profile.tech_stack:
            reasons.append("Opportunity to work with cutting-edge technology")
        
        return reasons
    
    def _generate_questions_to_ask(self, profile: CompanyProfile, job_title: str) -> List[str]:
        """Generate questions to ask during interview"""
        questions = [
            "What does success look like in this role in the first 90 days?",
            "How does the team collaborate on projects?",
            "What are the biggest challenges facing the team right now?",
            "How would you describe the company culture?",
            "What opportunities are there for professional development?",
        ]
        
        if profile.values:
            questions.append(f"How do you see the value of '{profile.values[0]}' applied day-to-day?")
        
        if job_title:
            questions.append(f"What qualities make someone successful as a {job_title} here?")
        
        return questions
    
    def _generate_ai_insights(
        self,
        profile: CompanyProfile,
        job_title: str,
        user_profile: Dict[str, Any] = None
    ) -> Optional[Dict[str, Any]]:
        """Generate AI-powered insights"""
        try:
            user_context = ""
            if user_profile:
                user_context = f"""
User Background:
- Experience: {user_profile.get('years_experience', 'N/A')} years
- Skills: {', '.join(user_profile.get('skills', [])[:5])}
"""
            
            prompt = f"""Generate interview insights for this opportunity:

Company: {profile.name}
Industry: {profile.industry.value}
Company Values: {', '.join(profile.values) if profile.values else 'N/A'}
Job Title: {job_title}
{user_context}

Provide JSON with:
1. talking_points: 3 specific points to mention about the company
2. why_work_here: 3 compelling reasons customized to the user
3. questions_to_ask: 3 insightful questions for the interviewer
4. potential_concerns: Any red flags or concerns to consider
5. culture_fit_notes: Brief assessment of potential culture fit
6. salary_range: Estimated salary range for this role (min, max, median)"""

            if hasattr(self.ai_client, 'chat') and hasattr(self.ai_client.chat, 'completions'):
                response = self.ai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": "You are an expert career advisor."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7
                )
                
                content = response.choices[0].message.content
                
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                    
        except Exception as e:
            logger.error(f"AI insights generation failed: {e}")
        
        return None
    
    def get_competitors(self, company_name: str) -> List[str]:
        """Get list of competitors"""
        profile = self.research_company(company_name)
        
        if profile.competitors:
            return profile.competitors
        
        # Try to generate with AI
        if self.ai_client:
            try:
                prompt = f"List 5 main competitors of {company_name}. Just the company names, one per line."
                
                if hasattr(self.ai_client, 'chat') and hasattr(self.ai_client.chat, 'completions'):
                    response = self.ai_client.chat.completions.create(
                        model="gpt-4o",
                        messages=[
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.3,
                        max_tokens=100
                    )
                    
                    content = response.choices[0].message.content
                    competitors = [line.strip() for line in content.split('\n') if line.strip()]
                    
                    profile.competitors = competitors[:5]
                    self._save_cache()
                    
                    return profile.competitors
            except Exception as e:
                logger.error(f"Failed to get competitors: {e}")
        
        return []
    
    def search_companies(
        self,
        industry: IndustryType = None,
        size: CompanySize = None,
        min_rating: float = None
    ) -> List[CompanyProfile]:
        """Search cached companies by criteria"""
        results = []
        
        for profile in self.company_cache.values():
            if industry and profile.industry != industry:
                continue
            if size and profile.size != size:
                continue
            if min_rating and profile.glassdoor_rating < min_rating:
                continue
            results.append(profile)
        
        return results
    
    def _load_cache(self):
        """Load cached company data"""
        cache_file = self._get_cache_path()
        
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                
                for key, item in data.get('companies', {}).items():
                    profile = CompanyProfile(
                        id=item['id'],
                        name=item['name'],
                        domain=item['domain'],
                        industry=IndustryType(item['industry']),
                        size=CompanySize(item['size']),
                        founded=item.get('founded'),
                        headquarters=item.get('headquarters', ''),
                        description=item.get('description', ''),
                        mission=item.get('mission', ''),
                        values=item.get('values', []),
                        culture_highlights=item.get('culture_highlights', []),
                        tech_stack=item.get('tech_stack', []),
                        benefits=item.get('benefits', []),
                        glassdoor_rating=item.get('glassdoor_rating', 0),
                        linkedin_followers=item.get('linkedin_followers', 0),
                        employee_count=item.get('employee_count', 0),
                        funding_stage=item.get('funding_stage', ''),
                        total_funding=item.get('total_funding', ''),
                        recent_news=item.get('recent_news', []),
                        key_people=item.get('key_people', []),
                        competitors=item.get('competitors', []),
                        interview_tips=item.get('interview_tips', []),
                        common_interview_questions=item.get('common_interview_questions', []),
                        last_updated=datetime.fromisoformat(item['last_updated'])
                    )
                    self.company_cache[key] = profile
                
                self._company_counter = data.get('counter', 0)
                
            except Exception as e:
                logger.error(f"Failed to load company cache: {e}")
    
    def _save_cache(self):
        """Save company cache"""
        cache_file = self._get_cache_path()
        
        try:
            data = {
                'companies': {k: v.to_dict() for k, v in self.company_cache.items()},
                'counter': self._company_counter
            }
            
            os.makedirs(os.path.dirname(cache_file), exist_ok=True)
            
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save company cache: {e}")
    
    def _get_cache_path(self) -> str:
        """Get cache file path"""
        base_path = self.config.get('storage_path', os.path.expanduser('~/.aismartapply'))
        return os.path.join(base_path, 'company_cache.json')


# Singleton instance
_research_system: Optional[CompanyResearchSystem] = None


def get_company_research(config: Dict[str, Any] = None, ai_client=None) -> CompanyResearchSystem:
    """Get or create company research system singleton"""
    global _research_system
    if _research_system is None:
        _research_system = CompanyResearchSystem(config, ai_client)
    return _research_system
