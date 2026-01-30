"""
Job Intelligence Engine - Core AI analysis for job descriptions.
"""

import re
import json
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from django.conf import settings

# Make ML imports optional and lazy to prevent import errors
HAS_ML = False
openai = None
SentenceTransformer = None
cosine_similarity = None
np = None

def _try_import_ml():
    """Try to import ML libraries lazily."""
    global HAS_ML, openai, SentenceTransformer, cosine_similarity, np
    if HAS_ML:
        return True
    try:
        import openai as _openai
        from sentence_transformers import SentenceTransformer as _SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity as _cosine_similarity
        import numpy as _np
        openai = _openai
        SentenceTransformer = _SentenceTransformer
        cosine_similarity = _cosine_similarity
        np = _np
        HAS_ML = True
        return True
    except (ImportError, Exception):
        return False


@dataclass
class JobAnalysis:
    """Structured result of job analysis."""
    required_skills: List[str]
    preferred_skills: List[str]
    experience_years: Optional[int]
    seniority_level: str
    employment_type: str
    keywords: List[str]
    responsibilities: List[str]
    qualifications: List[str]
    benefits: List[str]


@dataclass
class MatchResult:
    """Result of matching a job to user profile."""
    overall_score: float
    skill_match_score: float
    experience_match_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    transferable_skills: List[str]
    recommendation: str
    confidence: float


class JobIntelligenceEngine:
    """
    AI-powered engine for analyzing job descriptions and matching to user profiles.
    """
    
    # Common skill aliases for normalization
    SKILL_ALIASES = {
        'javascript': ['js', 'es6', 'es2015', 'ecmascript'],
        'typescript': ['ts'],
        'python': ['py', 'python3'],
        'react': ['reactjs', 'react.js'],
        'vue': ['vuejs', 'vue.js'],
        'angular': ['angularjs', 'angular.js'],
        'node': ['nodejs', 'node.js'],
        'postgresql': ['postgres', 'psql'],
        'mongodb': ['mongo'],
        'amazon web services': ['aws'],
        'google cloud platform': ['gcp'],
        'microsoft azure': ['azure'],
        'machine learning': ['ml'],
        'artificial intelligence': ['ai'],
        'natural language processing': ['nlp'],
        'continuous integration': ['ci'],
        'continuous deployment': ['cd'],
        'ci/cd': ['cicd', 'ci-cd'],
    }
    
    SENIORITY_KEYWORDS = {
        'intern': ['intern', 'internship', 'co-op', 'trainee'],
        'entry': ['entry', 'junior', 'associate', 'graduate', 'new grad', 'i ', ' i,'],
        'mid': ['mid-level', 'mid level', 'intermediate', 'ii ', ' ii,'],
        'senior': ['senior', 'sr.', 'sr ', 'iii ', ' iii,', 'experienced'],
        'lead': ['lead', 'principal', 'staff', 'iv ', ' iv,'],
        'manager': ['manager', 'management', 'supervisor'],
        'director': ['director', 'head of'],
        'executive': ['vp', 'vice president', 'cto', 'ceo', 'chief'],
    }
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
        self._embedding_model = None
    
    @property
    def embedding_model(self):
        """Lazy load the embedding model."""
        if self._embedding_model is None:
            self._embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        return self._embedding_model
    
    def analyze_job_description(self, description: str, title: str = "") -> JobAnalysis:
        """
        Analyze a job description to extract structured information.
        Uses AI for complex extraction, with rule-based fallbacks.
        """
        if self.client:
            return self._ai_analyze(description, title)
        return self._rule_based_analyze(description, title)
    
    def _ai_analyze(self, description: str, title: str) -> JobAnalysis:
        """Use OpenAI to analyze job description."""
        prompt = f"""Analyze this job posting and extract structured information.

Job Title: {title}

Job Description:
{description[:4000]}  # Truncate to manage tokens

Extract and return as JSON:
{{
    "required_skills": ["list of required technical and soft skills"],
    "preferred_skills": ["list of preferred/nice-to-have skills"],
    "experience_years": <minimum years of experience required, null if not specified>,
    "seniority_level": "one of: intern, entry, mid, senior, lead, manager, director, executive",
    "employment_type": "one of: full-time, part-time, contract, internship",
    "keywords": ["important keywords for ATS matching"],
    "responsibilities": ["key job responsibilities"],
    "qualifications": ["required qualifications"],
    "benefits": ["mentioned benefits/perks"]
}}

Be precise and only include information explicitly mentioned in the job posting."""

        try:
            response = self.client.chat.completions.create(
                model=settings.AI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            data = json.loads(response.choices[0].message.content)
            
            return JobAnalysis(
                required_skills=data.get('required_skills', []),
                preferred_skills=data.get('preferred_skills', []),
                experience_years=data.get('experience_years'),
                seniority_level=data.get('seniority_level', 'mid'),
                employment_type=data.get('employment_type', 'full-time'),
                keywords=data.get('keywords', []),
                responsibilities=data.get('responsibilities', []),
                qualifications=data.get('qualifications', []),
                benefits=data.get('benefits', [])
            )
        except Exception as e:
            print(f"AI analysis failed: {e}, falling back to rule-based")
            return self._rule_based_analyze(description, title)
    
    def _rule_based_analyze(self, description: str, title: str) -> JobAnalysis:
        """Rule-based analysis as fallback."""
        text = description.lower()
        title_lower = title.lower()
        
        # Extract skills using patterns
        skill_patterns = [
            r'(?:proficient|experience|skilled|knowledge|expertise)\s+(?:in|with)\s+([^,.]+)',
            r'(?:using|working with)\s+([^,.]+)',
            r'(?:strong|excellent)\s+([^,.]+)\s+skills',
        ]
        
        skills = set()
        for pattern in skill_patterns:
            matches = re.findall(pattern, text)
            skills.update(matches)
        
        # Detect seniority
        seniority = 'mid'  # default
        for level, keywords in self.SENIORITY_KEYWORDS.items():
            if any(kw in title_lower or kw in text[:500] for kw in keywords):
                seniority = level
                break
        
        # Extract experience years
        exp_pattern = r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)'
        exp_match = re.search(exp_pattern, text)
        experience_years = int(exp_match.group(1)) if exp_match else None
        
        # Detect employment type
        employment_type = 'full-time'
        if 'part-time' in text or 'part time' in text:
            employment_type = 'part-time'
        elif 'contract' in text or 'contractor' in text:
            employment_type = 'contract'
        elif 'intern' in text:
            employment_type = 'internship'
        
        return JobAnalysis(
            required_skills=list(skills)[:20],
            preferred_skills=[],
            experience_years=experience_years,
            seniority_level=seniority,
            employment_type=employment_type,
            keywords=list(skills)[:10],
            responsibilities=[],
            qualifications=[],
            benefits=[]
        )
    
    def calculate_match_score(
        self,
        job_analysis: JobAnalysis,
        user_skills: List[str],
        user_experience_years: int,
        user_titles: List[str]
    ) -> MatchResult:
        """
        Calculate how well a user matches a job posting.
        Returns detailed match analysis.
        """
        # Normalize skills for comparison
        normalized_user_skills = self._normalize_skills(user_skills)
        normalized_required = self._normalize_skills(job_analysis.required_skills)
        normalized_preferred = self._normalize_skills(job_analysis.preferred_skills)
        
        # Calculate skill match
        matched_required = normalized_user_skills.intersection(normalized_required)
        matched_preferred = normalized_user_skills.intersection(normalized_preferred)
        missing_required = normalized_required - normalized_user_skills
        
        # Skill match score (required skills weighted more heavily)
        if normalized_required:
            required_match_ratio = len(matched_required) / len(normalized_required)
        else:
            required_match_ratio = 1.0
        
        if normalized_preferred:
            preferred_match_ratio = len(matched_preferred) / len(normalized_preferred)
        else:
            preferred_match_ratio = 1.0
        
        skill_score = (required_match_ratio * 0.7) + (preferred_match_ratio * 0.3)
        
        # Experience match score
        if job_analysis.experience_years:
            if user_experience_years >= job_analysis.experience_years:
                exp_score = 1.0
            elif user_experience_years >= job_analysis.experience_years - 1:
                exp_score = 0.8
            elif user_experience_years >= job_analysis.experience_years - 2:
                exp_score = 0.6
            else:
                exp_score = max(0.3, user_experience_years / job_analysis.experience_years)
        else:
            exp_score = 0.8  # Unknown requirement
        
        # Calculate semantic similarity of titles (if embedding model available)
        title_score = 0.7  # Default
        try:
            if user_titles and job_analysis.keywords:
                job_embedding = self.embedding_model.encode([' '.join(job_analysis.keywords[:5])])
                user_embedding = self.embedding_model.encode([' '.join(user_titles)])
                title_score = float(cosine_similarity(job_embedding, user_embedding)[0][0])
        except Exception:
            pass
        
        # Overall score
        overall_score = (skill_score * 0.5) + (exp_score * 0.3) + (title_score * 0.2)
        
        # Generate recommendation
        if overall_score >= 0.85:
            recommendation = "Strong match - highly recommended to apply"
        elif overall_score >= 0.70:
            recommendation = "Good match - worth applying"
        elif overall_score >= 0.55:
            recommendation = "Moderate match - consider if interested in the company"
        else:
            recommendation = "Weak match - may need additional preparation"
        
        # Calculate confidence based on data quality
        confidence = min(1.0, (
            (0.4 if job_analysis.required_skills else 0.2) +
            (0.3 if job_analysis.experience_years else 0.15) +
            (0.3 if len(user_skills) > 5 else 0.15)
        ))
        
        return MatchResult(
            overall_score=round(overall_score, 3),
            skill_match_score=round(skill_score, 3),
            experience_match_score=round(exp_score, 3),
            matched_skills=list(matched_required | matched_preferred),
            missing_skills=list(missing_required),
            transferable_skills=[],  # Could be enhanced with semantic matching
            recommendation=recommendation,
            confidence=round(confidence, 3)
        )
    
    def _normalize_skills(self, skills: List[str]) -> set:
        """Normalize skill names using aliases."""
        normalized = set()
        for skill in skills:
            skill_lower = skill.lower().strip()
            # Check if this skill is an alias
            found = False
            for canonical, aliases in self.SKILL_ALIASES.items():
                if skill_lower == canonical or skill_lower in aliases:
                    normalized.add(canonical)
                    found = True
                    break
            if not found:
                normalized.add(skill_lower)
        return normalized
    
    def extract_keywords_for_resume(self, job_analysis: JobAnalysis) -> List[str]:
        """
        Extract the most important keywords from job analysis
        for resume tailoring and ATS optimization.
        """
        keywords = []
        
        # Priority order: required skills > keywords > preferred skills
        keywords.extend(job_analysis.required_skills[:10])
        keywords.extend([k for k in job_analysis.keywords if k not in keywords][:5])
        keywords.extend([s for s in job_analysis.preferred_skills if s not in keywords][:5])
        
        return keywords[:15]
    
    def should_auto_apply(
        self,
        match_result: MatchResult,
        auto_apply_threshold: float = 0.75,
        require_high_confidence: bool = True
    ) -> Tuple[bool, str]:
        """
        Determine if the system should automatically apply to this job.
        Returns (should_apply, reason).
        """
        if match_result.confidence < 0.6 and require_high_confidence:
            return False, "Analysis confidence too low for automatic application"
        
        if match_result.overall_score >= auto_apply_threshold:
            return True, f"Match score {match_result.overall_score:.0%} exceeds threshold"
        
        if match_result.overall_score >= 0.6 and len(match_result.missing_skills) <= 2:
            return True, "Close match with minimal skill gaps"
        
        return False, f"Match score {match_result.overall_score:.0%} below threshold ({auto_apply_threshold:.0%})"
