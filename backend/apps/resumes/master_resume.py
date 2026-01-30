"""
Master Resume Management and Document Processing
Handles upload, parsing, and storage of master resumes.
"""

import io
import re
from typing import Dict, List, Any, BinaryIO
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

# Document processing libraries
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PyPDF2 import PdfReader


@dataclass
class ParsedSection:
    """A parsed section from a resume."""
    name: str
    content: str
    start_line: int
    end_line: int
    items: List[Dict] = field(default_factory=list)


@dataclass 
class MasterResume:
    """Structured master resume data."""
    contact: Dict[str, str]
    summary: str
    experience: List[Dict]
    education: List[Dict]
    skills: Dict[str, List[str]]
    certifications: List[Dict]
    projects: List[Dict]
    raw_text: str
    file_path: str
    parsed_at: datetime = field(default_factory=datetime.now)
    word_count: int = 0
    sections: List[ParsedSection] = field(default_factory=list)


class MasterResumeManager:
    """
    Manages master resume upload, parsing, and storage.
    """
    
    SECTION_PATTERNS = {
        'contact': r'^(?:contact|personal\s*info|profile)',
        'summary': r'^(?:summary|objective|professional\s*summary|career\s*summary|about)',
        'experience': r'^(?:experience|work\s*experience|employment|professional\s*experience|work\s*history)',
        'education': r'^(?:education|academic|qualifications|degrees)',
        'skills': r'^(?:skills|technical\s*skills|core\s*competencies|expertise|technologies)',
        'certifications': r'^(?:certifications?|licenses?|credentials)',
        'projects': r'^(?:projects|portfolio|key\s*projects|notable\s*projects)',
    }
    
    def __init__(self):
        self.storage = default_storage
    
    def upload_and_parse(
        self,
        user,
        file_obj: BinaryIO,
        filename: str
    ) -> MasterResume:
        """
        Upload and parse a master resume file.
        
        Args:
            user: User model instance
            file_obj: File-like object
            filename: Original filename
            
        Returns:
            MasterResume with parsed data
        """
        # Determine file type
        ext = Path(filename).suffix.lower()
        
        # Save file
        save_path = f"resumes/{user.id}/master/{filename}"
        saved_path = self.storage.save(save_path, ContentFile(file_obj.read()))
        file_obj.seek(0)  # Reset for parsing
        
        # Parse the file object
        parsed = self._parse_file(file_obj, ext)
        
        parsed.file_path = saved_path
        return parsed

    def parse_master_resume(self, file_path: str) -> MasterResume:
        """Parse a master resume from a file path on disk."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Master resume not found at: {file_path}")
        ext = path.suffix.lower()
        with path.open('rb') as handle:
            resume = self._parse_file(handle, ext)
        resume.file_path = str(path)
        return resume

    def serialize_master_resume(self, resume: MasterResume) -> Dict[str, Any]:
        """Convert a MasterResume dataclass into a JSON-serializable dictionary."""
        return {
            'file_path': resume.file_path,
            'parsed_at': resume.parsed_at.isoformat(),
            'word_count': resume.word_count,
            'contact': resume.contact,
            'summary': resume.summary,
            'experience': resume.experience,
            'education': resume.education,
            'skills': resume.skills,
            'certifications': resume.certifications,
            'projects': resume.projects,
            'sections': [
                {
                    'name': section.name,
                    'content': section.content,
                    'start_line': section.start_line,
                    'end_line': section.end_line,
                }
                for section in resume.sections
            ],
            'raw_text': resume.raw_text,
        }

    def _parse_file(self, file_obj: BinaryIO, ext: str) -> MasterResume:
        """Parse a resume file object based on extension."""
        normalized_ext = ext.lower()
        if normalized_ext == '.docx':
            return self._parse_docx(file_obj)
        if normalized_ext == '.pdf':
            return self._parse_pdf(file_obj)
        if normalized_ext in {'.txt', '.text'}:
            return self._parse_txt(file_obj)
        raise ValueError(f"Unsupported file format: {ext}")
    
    def _parse_docx(self, file_obj: BinaryIO) -> MasterResume:
        """Parse a DOCX resume file."""
        doc = Document(file_obj)
        
        # Extract all text
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        
        raw_text = '\n'.join(full_text)
        
        # Parse sections
        sections = self._identify_sections(raw_text)
        
        return MasterResume(
            contact=self._extract_contact(sections.get('contact', ''), raw_text),
            summary=sections.get('summary', ''),
            experience=self._extract_experience(sections.get('experience', '')),
            education=self._extract_education(sections.get('education', '')),
            skills=self._extract_skills(sections.get('skills', '')),
            certifications=self._extract_certifications(sections.get('certifications', '')),
            projects=self._extract_projects(sections.get('projects', '')),
            raw_text=raw_text,
            file_path='',
            word_count=len(raw_text.split()),
            sections=[ParsedSection(name=k, content=v, start_line=0, end_line=0) for k, v in sections.items()]
        )
    
    def _parse_pdf(self, file_obj: BinaryIO) -> MasterResume:
        """Parse a PDF resume file."""
        reader = PdfReader(file_obj)
        
        full_text = []
        for page in reader.pages:
            full_text.append(page.extract_text() or '')
        
        raw_text = '\n'.join(full_text)
        sections = self._identify_sections(raw_text)
        
        return MasterResume(
            contact=self._extract_contact(sections.get('contact', ''), raw_text),
            summary=sections.get('summary', ''),
            experience=self._extract_experience(sections.get('experience', '')),
            education=self._extract_education(sections.get('education', '')),
            skills=self._extract_skills(sections.get('skills', '')),
            certifications=self._extract_certifications(sections.get('certifications', '')),
            projects=self._extract_projects(sections.get('projects', '')),
            raw_text=raw_text,
            file_path='',
            word_count=len(raw_text.split()),
            sections=[ParsedSection(name=k, content=v, start_line=0, end_line=0) for k, v in sections.items()]
        )
    
    def _parse_txt(self, file_obj: BinaryIO) -> MasterResume:
        """Parse a plain text resume file."""
        raw_text = file_obj.read().decode('utf-8')
        sections = self._identify_sections(raw_text)
        
        return MasterResume(
            contact=self._extract_contact(sections.get('contact', ''), raw_text),
            summary=sections.get('summary', ''),
            experience=self._extract_experience(sections.get('experience', '')),
            education=self._extract_education(sections.get('education', '')),
            skills=self._extract_skills(sections.get('skills', '')),
            certifications=self._extract_certifications(sections.get('certifications', '')),
            projects=self._extract_projects(sections.get('projects', '')),
            raw_text=raw_text,
            file_path='',
            word_count=len(raw_text.split()),
            sections=[ParsedSection(name=k, content=v, start_line=0, end_line=0) for k, v in sections.items()]
        )
    
    def _identify_sections(self, text: str) -> Dict[str, str]:
        """Identify and extract resume sections."""
        lines = text.split('\n')
        sections = {}
        current_section = None
        current_content = []
        
        for i, line in enumerate(lines):
            line_lower = line.lower().strip()
            
            # Check if this line is a section header
            matched_section = None
            for section_name, pattern in self.SECTION_PATTERNS.items():
                if re.match(pattern, line_lower, re.IGNORECASE):
                    matched_section = section_name
                    break
            
            if matched_section:
                # Save previous section
                if current_section:
                    sections[current_section] = '\n'.join(current_content)
                current_section = matched_section
                current_content = []
            elif current_section:
                current_content.append(line)
        
        # Save last section
        if current_section:
            sections[current_section] = '\n'.join(current_content)
        
        return sections
    
    def _extract_contact(self, section_text: str, full_text: str) -> Dict[str, str]:
        """Extract contact information."""
        text = section_text or full_text[:500]  # Check first 500 chars if no section
        
        contact = {}
        
        # Email
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        if email_match:
            contact['email'] = email_match.group()
        
        # Phone
        phone_match = re.search(r'[\+\d]?[\d\s\-\(\)]{10,}', text)
        if phone_match:
            contact['phone'] = phone_match.group().strip()
        
        # LinkedIn
        linkedin_match = re.search(r'linkedin\.com/in/[\w\-]+', text, re.IGNORECASE)
        if linkedin_match:
            contact['linkedin'] = f"https://{linkedin_match.group()}"
        
        # GitHub
        github_match = re.search(r'github\.com/[\w\-]+', text, re.IGNORECASE)
        if github_match:
            contact['github'] = f"https://{github_match.group()}"
        
        # Name (usually first line or largest text)
        lines = full_text.split('\n')
        for line in lines[:5]:
            line = line.strip()
            if line and '@' not in line and 'http' not in line.lower():
                # Likely the name
                if len(line.split()) <= 4:  # Names are usually 2-4 words
                    contact['name'] = line
                    break
        
        return contact
    
    def _extract_experience(self, section_text: str) -> List[Dict]:
        """Extract work experience entries."""
        if not section_text:
            return []
        
        experiences = []
        lines = section_text.split('\n')
        current_exp = None
        current_bullets = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if this looks like a job title/company line
            # Usually contains dates or is followed by bullets
            date_match = re.search(
                r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|present|\d{4})',
                line.lower()
            )
            
            if date_match and not line.startswith(('•', '-', '*')):
                # Save previous experience
                if current_exp:
                    current_exp['bullets'] = current_bullets
                    experiences.append(current_exp)
                
                # Start new experience
                current_exp = {
                    'title_line': line,
                    'bullets': []
                }
                current_bullets = []
            
            elif line.startswith(('•', '-', '*')) and current_exp:
                bullet = line.lstrip('•-* ')
                current_bullets.append(bullet)
            
            elif current_exp and not current_exp.get('company_line'):
                current_exp['company_line'] = line
        
        # Save last experience
        if current_exp:
            current_exp['bullets'] = current_bullets
            experiences.append(current_exp)
        
        return experiences
    
    def _extract_education(self, section_text: str) -> List[Dict]:
        """Extract education entries."""
        if not section_text:
            return []
        
        education = []
        lines = section_text.split('\n')
        
        current_edu = {}
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check for degree keywords
            degree_keywords = ['bachelor', 'master', 'phd', 'doctorate', 'associate', 'diploma', 'bs', 'ba', 'ms', 'ma', 'mba']
            if any(kw in line.lower() for kw in degree_keywords):
                if current_edu:
                    education.append(current_edu)
                current_edu = {'degree_line': line}
            elif current_edu and not current_edu.get('institution'):
                current_edu['institution'] = line
        
        if current_edu:
            education.append(current_edu)
        
        return education
    
    def _extract_skills(self, section_text: str) -> Dict[str, List[str]]:
        """Extract and categorize skills."""
        if not section_text:
            return {}
        
        skills = {
            'technical': [],
            'soft': [],
            'tools': [],
            'languages': [],
            'other': []
        }
        
        # Common categorization keywords
        tech_keywords = ['python', 'java', 'javascript', 'c++', 'sql', 'html', 'css', 'react', 'node', 'aws', 'docker']
        tool_keywords = ['git', 'jira', 'confluence', 'slack', 'excel', 'powerpoint', 'figma', 'photoshop']
        soft_keywords = ['leadership', 'communication', 'teamwork', 'problem-solving', 'analytical']
        
        # Extract skills from text
        lines = section_text.split('\n')
        for line in lines:
            # Split by common delimiters
            items = re.split(r'[,;•\|]', line)
            for item in items:
                item = item.strip()
                if not item or len(item) < 2:
                    continue
                
                item_lower = item.lower()
                if any(kw in item_lower for kw in tech_keywords):
                    skills['technical'].append(item)
                elif any(kw in item_lower for kw in tool_keywords):
                    skills['tools'].append(item)
                elif any(kw in item_lower for kw in soft_keywords):
                    skills['soft'].append(item)
                else:
                    skills['other'].append(item)
        
        # Remove empty categories
        return {k: v for k, v in skills.items() if v}
    
    def _extract_certifications(self, section_text: str) -> List[Dict]:
        """Extract certification entries."""
        if not section_text:
            return []
        
        certifications = []
        lines = section_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if line and len(line) > 5:
                certifications.append({
                    'name': line,
                    'raw': line
                })
        
        return certifications
    
    def _extract_projects(self, section_text: str) -> List[Dict]:
        """Extract project entries."""
        if not section_text:
            return []
        
        projects = []
        lines = section_text.split('\n')
        current_project = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if not line.startswith(('•', '-', '*')) and len(line) > 10:
                if current_project:
                    projects.append(current_project)
                current_project = {
                    'name': line,
                    'description': []
                }
            elif current_project and line.startswith(('•', '-', '*')):
                current_project['description'].append(line.lstrip('•-* '))
        
        if current_project:
            projects.append(current_project)
        
        return projects


class ResumeDocumentGenerator:
    """
    Generate resume documents in various formats.
    """
    
    def __init__(self):
        self.templates_dir = Path(settings.BASE_DIR) / 'templates' / 'resumes'
    
    def generate_docx(
        self,
        resume_data: Dict,
        template: str = 'professional'
    ) -> io.BytesIO:
        """
        Generate a DOCX resume document.
        
        Args:
            resume_data: Resume data dictionary
            template: Template name to use
            
        Returns:
            BytesIO containing the DOCX file
        """
        doc = Document()
        
        # Set document margins
        for section in doc.sections:
            section.top_margin = Inches(0.5)
            section.bottom_margin = Inches(0.5)
            section.left_margin = Inches(0.6)
            section.right_margin = Inches(0.6)
        
        # Contact Header
        contact = resume_data.get('contact', {})
        name = contact.get('name', 'Your Name')
        
        # Name
        name_para = doc.add_paragraph()
        name_run = name_para.add_run(name)
        name_run.bold = True
        name_run.font.size = Pt(18)
        name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Contact line
        contact_parts = []
        if contact.get('email'):
            contact_parts.append(contact['email'])
        if contact.get('phone'):
            contact_parts.append(contact['phone'])
        if contact.get('location'):
            contact_parts.append(contact['location'])
        if contact.get('linkedin'):
            contact_parts.append(contact['linkedin'])
        
        if contact_parts:
            contact_para = doc.add_paragraph(' | '.join(contact_parts))
            contact_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            contact_para.runs[0].font.size = Pt(10)
        
        # Summary
        if resume_data.get('summary'):
            doc.add_heading('Professional Summary', level=1)
            doc.add_paragraph(resume_data['summary'])
        
        # Experience
        if resume_data.get('experience'):
            doc.add_heading('Professional Experience', level=1)
            for exp in resume_data['experience']:
                # Title and Company
                title_para = doc.add_paragraph()
                title_run = title_para.add_run(f"{exp.get('title', '')} | {exp.get('company', '')}")
                title_run.bold = True
                
                # Dates
                dates = f"{exp.get('start_date', '')} - {exp.get('end_date', 'Present')}"
                title_para.add_run(f"  {dates}")
                
                # Bullets
                for bullet in exp.get('bullets', []):
                    bullet_para = doc.add_paragraph(bullet, style='List Bullet')
                    bullet_para.paragraph_format.left_indent = Inches(0.25)
        
        # Skills
        if resume_data.get('skills'):
            doc.add_heading('Skills', level=1)
            skills = resume_data['skills']
            if isinstance(skills, dict):
                for category, skill_list in skills.items():
                    if skill_list:
                        doc.add_paragraph(f"{category.title()}: {', '.join(skill_list)}")
            elif isinstance(skills, list):
                doc.add_paragraph(', '.join(skills))
        
        # Education
        if resume_data.get('education'):
            doc.add_heading('Education', level=1)
            for edu in resume_data['education']:
                edu_para = doc.add_paragraph()
                degree = edu.get('degree', '') or edu.get('degree_line', '')
                institution = edu.get('institution', '')
                edu_run = edu_para.add_run(f"{degree}")
                edu_run.bold = True
                if institution:
                    edu_para.add_run(f" | {institution}")
        
        # Certifications
        if resume_data.get('certifications'):
            doc.add_heading('Certifications', level=1)
            for cert in resume_data['certifications']:
                doc.add_paragraph(cert.get('name', str(cert)), style='List Bullet')
        
        # Projects
        if resume_data.get('projects'):
            doc.add_heading('Projects', level=1)
            for project in resume_data['projects']:
                proj_para = doc.add_paragraph()
                proj_run = proj_para.add_run(project.get('name', ''))
                proj_run.bold = True
                
                desc = project.get('description', [])
                if isinstance(desc, list):
                    for d in desc:
                        doc.add_paragraph(d, style='List Bullet')
                elif desc:
                    doc.add_paragraph(desc)
        
        # Save to BytesIO
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer
    
    def generate_pdf(
        self,
        resume_data: Dict,
        template: str = 'professional'
    ) -> io.BytesIO:
        """
        Generate a PDF resume document.
        """
        # Generate HTML first
        html_content = self._generate_html(resume_data, template)
        
        # Convert to PDF using pdfkit
        try:
            # Lazy import keeps pdfkit optional unless PDF generation is requested
            import pdfkit
            options = {
                'page-size': 'Letter',
                'margin-top': '0.5in',
                'margin-right': '0.5in',
                'margin-bottom': '0.5in',
                'margin-left': '0.5in',
                'encoding': 'UTF-8',
                'no-outline': None
            }
            
            pdf_bytes = pdfkit.from_string(html_content, False, options=options)
            return io.BytesIO(pdf_bytes)
        except Exception as e:
            # Fallback: return HTML if pdfkit fails
            raise ValueError(f"PDF generation failed: {str(e)}")
    
    def _generate_html(self, resume_data: Dict, template: str) -> str:
        """Generate HTML resume content."""
        contact = resume_data.get('contact', {})
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: 'Calibri', 'Arial', sans-serif;
            font-size: 11pt;
            line-height: 1.4;
            color: #333;
            max-width: 8.5in;
            margin: 0 auto;
            padding: 0.5in;
        }}
        h1 {{
            font-size: 18pt;
            text-align: center;
            margin-bottom: 5px;
            color: #1a1a1a;
        }}
        .contact {{
            text-align: center;
            font-size: 10pt;
            color: #666;
            margin-bottom: 15px;
        }}
        h2 {{
            font-size: 12pt;
            border-bottom: 1px solid #333;
            padding-bottom: 3px;
            margin-top: 15px;
            margin-bottom: 8px;
            color: #1a1a1a;
        }}
        .experience-header {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 5px;
        }}
        .job-title {{
            font-weight: bold;
        }}
        ul {{
            margin: 5px 0;
            padding-left: 20px;
        }}
        li {{
            margin-bottom: 3px;
        }}
    </style>
</head>
<body>
    <h1>{contact.get('name', 'Your Name')}</h1>
    <div class="contact">
        {' | '.join(filter(None, [
            contact.get('email'),
            contact.get('phone'),
            contact.get('location'),
            contact.get('linkedin')
        ]))}
    </div>
"""
        
        # Summary
        if resume_data.get('summary'):
            html += f"""
    <h2>Professional Summary</h2>
    <p>{resume_data['summary']}</p>
"""
        
        # Experience
        if resume_data.get('experience'):
            html += "<h2>Professional Experience</h2>"
            for exp in resume_data['experience']:
                html += f"""
    <div class="experience-header">
        <span class="job-title">{exp.get('title', '')} | {exp.get('company', '')}</span>
        <span>{exp.get('start_date', '')} - {exp.get('end_date', 'Present')}</span>
    </div>
    <ul>
"""
                for bullet in exp.get('bullets', []):
                    html += f"        <li>{bullet}</li>\n"
                html += "    </ul>\n"
        
        # Skills
        if resume_data.get('skills'):
            html += "<h2>Skills</h2><p>"
            skills = resume_data['skills']
            if isinstance(skills, dict):
                skill_lines = []
                for category, skill_list in skills.items():
                    if skill_list:
                        skill_lines.append(f"<strong>{category.title()}:</strong> {', '.join(skill_list)}")
                html += "<br>".join(skill_lines)
            elif isinstance(skills, list):
                html += ', '.join(skills)
            html += "</p>"
        
        # Education
        if resume_data.get('education'):
            html += "<h2>Education</h2>"
            for edu in resume_data['education']:
                degree = edu.get('degree', '') or edu.get('degree_line', '')
                institution = edu.get('institution', '')
                html += f"<p><strong>{degree}</strong>"
                if institution:
                    html += f" | {institution}"
                html += "</p>"
        
        html += """
</body>
</html>
"""
        return html
