"""
Advanced Resume Analysis and ATS Scoring Engine
Provides detailed scoring, keyword matching, and improvement suggestions.
"""

import re
import json
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict
from collections import Counter
import difflib

from django.conf import settings

try:
    import openai
    from sentence_transformers import SentenceTransformer, util
    import numpy as np
    HAS_ML = True
except ImportError:
    HAS_ML = False


@dataclass
class ATSScore:
    """Detailed ATS scoring breakdown."""
    overall_score: int  # 0-100
    keyword_match_score: int
    format_score: int
    section_score: int
    length_score: int
    action_verb_score: int
    quantification_score: int
    issues: List[Dict[str, str]] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    matched_keywords: List[str] = field(default_factory=list)
    missing_keywords: List[str] = field(default_factory=list)
    

@dataclass
class ResumeComparison:
    """Side-by-side comparison of original vs tailored resume."""
    original_score: ATSScore
    tailored_score: ATSScore
    score_improvement: int
    changes: List[Dict[str, Any]] = field(default_factory=list)
    highlights: Dict[str, List[str]] = field(default_factory=dict)


class ATSScoringEngine:
    """
    Production-grade ATS scoring and analysis engine.
    """
    
    # Common ATS-friendly action verbs
    ACTION_VERBS = {
        'leadership': ['led', 'directed', 'managed', 'oversaw', 'supervised', 'coordinated', 'headed'],
        'achievement': ['achieved', 'delivered', 'exceeded', 'accomplished', 'attained', 'surpassed'],
        'creation': ['created', 'designed', 'developed', 'built', 'established', 'launched', 'initiated'],
        'improvement': ['improved', 'enhanced', 'optimized', 'streamlined', 'increased', 'reduced', 'transformed'],
        'analysis': ['analyzed', 'evaluated', 'assessed', 'researched', 'investigated', 'identified'],
        'communication': ['presented', 'communicated', 'negotiated', 'collaborated', 'facilitated'],
        'technical': ['implemented', 'engineered', 'programmed', 'automated', 'integrated', 'deployed']
    }
    
    # Weak phrases to avoid
    WEAK_PHRASES = [
        'responsible for', 'duties included', 'worked on', 'helped with',
        'assisted in', 'was involved in', 'participated in', 'dealt with'
    ]
    
    # Required resume sections
    REQUIRED_SECTIONS = ['experience', 'education', 'skills']
    OPTIONAL_SECTIONS = ['summary', 'contact', 'certifications', 'projects']
    
    # ATS-breaking characters
    ATS_BREAKING_CHARS = ['│', '║', '━', '═', '◆', '◇', '★', '☆', '●', '○', '►', '◄']
    
    def __init__(self):
        self.client = None
        self.embedder = None
        
        if HAS_ML and settings.OPENAI_API_KEY:
            self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
            try:
                self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
            except Exception:
                pass
    
    def calculate_ats_score(
        self,
        resume_text: str,
        job_description: str,
        job_keywords: List[str] = None
    ) -> ATSScore:
        """
        Calculate comprehensive ATS score for a resume.
        
        Args:
            resume_text: Full text of the resume
            job_description: Job description text
            job_keywords: Optional pre-extracted keywords
            
        Returns:
            ATSScore with detailed breakdown
        """
        issues = []
        suggestions = []
        
        # Extract keywords if not provided
        if not job_keywords:
            job_keywords = self._extract_keywords(job_description)
        
        # 1. Keyword Match Score (30% weight)
        keyword_match_score, matched, missing = self._calculate_keyword_score(
            resume_text, job_keywords
        )
        
        # 2. Format Score (20% weight)
        format_score, format_issues = self._calculate_format_score(resume_text)
        issues.extend(format_issues)
        
        # 3. Section Score (15% weight)
        section_score, section_issues = self._calculate_section_score(resume_text)
        issues.extend(section_issues)
        
        # 4. Length Score (10% weight)
        length_score, length_issues = self._calculate_length_score(resume_text)
        issues.extend(length_issues)
        
        # 5. Action Verb Score (15% weight)
        action_verb_score, verb_issues = self._calculate_action_verb_score(resume_text)
        issues.extend(verb_issues)
        
        # 6. Quantification Score (10% weight)
        quant_score, quant_issues = self._calculate_quantification_score(resume_text)
        issues.extend(quant_issues)
        
        # Calculate overall score
        overall_score = int(
            keyword_match_score * 0.30 +
            format_score * 0.20 +
            section_score * 0.15 +
            length_score * 0.10 +
            action_verb_score * 0.15 +
            quant_score * 0.10
        )
        
        # Generate suggestions
        suggestions = self._generate_suggestions(
            overall_score, missing, issues
        )
        
        return ATSScore(
            overall_score=overall_score,
            keyword_match_score=keyword_match_score,
            format_score=format_score,
            section_score=section_score,
            length_score=length_score,
            action_verb_score=action_verb_score,
            quantification_score=quant_score,
            issues=issues,
            suggestions=suggestions,
            matched_keywords=matched,
            missing_keywords=missing
        )
    
    def _extract_keywords(self, job_description: str) -> List[str]:
        """Extract important keywords from job description."""
        # Common skill patterns
        tech_patterns = [
            r'\b(?:python|javascript|typescript|java|c\+\+|golang|rust|ruby|php|swift|kotlin)\b',
            r'\b(?:react|angular|vue|node\.?js|django|flask|spring|rails)\b',
            r'\b(?:aws|azure|gcp|docker|kubernetes|terraform|jenkins|ci/cd)\b',
            r'\b(?:sql|nosql|mongodb|postgresql|mysql|redis|elasticsearch)\b',
            r'\b(?:machine learning|deep learning|nlp|ai|data science)\b',
            r'\b(?:agile|scrum|kanban|jira|git|github)\b'
        ]
        
        keywords = set()
        text_lower = job_description.lower()
        
        # Extract technical keywords
        for pattern in tech_patterns:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            keywords.update(matches)
        
        # Extract capitalized multi-word phrases (likely proper nouns/tools)
        cap_phrases = re.findall(r'\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*\b', job_description)
        keywords.update(p.lower() for p in cap_phrases if len(p) > 3)
        
        # Extract years of experience
        exp_matches = re.findall(r'(\d+)\+?\s*(?:years?|yrs?)', text_lower)
        if exp_matches:
            keywords.add(f"{max(map(int, exp_matches))}+ years experience")
        
        return list(keywords)[:50]  # Limit to top 50 keywords
    
    def _calculate_keyword_score(
        self, 
        resume_text: str, 
        keywords: List[str]
    ) -> Tuple[int, List[str], List[str]]:
        """Calculate keyword match score."""
        resume_lower = resume_text.lower()
        matched = []
        missing = []
        
        for keyword in keywords:
            if keyword.lower() in resume_lower:
                matched.append(keyword)
            else:
                missing.append(keyword)
        
        if not keywords:
            return 75, matched, missing
        
        match_ratio = len(matched) / len(keywords)
        score = int(min(100, match_ratio * 120))  # Bonus for high match
        
        return score, matched, missing
    
    def _calculate_format_score(self, resume_text: str) -> Tuple[int, List[Dict]]:
        """Check for ATS-friendly formatting."""
        issues = []
        score = 100
        
        # Check for ATS-breaking characters
        for char in self.ATS_BREAKING_CHARS:
            if char in resume_text:
                score -= 10
                issues.append({
                    'type': 'format',
                    'severity': 'high',
                    'message': f'Contains ATS-breaking character: {char}'
                })
        
        # Check for tables (approximation)
        if '|' in resume_text and resume_text.count('|') > 10:
            score -= 15
            issues.append({
                'type': 'format',
                'severity': 'medium',
                'message': 'Possible table detected - may not parse correctly in ATS'
            })
        
        # Check for consistent date format
        date_formats = re.findall(
            r'\b(?:\d{1,2}/\d{1,2}/\d{2,4}|\w+ \d{4}|\d{4})\b',
            resume_text
        )
        if date_formats and len(set(date_formats)) > 5:
            score -= 5
            issues.append({
                'type': 'format',
                'severity': 'low',
                'message': 'Inconsistent date formatting detected'
            })
        
        return max(0, score), issues
    
    def _calculate_section_score(self, resume_text: str) -> Tuple[int, List[Dict]]:
        """Check for required resume sections."""
        issues = []
        resume_lower = resume_text.lower()
        
        found_sections = 0
        for section in self.REQUIRED_SECTIONS:
            patterns = [
                f'{section}:',
                f'{section}\n',
                f'## {section}',
                f'**{section}**'
            ]
            if any(p in resume_lower for p in patterns) or section in resume_lower:
                found_sections += 1
            else:
                issues.append({
                    'type': 'section',
                    'severity': 'high',
                    'message': f'Missing required section: {section.title()}'
                })
        
        # Bonus for optional sections
        bonus = 0
        for section in self.OPTIONAL_SECTIONS:
            if section in resume_lower:
                bonus += 5
        
        base_score = (found_sections / len(self.REQUIRED_SECTIONS)) * 80
        return min(100, int(base_score + bonus)), issues
    
    def _calculate_length_score(self, resume_text: str) -> Tuple[int, List[Dict]]:
        """Check resume length (ideal: 400-800 words for 1 page)."""
        issues = []
        word_count = len(resume_text.split())
        
        if word_count < 200:
            score = 40
            issues.append({
                'type': 'length',
                'severity': 'high',
                'message': f'Resume too short ({word_count} words). Add more relevant content.'
            })
        elif word_count < 400:
            score = 70
            issues.append({
                'type': 'length',
                'severity': 'medium',
                'message': f'Resume may be too brief ({word_count} words). Consider adding details.'
            })
        elif word_count <= 800:
            score = 100  # Ideal length
        elif word_count <= 1000:
            score = 85
            issues.append({
                'type': 'length',
                'severity': 'low',
                'message': f'Resume is slightly long ({word_count} words). Consider trimming.'
            })
        else:
            score = 60
            issues.append({
                'type': 'length',
                'severity': 'high',
                'message': f'Resume too long ({word_count} words). Keep to 1 page if possible.'
            })
        
        return score, issues
    
    def _calculate_action_verb_score(self, resume_text: str) -> Tuple[int, List[Dict]]:
        """Check for strong action verbs and weak phrases."""
        issues = []
        resume_lower = resume_text.lower()
        
        # Count action verbs
        action_verb_count = 0
        for category, verbs in self.ACTION_VERBS.items():
            for verb in verbs:
                action_verb_count += resume_lower.count(verb)
        
        # Check for weak phrases
        weak_count = 0
        for phrase in self.WEAK_PHRASES:
            count = resume_lower.count(phrase)
            weak_count += count
            if count > 0:
                issues.append({
                    'type': 'language',
                    'severity': 'medium',
                    'message': f'Weak phrase detected: "{phrase}" (appears {count}x)'
                })
        
        # Calculate score
        bullet_count = resume_text.count('•') + resume_text.count('-')
        if bullet_count > 0:
            verb_ratio = action_verb_count / max(bullet_count, 1)
            score = min(100, int(verb_ratio * 100))
        else:
            score = 50
        
        # Penalty for weak phrases
        score = max(0, score - (weak_count * 10))
        
        return score, issues
    
    def _calculate_quantification_score(self, resume_text: str) -> Tuple[int, List[Dict]]:
        """Check for quantified achievements."""
        issues = []
        
        # Find numbers and metrics
        numbers = re.findall(r'\b\d+(?:[,\.]\d+)?[%$kKmMbB]?\b', resume_text)
        percentages = re.findall(r'\d+(?:\.\d+)?%', resume_text)
        dollars = re.findall(r'\$[\d,]+(?:\.\d{2})?[kKmMbB]?', resume_text)
        
        # Count bullet points
        bullet_count = resume_text.count('•') + resume_text.count('-')
        
        metric_count = len(numbers) + len(percentages) * 2 + len(dollars) * 2
        
        if bullet_count > 0:
            ratio = metric_count / bullet_count
            score = min(100, int(ratio * 150))
        else:
            score = 30
        
        if score < 50:
            issues.append({
                'type': 'quantification',
                'severity': 'medium',
                'message': 'Add more quantified achievements (numbers, percentages, dollar amounts)'
            })
        
        return score, issues
    
    def _generate_suggestions(
        self,
        overall_score: int,
        missing_keywords: List[str],
        issues: List[Dict]
    ) -> List[str]:
        """Generate actionable improvement suggestions."""
        suggestions = []
        
        if overall_score < 60:
            suggestions.append("Your resume needs significant improvement for ATS compatibility")
        
        # Keyword suggestions
        if missing_keywords:
            top_missing = missing_keywords[:5]
            suggestions.append(
                f"Add these missing keywords naturally: {', '.join(top_missing)}"
            )
        
        # Issue-based suggestions
        high_issues = [i for i in issues if i.get('severity') == 'high']
        for issue in high_issues[:3]:
            if issue['type'] == 'format':
                suggestions.append("Remove special characters that may break ATS parsing")
            elif issue['type'] == 'section':
                suggestions.append(f"Add a clear '{issue['message'].split(':')[-1].strip()}' section")
            elif issue['type'] == 'length':
                suggestions.append(issue['message'])
        
        return suggestions[:7]  # Limit suggestions
    
    def compare_resumes(
        self,
        original_text: str,
        tailored_text: str,
        job_description: str,
        job_keywords: List[str] = None
    ) -> ResumeComparison:
        """
        Compare original and tailored resumes with side-by-side highlighting.
        """
        original_score = self.calculate_ats_score(original_text, job_description, job_keywords)
        tailored_score = self.calculate_ats_score(tailored_text, job_description, job_keywords)
        
        # Calculate changes using difflib
        original_lines = original_text.split('\n')
        tailored_lines = tailored_text.split('\n')
        
        differ = difflib.Differ()
        diff = list(differ.compare(original_lines, tailored_lines))
        
        changes = []
        additions = []
        removals = []
        
        for line in diff:
            if line.startswith('+ '):
                additions.append(line[2:])
                changes.append({
                    'type': 'added',
                    'content': line[2:],
                    'color': 'green'
                })
            elif line.startswith('- '):
                removals.append(line[2:])
                changes.append({
                    'type': 'removed',
                    'content': line[2:],
                    'color': 'red'
                })
        
        return ResumeComparison(
            original_score=original_score,
            tailored_score=tailored_score,
            score_improvement=tailored_score.overall_score - original_score.overall_score,
            changes=changes,
            highlights={
                'additions': additions,
                'removals': removals,
                'new_keywords': [
                    k for k in tailored_score.matched_keywords 
                    if k not in original_score.matched_keywords
                ]
            }
        )
    
    def get_semantic_similarity(
        self,
        resume_text: str,
        job_description: str
    ) -> float:
        """Calculate semantic similarity using embeddings."""
        if not self.embedder:
            return 0.0
        
        try:
            resume_embedding = self.embedder.encode(resume_text, convert_to_tensor=True)
            job_embedding = self.embedder.encode(job_description, convert_to_tensor=True)
            similarity = util.pytorch_cos_sim(resume_embedding, job_embedding)
            return float(similarity[0][0])
        except Exception:
            return 0.0
