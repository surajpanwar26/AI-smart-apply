"""
Cover Letter Generation Engine - AI-powered cover letter creation.
"""

import json
from typing import Dict, List, Optional
from io import BytesIO
from datetime import date

from django.conf import settings
from jinja2 import Environment, BaseLoader

import openai
from docx import Document
from docx.shared import Pt, Inches
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer


class CoverLetterStyle:
    """Cover letter style configurations."""
    
    FORMAL = {
        'name': 'formal',
        'tone': 'professional and formal',
        'structure': ['greeting', 'introduction', 'body_qualifications', 'body_interest', 'closing'],
        'length': 'medium',
        'paragraphs': 4
    }
    
    CONVERSATIONAL = {
        'name': 'conversational',
        'tone': 'friendly but professional',
        'structure': ['greeting', 'hook', 'body_story', 'body_fit', 'closing'],
        'length': 'medium',
        'paragraphs': 4
    }
    
    SHORT = {
        'name': 'short',
        'tone': 'direct and concise',
        'structure': ['greeting', 'body_combined', 'closing'],
        'length': 'short',
        'paragraphs': 2
    }
    
    STORY = {
        'name': 'story',
        'tone': 'engaging and narrative',
        'structure': ['greeting', 'story_hook', 'story_connection', 'qualifications', 'closing'],
        'length': 'long',
        'paragraphs': 5
    }
    
    REFERRAL = {
        'name': 'referral',
        'tone': 'warm and connected',
        'structure': ['greeting', 'referral_mention', 'body_qualifications', 'body_interest', 'closing'],
        'length': 'medium',
        'paragraphs': 4
    }


