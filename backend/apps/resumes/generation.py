"""
Resume Generation Engine - AI-powered resume tailoring and generation.
"""

import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import date
from io import BytesIO

from django.conf import settings
from django.template import Template, Context
from jinja2 import Environment, BaseLoader

import openai
from docx import Document
from docx.shared import Pt, Inches
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors


@dataclass
class ResumeSection:
    """A section of the resume."""
    type: str
    title: str
    content: Any
    visible: bool = True


@dataclass
class TailoredExperience:
    """Work experience entry tailored for a specific job."""
    company: str
    title: str
    location: str
    start_date: str
    end_date: str
    is_current: bool
    bullets: List[str]
    relevance_score: float


@dataclass
class ResumeData:
    """Complete resume data structure."""
    contact: Dict[str, str]
    summary: str
    experience: List[TailoredExperience]
    education: List[Dict]
    skills: Dict[str, List[str]]
    certifications: List[Dict]
    projects: List[Dict]
    keywords: List[str]


class ResumeGenerationEngine:
    """
    Engine for generating tailored resumes.
    
    Key principles:
    - NO hallucination: All content must come from verified user data
    - Tailoring: Reorder, emphasize, and reword - but never invent
    - ATS-friendly: Optimize for applicant tracking systems
    """
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
        self.jinja_env = Environment(loader=BaseLoader())
    
    def generate_tailored_resume(
        self,
        user,
        job,
        job_analysis: Dict,
        template=None
    ) -> ResumeData:
        """
        Generate a resume tailored to a specific job.
        
        Args:
            user: User model instance with profile data
            job: Job model instance
            job_analysis: Dict containing analyzed job requirements
            template: Optional template to use
        
        Returns:
            ResumeData with tailored content
        """
        # Extract target keywords from job
        target_keywords = job_analysis.get('required_skills', []) + \
                         job_analysis.get('keywords', [])[:10]
        
        # Build contact section
        contact = self._build_contact_section(user)
        
        # Generate tailored summary
        summary = self._tailor_summary(
            user.professional_summary or user.headline or "",
            job.title,
            job.company_name,
            target_keywords
        )
        
        # Tailor experience bullets
        tailored_experience = self._tailor_experience(
            list(user.work_experiences.all()),
            target_keywords,
            job_analysis
        )
        
        # Organize skills by relevance
        organized_skills = self._organize_skills(
            list(user.skills.all()),
            target_keywords
        )
        
        # Build education section
        education = [
            {
                'institution': edu.institution,
                'degree': edu.degree,
                'field': edu.field_of_study,
                'date': edu.end_date.strftime('%Y') if edu.end_date else 'Present',
                'gpa': str(edu.gpa) if edu.gpa else None,
                'honors': edu.honors,
            }
            for edu in user.education.all()
        ]
        
        # Build certifications
        certifications = [
            {
                'name': cert.name,
                'issuer': cert.issuing_organization,
                'date': cert.issue_date.strftime('%Y') if cert.issue_date else None,
            }
            for cert in user.certifications.all()
        ]
        
        # Build projects (prioritize by keyword match)
        projects = self._prioritize_projects(
            list(user.projects.all()),
            target_keywords
        )
        
        return ResumeData(
            contact=contact,
            summary=summary,
            experience=tailored_experience,
            education=education,
            skills=organized_skills,
            certifications=certifications,
            projects=projects,
            keywords=target_keywords
        )
    
    def _build_contact_section(self, user) -> Dict[str, str]:
        """Build the contact information section."""
        contact = {
            'name': f"{user.first_name} {user.last_name}".strip() or user.username,
            'email': user.email,
        }
        
        if user.phone:
            contact['phone'] = user.phone
        if user.location:
            contact['location'] = user.location
        if user.linkedin_url:
            contact['linkedin'] = user.linkedin_url
        if user.github_url:
            contact['github'] = user.github_url
        if user.portfolio_url:
            contact['portfolio'] = user.portfolio_url
        
        return contact
    
    def _tailor_summary(
        self,
        original_summary: str,
        job_title: str,
        company_name: str,
        keywords: List[str]
    ) -> str:
        """
        Tailor the professional summary for the specific job.
        Uses AI to reword, but cannot invent new information.
        """
        if not original_summary:
            return ""
        
        if not self.client:
            # Simple keyword insertion without AI
            return original_summary
        
        prompt = f"""Rewrite this professional summary to better align with a {job_title} position at {company_name}.

Original Summary:
{original_summary}

Target Keywords to naturally incorporate (only if relevant):
{', '.join(keywords[:10])}

Rules:
1. DO NOT add any experiences, skills, or qualifications not in the original
2. DO NOT make claims that cannot be verified from the original text
3. Keep it concise (3-4 sentences max)
4. Make it ATS-friendly
5. Maintain professional tone

Return ONLY the rewritten summary, nothing else."""

        try:
            response = self.client.chat.completions.create(
                model=settings.AI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.5,
                max_tokens=300
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return original_summary
    
    def _tailor_experience(
        self,
        experiences: List,
        keywords: List[str],
        job_analysis: Dict
    ) -> List[TailoredExperience]:
        """
        Tailor work experience entries.
        Reorder bullets by relevance, reword for keyword optimization.
        """
        tailored = []
        keywords_lower = [k.lower() for k in keywords]
        
        for exp in experiences:
            # Calculate relevance score based on keyword overlap
            exp_text = f"{exp.title} {exp.description} {' '.join(exp.achievements)}"
            exp_text_lower = exp_text.lower()
            
            keyword_matches = sum(1 for kw in keywords_lower if kw in exp_text_lower)
            relevance = keyword_matches / max(len(keywords_lower), 1)
            
            # Get achievements/bullets
            bullets = exp.achievements if exp.achievements else []
            if exp.description and not bullets:
                # Split description into bullet points
                bullets = [s.strip() for s in exp.description.split('\n') if s.strip()]
            
            # Optionally reword bullets with AI for keyword optimization
            if self.client and bullets:
                bullets = self._optimize_bullets(bullets, keywords[:10])
            
            # Sort bullets by keyword relevance
            bullets = self._sort_bullets_by_relevance(bullets, keywords_lower)
            
            tailored.append(TailoredExperience(
                company=exp.company,
                title=exp.title,
                location=exp.location or '',
                start_date=exp.start_date.strftime('%b %Y'),
                end_date=exp.end_date.strftime('%b %Y') if exp.end_date else 'Present',
                is_current=exp.is_current,
                bullets=bullets[:5],  # Limit to 5 most relevant bullets
                relevance_score=relevance
            ))
        
        # Sort experiences by relevance (most relevant first)
        tailored.sort(key=lambda x: x.relevance_score, reverse=True)
        
        return tailored
    
    def _optimize_bullets(self, bullets: List[str], keywords: List[str]) -> List[str]:
        """Optimize bullet points for ATS without changing facts."""
        if not bullets or not self.client:
            return bullets
        
        prompt = f"""Improve these resume bullet points for ATS optimization.

Original Bullets:
{chr(10).join(f'- {b}' for b in bullets)}

Target Keywords (incorporate naturally where truthful):
{', '.join(keywords)}

Rules:
1. Start each bullet with a strong action verb
2. Include metrics/numbers if they exist in the original
3. DO NOT invent metrics or achievements not in the original
4. DO NOT add skills or technologies not mentioned
5. Keep bullets concise (under 100 characters if possible)
6. Only incorporate keywords where they naturally fit

Return the improved bullets, one per line, starting with a dash."""

        try:
            response = self.client.chat.completions.create(
                model=settings.AI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500
            )
            
            result = response.choices[0].message.content.strip()
            improved = [line.lstrip('- ').strip() for line in result.split('\n') if line.strip()]
            return improved if improved else bullets
        except Exception:
            return bullets
    
    def _sort_bullets_by_relevance(self, bullets: List[str], keywords: List[str]) -> List[str]:
        """Sort bullets by keyword relevance."""
        def score_bullet(bullet):
            bullet_lower = bullet.lower()
            return sum(1 for kw in keywords if kw in bullet_lower)
        
        return sorted(bullets, key=score_bullet, reverse=True)
    
    def _organize_skills(self, skills: List, keywords: List[str]) -> Dict[str, List[str]]:
        """
        Organize skills by category, prioritizing matched keywords.
        """
        keywords_lower = set(k.lower() for k in keywords)
        
        # Group by category
        categories = {}
        for skill in skills:
            category = skill.category or 'Other'
            if category not in categories:
                categories[category] = []
            
            # Check if skill matches any keyword
            skill_lower = skill.name.lower()
            is_match = skill_lower in keywords_lower or any(
                alias.lower() in keywords_lower 
                for alias in (skill.aliases or [])
            )
            
            categories[category].append({
                'name': skill.name,
                'match': is_match
            })
        
        # Sort each category with matched skills first
        organized = {}
        for category, skill_list in categories.items():
            sorted_skills = sorted(skill_list, key=lambda x: x['match'], reverse=True)
            organized[category] = [s['name'] for s in sorted_skills]
        
        return organized
    
    def _prioritize_projects(self, projects: List, keywords: List[str]) -> List[Dict]:
        """Prioritize projects by keyword relevance."""
        keywords_lower = set(k.lower() for k in keywords)
        
        project_list = []
        for proj in projects:
            tech_match = sum(
                1 for tech in (proj.technologies or [])
                if tech.lower() in keywords_lower
            )
            
            project_list.append({
                'name': proj.name,
                'description': proj.description,
                'technologies': proj.technologies or [],
                'url': proj.url or proj.github_url or '',
                'highlights': proj.highlights or [],
                'relevance': tech_match
            })
        
        # Sort by relevance
        project_list.sort(key=lambda x: x['relevance'], reverse=True)
        
        # Remove relevance score from output
        for proj in project_list:
            del proj['relevance']
        
        return project_list[:4]  # Top 4 projects
    
    def render_to_html(self, resume_data: ResumeData, template_html: str) -> str:
        """Render resume data to HTML using a template."""
        template = self.jinja_env.from_string(template_html)
        return template.render(resume=asdict(resume_data))
    
    def generate_pdf(self, resume_data: ResumeData) -> BytesIO:
        """Generate a PDF from resume data."""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*72, bottomMargin=0.5*72)
        
        styles = getSampleStyleSheet()
        
        # Custom styles
        name_style = ParagraphStyle(
            'Name',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=6
        )
        
        section_style = ParagraphStyle(
            'Section',
            parent=styles['Heading2'],
            fontSize=12,
            spaceBefore=12,
            spaceAfter=6,
            textColor=colors.HexColor('#2c3e50')
        )
        
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=4
        )
        
        elements = []
        
        # Header
        contact = resume_data.contact
        elements.append(Paragraph(contact.get('name', ''), name_style))
        
        contact_line = ' | '.join(filter(None, [
            contact.get('email'),
            contact.get('phone'),
            contact.get('location')
        ]))
        elements.append(Paragraph(contact_line, body_style))
        
        links = ' | '.join(filter(None, [
            contact.get('linkedin'),
            contact.get('github'),
            contact.get('portfolio')
        ]))
        if links:
            elements.append(Paragraph(links, body_style))
        
        elements.append(Spacer(1, 12))
        
        # Summary
        if resume_data.summary:
            elements.append(Paragraph('PROFESSIONAL SUMMARY', section_style))
            elements.append(Paragraph(resume_data.summary, body_style))
        
        # Experience
        if resume_data.experience:
            elements.append(Paragraph('EXPERIENCE', section_style))
            for exp in resume_data.experience:
                title_line = f"<b>{exp.title}</b> | {exp.company}"
                elements.append(Paragraph(title_line, body_style))
                
                date_line = f"{exp.start_date} - {exp.end_date}"
                if exp.location:
                    date_line += f" | {exp.location}"
                elements.append(Paragraph(date_line, body_style))
                
                for bullet in exp.bullets:
                    elements.append(Paragraph(f"• {bullet}", body_style))
                
                elements.append(Spacer(1, 6))
        
        # Skills
        if resume_data.skills:
            elements.append(Paragraph('SKILLS', section_style))
            for category, skill_list in resume_data.skills.items():
                skills_text = f"<b>{category}:</b> {', '.join(skill_list)}"
                elements.append(Paragraph(skills_text, body_style))
        
        # Education
        if resume_data.education:
            elements.append(Paragraph('EDUCATION', section_style))
            for edu in resume_data.education:
                edu_line = f"<b>{edu['degree']}</b>"
                if edu.get('field'):
                    edu_line += f" in {edu['field']}"
                edu_line += f" | {edu['institution']}"
                if edu.get('date'):
                    edu_line += f" | {edu['date']}"
                elements.append(Paragraph(edu_line, body_style))
        
        doc.build(elements)
        buffer.seek(0)
        return buffer
    
    def generate_docx(self, resume_data: ResumeData) -> BytesIO:
        """Generate a DOCX from resume data."""
        doc = Document()
        
        # Set narrow margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(0.5)
            section.bottom_margin = Inches(0.5)
            section.left_margin = Inches(0.75)
            section.right_margin = Inches(0.75)
        
        # Header
        contact = resume_data.contact
        name = doc.add_heading(contact.get('name', ''), level=0)
        name.alignment = 1  # Center
        
        contact_line = ' | '.join(filter(None, [
            contact.get('email'),
            contact.get('phone'),
            contact.get('location')
        ]))
        p = doc.add_paragraph(contact_line)
        p.alignment = 1
        
        # Summary
        if resume_data.summary:
            doc.add_heading('PROFESSIONAL SUMMARY', level=1)
            doc.add_paragraph(resume_data.summary)
        
        # Experience
        if resume_data.experience:
            doc.add_heading('EXPERIENCE', level=1)
            for exp in resume_data.experience:
                p = doc.add_paragraph()
                p.add_run(exp.title).bold = True
                p.add_run(f' | {exp.company}')
                
                doc.add_paragraph(f'{exp.start_date} - {exp.end_date}' + 
                                 (f' | {exp.location}' if exp.location else ''))
                
                for bullet in exp.bullets:
                    doc.add_paragraph(bullet, style='List Bullet')
        
        # Skills
        if resume_data.skills:
            doc.add_heading('SKILLS', level=1)
            for category, skill_list in resume_data.skills.items():
                p = doc.add_paragraph()
                p.add_run(f'{category}: ').bold = True
                p.add_run(', '.join(skill_list))
        
        # Education
        if resume_data.education:
            doc.add_heading('EDUCATION', level=1)
            for edu in resume_data.education:
                p = doc.add_paragraph()
                p.add_run(edu['degree']).bold = True
                if edu.get('field'):
                    p.add_run(f" in {edu['field']}")
                p.add_run(f" | {edu['institution']}")
                if edu.get('date'):
                    p.add_run(f" | {edu['date']}")
        
        buffer = BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer
