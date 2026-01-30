"""
AI Services for Resume Tailoring and Cover Letter Generation
"""
from typing import Dict, List, Optional, Any
import json
import os

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

from django.conf import settings


class AIService:
    """Service for AI-powered resume and cover letter generation"""
    
    def __init__(self):
        self.client = None
        api_key = getattr(settings, 'OPENAI_API_KEY', os.environ.get('OPENAI_API_KEY'))
        if OpenAI and api_key:
            self.client = OpenAI(api_key=api_key)
        self.model = getattr(settings, 'OPENAI_MODEL', 'gpt-4-turbo-preview')
    
    def _call_openai(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        """Make a call to OpenAI API"""
        if not self.client:
            return self._fallback_response(user_prompt)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"OpenAI API error: {e}")
            return self._fallback_response(user_prompt)
    
    def _fallback_response(self, prompt: str) -> str:
        """Fallback response when OpenAI is not available"""
        return json.dumps({
            "error": "AI service not available",
            "message": "Please configure OPENAI_API_KEY to enable AI features"
        })
    
    def tailor_resume(
        self,
        resume_data: Dict[str, Any],
        job_title: str,
        job_description: str,
        company_name: str,
        required_skills: List[str] = None
    ) -> Dict[str, Any]:
        """
        Tailor a resume for a specific job
        """
        system_prompt = """You are an expert resume writer and career coach. 
Your task is to tailor resumes to specific job descriptions while maintaining honesty and authenticity.

Guidelines:
1. Emphasize relevant experience and skills that match the job requirements
2. Use keywords from the job description naturally
3. Quantify achievements where possible
4. Keep the resume concise (ideally 1-2 pages)
5. Maintain professional tone
6. Do not fabricate experience or skills

Return the tailored resume as a JSON object with the following structure:
{
    "contact": {"name": "", "email": "", "phone": "", "location": "", "linkedin": ""},
    "summary": "Professional summary tailored to the role",
    "experience": [{"company": "", "title": "", "dates": "", "achievements": []}],
    "education": [{"school": "", "degree": "", "dates": ""}],
    "skills": {"technical": [], "soft": []},
    "certifications": [],
    "raw_text": "Plain text version of the resume"
}"""
        
        user_prompt = f"""Please tailor this resume for the following job:

**Job Title:** {job_title}
**Company:** {company_name}
**Job Description:**
{job_description}

**Required Skills:** {', '.join(required_skills or [])}

**Current Resume Data:**
{json.dumps(resume_data, indent=2)}

Tailor the resume to highlight relevant experience and skills for this specific role."""
        
        response = self._call_openai(system_prompt, user_prompt, temperature=0.6)
        
        try:
            # Try to parse as JSON
            if response.startswith('{'):
                return json.loads(response)
            # Try to extract JSON from markdown code block
            if '```json' in response:
                json_str = response.split('```json')[1].split('```')[0]
                return json.loads(json_str)
            if '```' in response:
                json_str = response.split('```')[1].split('```')[0]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        # Return original with raw_text if parsing fails
        return {
            **resume_data,
            'raw_text': response,
            'tailored': True,
            'target_job': job_title,
            'target_company': company_name
        }
    
    def generate_cover_letter(
        self,
        resume_data: Dict[str, Any],
        job_title: str,
        job_description: str,
        company_name: str,
        template_style: str = 'professional',
        custom_points: List[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a cover letter for a specific job
        """
        style_guidelines = {
            'professional': 'Formal, business-appropriate tone with clear structure',
            'modern': 'Slightly casual but professional, showing personality while maintaining professionalism',
            'creative': 'More expressive and unique, suitable for creative industries',
            'technical': 'Focus on technical achievements and specific technologies'
        }
        
        system_prompt = f"""You are an expert cover letter writer. 
Create compelling, personalized cover letters that highlight the candidate's relevant experience.

Style: {style_guidelines.get(template_style, style_guidelines['professional'])}

Guidelines:
1. Address specific requirements from the job description
2. Highlight 2-3 most relevant achievements
3. Show genuine interest in the company
4. Keep it concise (3-4 paragraphs)
5. Include a clear call to action
6. Be authentic and avoid generic phrases

Return the cover letter as a JSON object with this structure:
{{
    "recipient_name": "Hiring Manager",
    "recipient_title": "",
    "company_name": "{company_name}",
    "company_address": "",
    "date": "Current date",
    "greeting": "Dear Hiring Manager,",
    "opening_paragraph": "Strong opening that grabs attention",
    "body_paragraphs": ["Paragraph about relevant experience", "Paragraph about skills and achievements"],
    "closing_paragraph": "Strong closing with call to action",
    "signature": "Sincerely,",
    "sender_name": "Candidate name",
    "plain_text": "Full plain text version"
}}"""
        
        custom_points_text = ""
        if custom_points:
            custom_points_text = f"\n\n**Include these specific points:**\n" + "\n".join(f"- {point}" for point in custom_points)
        
        user_prompt = f"""Generate a cover letter for this job application:

**Job Title:** {job_title}
**Company:** {company_name}
**Job Description:**
{job_description}

**Candidate's Background:**
{json.dumps(resume_data, indent=2)}
{custom_points_text}

Create a compelling cover letter that showcases why this candidate is an excellent fit."""
        
        response = self._call_openai(system_prompt, user_prompt, temperature=0.7)
        
        try:
            if response.startswith('{'):
                return json.loads(response)
            if '```json' in response:
                json_str = response.split('```json')[1].split('```')[0]
                return json.loads(json_str)
            if '```' in response:
                json_str = response.split('```')[1].split('```')[0]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        # Return basic structure with the response as content
        return {
            'recipient_name': 'Hiring Manager',
            'company_name': company_name,
            'date': '',
            'greeting': 'Dear Hiring Manager,',
            'opening_paragraph': response[:500] if len(response) > 500 else response,
            'body_paragraphs': [],
            'closing_paragraph': 'I look forward to the opportunity to discuss how I can contribute to your team.',
            'signature': 'Sincerely,',
            'sender_name': resume_data.get('contact', {}).get('name', 'Applicant'),
            'plain_text': response
        }
    
    def suggest_improvements(
        self,
        resume_text: str,
        job_description: str
    ) -> Dict[str, Any]:
        """
        Suggest improvements for a resume based on job description
        """
        system_prompt = """You are a resume optimization expert. 
Analyze the resume against the job description and provide actionable suggestions.

Return suggestions as a JSON object:
{
    "overall_score": 75,
    "strengths": ["List of strong points"],
    "weaknesses": ["List of areas to improve"],
    "keyword_suggestions": ["Keywords to add"],
    "formatting_tips": ["Formatting improvements"],
    "content_suggestions": ["Specific content changes"]
}"""
        
        user_prompt = f"""Analyze this resume against the job description:

**Resume:**
{resume_text}

**Job Description:**
{job_description}

Provide specific, actionable suggestions to improve the resume's fit for this role."""
        
        response = self._call_openai(system_prompt, user_prompt, temperature=0.5)
        
        try:
            if response.startswith('{'):
                return json.loads(response)
            if '```json' in response:
                json_str = response.split('```json')[1].split('```')[0]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        return {
            'overall_score': 0,
            'strengths': [],
            'weaknesses': [],
            'keyword_suggestions': [],
            'formatting_tips': [],
            'content_suggestions': [response]
        }