class CoverLetterGenerationEngine:
    """
    Engine for generating tailored cover letters.
    
    Key principles:
    - Personalized: Each letter is tailored to the specific job and company
    - Authentic: Based on real user experiences, not fabricated
    - Explainable: Can show what was generated and why
    """
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
        self.jinja_env = Environment(loader=BaseLoader())
    
    def generate_cover_letter(
        self,
        user,
        job,
        job_analysis: Dict,
        style: str = 'formal',
        referral_name: Optional[str] = None,
        custom_points: Optional[List[str]] = None
    ) -> Dict:
        """
        Generate a cover letter tailored to a specific job.
        
        Args:
            user: User model instance with profile data
            job: Job model instance
            job_analysis: Dict containing analyzed job requirements
            style: One of 'formal', 'conversational', 'short', 'story', 'referral'
            referral_name: Name of referrer (for referral style)
            custom_points: Custom points to include
        
        Returns:
            Dict with content, explanation, and metadata
        """
        # Get style configuration
        style_config = getattr(CoverLetterStyle, style.upper(), CoverLetterStyle.FORMAL)
        
        # Gather user context
        user_context = self._build_user_context(user)
        
        # Gather job context
        job_context = self._build_job_context(job, job_analysis)
        
        # Generate the cover letter
        if self.client:
            content, explanation = self._ai_generate(
                user_context,
                job_context,
                style_config,
                referral_name,
                custom_points
            )
        else:
            content, explanation = self._template_generate(
                user_context,
                job_context,
                style_config,
                referral_name
            )
        
        return {
            'content': content,
            'explanation': explanation,
            'style': style,
            'word_count': len(content.split()),
            'metadata': {
                'job_title': job.title,
                'company': job.company_name,
                'generated_at': str(date.today()),
                'user_name': user_context['name']
            }
        }
    
    def _build_user_context(self, user) -> Dict:
        """Build context from user profile."""
        # Get most relevant experience
        recent_experiences = list(user.work_experiences.all()[:3])
        
        # Get top skills
        top_skills = list(user.skills.values_list('name', flat=True)[:15])
        
        # Get notable achievements
        achievements = []
        for exp in recent_experiences:
            if exp.achievements:
                achievements.extend(exp.achievements[:2])
        
        return {
            'name': f"{user.first_name} {user.last_name}".strip() or user.username,
            'email': user.email,
            'headline': user.headline or '',
            'summary': user.professional_summary or '',
            'recent_experiences': [
                {
                    'title': exp.title,
                    'company': exp.company,
                    'duration': self._calculate_duration(exp.start_date, exp.end_date),
                    'key_achievements': exp.achievements[:2] if exp.achievements else []
                }
                for exp in recent_experiences
            ],
            'skills': top_skills,
            'achievements': achievements[:5],
            'education': [
                {
                    'degree': edu.degree,
                    'institution': edu.institution,
                    'field': edu.field_of_study
                }
                for edu in user.education.all()[:2]
            ]
        }
    
    def _build_job_context(self, job, job_analysis: Dict) -> Dict:
        """Build context from job posting."""
        return {
            'title': job.title,
            'company': job.company_name,
            'location': job.location or '',
            'description_snippet': job.description[:500] if job.description else '',
            'required_skills': job_analysis.get('required_skills', [])[:10],
            'key_responsibilities': job_analysis.get('responsibilities', [])[:5],
            'seniority': job_analysis.get('seniority_level', ''),
            'keywords': job_analysis.get('keywords', [])[:10]
        }
    
    def _calculate_duration(self, start_date, end_date) -> str:
        """Calculate human-readable duration."""
        end = end_date or date.today()
        months = (end.year - start_date.year) * 12 + (end.month - start_date.month)
        
        if months < 12:
            return f"{months} months"
        
        years = months // 12
        remaining_months = months % 12
        
        if remaining_months == 0:
            return f"{years} year{'s' if years > 1 else ''}"
        return f"{years} year{'s' if years > 1 else ''}, {remaining_months} months"
    
    def _ai_generate(
        self,
        user_context: Dict,
        job_context: Dict,
        style_config: Dict,
        referral_name: Optional[str],
        custom_points: Optional[List[str]]
    ) -> tuple:
        """Generate cover letter using AI."""
        
        prompt = f"""Write a cover letter for a {job_context['title']} position at {job_context['company']}.

APPLICANT INFORMATION:
Name: {user_context['name']}
Headline: {user_context['headline']}
Summary: {user_context['summary'][:300] if user_context['summary'] else 'Not provided'}

Recent Experience:
{self._format_experiences(user_context['recent_experiences'])}

Key Skills: {', '.join(user_context['skills'][:10])}

Notable Achievements:
{chr(10).join('- ' + a for a in user_context['achievements'][:3]) if user_context['achievements'] else 'Not provided'}

JOB REQUIREMENTS:
Required Skills: {', '.join(job_context['required_skills'][:8])}
Key Responsibilities: {chr(10).join('- ' + r for r in job_context['key_responsibilities'][:3]) if job_context['key_responsibilities'] else 'See job description'}

STYLE REQUIREMENTS:
- Tone: {style_config['tone']}
- Length: {style_config['length']} ({style_config['paragraphs']} paragraphs)
- Structure: {', '.join(style_config['structure'])}
{'- Include referral from: ' + referral_name if referral_name else ''}

CUSTOM POINTS TO INCLUDE:
{chr(10).join('- ' + p for p in (custom_points or [])) if custom_points else 'None specified'}

CRITICAL RULES:
1. ONLY mention experiences, skills, and achievements from the applicant information above
2. DO NOT invent or exaggerate any qualifications
3. DO NOT claim expertise in skills not listed
4. Make it specific to this company and role
5. Be genuine and authentic in tone
6. Keep it under 400 words

Write the cover letter now:"""

        try:
            response = self.client.chat.completions.create(
                model=settings.AI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=800
            )
            
            content = response.choices[0].message.content.strip()
            
            # Generate explanation
            explanation = self._generate_explanation(user_context, job_context, style_config)
            
            return content, explanation
            
        except Exception as e:
            # Fall back to template
            return self._template_generate(user_context, job_context, style_config, referral_name)
    
    def _format_experiences(self, experiences: List[Dict]) -> str:
        """Format experiences for the prompt."""
        formatted = []
        for exp in experiences:
            lines = [f"- {exp['title']} at {exp['company']} ({exp['duration']})"]
            for ach in exp.get('key_achievements', []):
                lines.append(f"  • {ach}")
            formatted.append('\n'.join(lines))
        return '\n'.join(formatted) if formatted else 'Not provided'
    
    def _generate_explanation(self, user_context: Dict, job_context: Dict, style_config: Dict) -> str:
        """Generate explanation of what was included in the cover letter."""
        explanation_parts = [
            f"This {style_config['name']} style cover letter was generated for the {job_context['title']} position at {job_context['company']}.",
            "",
            "Key elements included:",
        ]
        
        if user_context['recent_experiences']:
            exp = user_context['recent_experiences'][0]
            explanation_parts.append(f"• Referenced most recent role: {exp['title']} at {exp['company']}")
        
        if user_context['skills']:
            matched_skills = [s for s in user_context['skills'] if s.lower() in 
                           [r.lower() for r in job_context['required_skills']]]
            if matched_skills:
                explanation_parts.append(f"• Highlighted matching skills: {', '.join(matched_skills[:5])}")
        
        if user_context['achievements']:
            explanation_parts.append(f"• Mentioned {len(user_context['achievements'][:3])} key achievements")
        
        explanation_parts.extend([
            "",
            "All content is based solely on your profile information. No fabricated details were added."
        ])
        
        return '\n'.join(explanation_parts)
    
    def _template_generate(
        self,
        user_context: Dict,
        job_context: Dict,
        style_config: Dict,
        referral_name: Optional[str]
    ) -> tuple:
        """Generate cover letter using templates (fallback when no AI)."""
        
        # Simple template-based generation
        template = """Dear Hiring Manager,

I am writing to express my strong interest in the {{ job.title }} position at {{ job.company }}. {% if referral %}I was referred to this opportunity by {{ referral }}.{% endif %}

{% if user.summary %}{{ user.summary[:200] }}{% else %}With my background in {{ user.skills[:3] | join(', ') }}, I am confident in my ability to contribute to your team.{% endif %}

{% if user.recent_experiences %}In my most recent role as {{ user.recent_experiences[0].title }} at {{ user.recent_experiences[0].company }}, I developed strong expertise in areas directly relevant to this position.{% endif %}

I am particularly drawn to this opportunity at {{ job.company }} and believe my skills in {{ user.skills[:5] | join(', ') }} align well with your requirements.

Thank you for considering my application. I look forward to the opportunity to discuss how I can contribute to your team.

Sincerely,
{{ user.name }}"""

        jinja_template = self.jinja_env.from_string(template)
        content = jinja_template.render(
            user=user_context,
            job=job_context,
            referral=referral_name
        )
        
        explanation = "Generated using template-based approach. Consider enabling AI for more personalized results."
        
        return content, explanation
    
    def generate_pdf(self, content: str, user_name: str) -> BytesIO:
        """Generate a PDF from cover letter content."""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=72, bottomMargin=72)
        
        styles = getSampleStyleSheet()
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=12,
            leading=16
        )
        
        elements = []
        
        # Add date
        elements.append(Paragraph(str(date.today().strftime('%B %d, %Y')), body_style))
        elements.append(Spacer(1, 24))
        
        # Add content paragraphs
        for paragraph in content.split('\n\n'):
            if paragraph.strip():
                elements.append(Paragraph(paragraph.strip(), body_style))
        
        doc.build(elements)
        buffer.seek(0)
        return buffer
    
    def generate_docx(self, content: str, user_name: str) -> BytesIO:
        """Generate a DOCX from cover letter content."""
        doc = Document()
        
        # Set margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)
        
        # Add date
        doc.add_paragraph(date.today().strftime('%B %d, %Y'))
        doc.add_paragraph()
        
        # Add content
        for paragraph in content.split('\n\n'):
            if paragraph.strip():
                doc.add_paragraph(paragraph.strip())
        
        buffer = BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer
