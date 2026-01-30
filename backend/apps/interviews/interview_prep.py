"""
AI-Powered Interview Preparation System
Generates practice questions, provides feedback, and simulates interviews
"""
import os
import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class QuestionType(Enum):
    """Types of interview questions"""
    BEHAVIORAL = "behavioral"
    TECHNICAL = "technical"
    SITUATIONAL = "situational"
    COMPETENCY = "competency"
    BRAINTEASER = "brainteaser"
    CASE_STUDY = "case_study"
    CULTURAL_FIT = "cultural_fit"


class DifficultyLevel(Enum):
    """Question difficulty levels"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"


@dataclass
class InterviewQuestion:
    """Represents an interview question"""
    id: str
    question: str
    question_type: QuestionType
    difficulty: DifficultyLevel
    category: str  # e.g., "Leadership", "Problem Solving", "Python", "System Design"
    sample_answer: str = ""
    tips: List[str] = field(default_factory=list)
    follow_up_questions: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'question': self.question,
            'question_type': self.question_type.value,
            'difficulty': self.difficulty.value,
            'category': self.category,
            'sample_answer': self.sample_answer,
            'tips': self.tips,
            'follow_up_questions': self.follow_up_questions,
            'keywords': self.keywords
        }


@dataclass
class PracticeSession:
    """Represents an interview practice session"""
    id: str
    job_title: str
    company: str
    questions: List[InterviewQuestion]
    responses: List[Dict[str, Any]] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    overall_score: float = 0.0
    feedback: str = ""
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'job_title': self.job_title,
            'company': self.company,
            'questions': [q.to_dict() for q in self.questions],
            'responses': self.responses,
            'started_at': self.started_at.isoformat(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'overall_score': self.overall_score,
            'feedback': self.feedback
        }


class InterviewPrepSystem:
    """
    AI-powered interview preparation system
    Generates questions, provides feedback, and tracks progress
    """
    
    # Common behavioral questions using STAR method
    BEHAVIORAL_QUESTIONS = [
        {
            'question': "Tell me about a time when you had to deal with a difficult coworker.",
            'category': "Conflict Resolution",
            'tips': ["Use STAR method", "Focus on resolution", "Show empathy"],
            'keywords': ["collaboration", "communication", "resolution", "empathy"]
        },
        {
            'question': "Describe a situation where you had to meet a tight deadline.",
            'category': "Time Management",
            'tips': ["Quantify results", "Explain prioritization", "Show adaptability"],
            'keywords': ["deadline", "prioritization", "time management", "pressure"]
        },
        {
            'question': "Tell me about a time you failed and what you learned from it.",
            'category': "Learning & Growth",
            'tips': ["Be honest", "Focus on learning", "Show growth mindset"],
            'keywords': ["failure", "learning", "improvement", "resilience"]
        },
        {
            'question': "Describe a project where you took initiative without being asked.",
            'category': "Initiative",
            'tips': ["Show proactive behavior", "Quantify impact", "Explain motivation"],
            'keywords': ["initiative", "proactive", "leadership", "ownership"]
        },
        {
            'question': "Tell me about a time you had to persuade others to accept your idea.",
            'category': "Influence",
            'tips': ["Show communication skills", "Explain your approach", "Highlight outcome"],
            'keywords': ["persuasion", "influence", "communication", "stakeholder"]
        },
    ]
    
    # Technical question templates by domain
    TECHNICAL_TEMPLATES = {
        'software_engineering': [
            "Explain the difference between {concept1} and {concept2}.",
            "How would you design a {system_type}?",
            "What are the trade-offs between {approach1} and {approach2}?",
            "Walk me through how you would debug {problem}.",
            "How would you optimize {performance_issue}?",
        ],
        'data_science': [
            "Explain how {algorithm} works and when you would use it.",
            "How would you handle {data_issue} in a dataset?",
            "What metrics would you use to evaluate {model_type}?",
            "Describe your approach to feature engineering for {problem}.",
            "How would you deploy {model} to production?",
        ],
        'product_management': [
            "How would you prioritize features for {product}?",
            "Walk me through how you would launch {feature}.",
            "How would you measure success for {initiative}?",
            "Describe your process for gathering user feedback.",
            "How would you handle a disagreement with engineering about scope?",
        ]
    }
    
    def __init__(self, config: Dict[str, Any] = None, ai_client=None):
        self.config = config or {}
        self.ai_client = ai_client
        self.sessions: Dict[str, PracticeSession] = {}
        self.question_bank: List[InterviewQuestion] = []
        self._session_counter = 0
        self._question_counter = 0
        
        # Initialize question bank
        self._initialize_question_bank()
        
        # Load saved sessions
        self._load_sessions()
    
    def _initialize_question_bank(self):
        """Initialize question bank with common questions"""
        for q in self.BEHAVIORAL_QUESTIONS:
            self.question_bank.append(InterviewQuestion(
                id=self._generate_question_id(),
                question=q['question'],
                question_type=QuestionType.BEHAVIORAL,
                difficulty=DifficultyLevel.MEDIUM,
                category=q['category'],
                tips=q['tips'],
                keywords=q['keywords']
            ))
    
    def _generate_session_id(self) -> str:
        """Generate unique session ID"""
        self._session_counter += 1
        return f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}_{self._session_counter}"
    
    def _generate_question_id(self) -> str:
        """Generate unique question ID"""
        self._question_counter += 1
        return f"q_{self._question_counter}"
    
    def generate_questions_for_job(
        self,
        job_title: str,
        company: str,
        job_description: str = "",
        num_questions: int = 10,
        question_types: List[QuestionType] = None
    ) -> List[InterviewQuestion]:
        """Generate interview questions tailored to a specific job"""
        questions = []
        
        if question_types is None:
            question_types = [QuestionType.BEHAVIORAL, QuestionType.TECHNICAL, QuestionType.SITUATIONAL]
        
        # Use AI to generate custom questions if available
        if self.ai_client and job_description:
            ai_questions = self._generate_ai_questions(job_title, company, job_description, num_questions)
            questions.extend(ai_questions)
        
        # Add from question bank
        bank_questions = self._get_relevant_questions(job_title, question_types, num_questions - len(questions))
        questions.extend(bank_questions)
        
        return questions[:num_questions]
    
    def _generate_ai_questions(
        self,
        job_title: str,
        company: str,
        job_description: str,
        num_questions: int
    ) -> List[InterviewQuestion]:
        """Use AI to generate custom interview questions"""
        questions = []
        
        try:
            prompt = f"""Generate {num_questions} interview questions for this position:

Job Title: {job_title}
Company: {company}
Job Description: {job_description[:1500]}

For each question, provide:
1. The question
2. Type (behavioral/technical/situational)
3. Category
4. Sample answer outline
5. Tips for answering
6. Possible follow-up questions

Format as JSON array."""

            if hasattr(self.ai_client, 'chat') and hasattr(self.ai_client.chat, 'completions'):
                response = self.ai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": "You are an expert interview coach."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7
                )
                
                content = response.choices[0].message.content
                
                # Parse JSON from response
                json_match = re.search(r'\[.*\]', content, re.DOTALL)
                if json_match:
                    ai_questions = json.loads(json_match.group())
                    
                    for q in ai_questions:
                        question = InterviewQuestion(
                            id=self._generate_question_id(),
                            question=q.get('question', ''),
                            question_type=QuestionType(q.get('type', 'behavioral').lower()),
                            difficulty=DifficultyLevel.MEDIUM,
                            category=q.get('category', 'General'),
                            sample_answer=q.get('sample_answer', ''),
                            tips=q.get('tips', []),
                            follow_up_questions=q.get('follow_up_questions', [])
                        )
                        questions.append(question)
        
        except Exception as e:
            logger.error(f"Failed to generate AI questions: {e}")
        
        return questions
    
    def _get_relevant_questions(
        self,
        job_title: str,
        question_types: List[QuestionType],
        num_questions: int
    ) -> List[InterviewQuestion]:
        """Get relevant questions from question bank"""
        relevant = [
            q for q in self.question_bank
            if q.question_type in question_types
        ]
        
        # Sort by relevance (placeholder - could use keyword matching)
        return relevant[:num_questions]
    
    def create_practice_session(
        self,
        job_title: str,
        company: str,
        job_description: str = "",
        num_questions: int = 10
    ) -> PracticeSession:
        """Create a new practice session"""
        questions = self.generate_questions_for_job(
            job_title, company, job_description, num_questions
        )
        
        session = PracticeSession(
            id=self._generate_session_id(),
            job_title=job_title,
            company=company,
            questions=questions
        )
        
        self.sessions[session.id] = session
        self._save_sessions()
        
        return session
    
    def submit_response(
        self,
        session_id: str,
        question_id: str,
        response: str,
        time_taken: int = 0  # seconds
    ) -> Dict[str, Any]:
        """Submit and evaluate a response"""
        session = self.sessions.get(session_id)
        if not session:
            return {'error': 'Session not found'}
        
        question = next((q for q in session.questions if q.id == question_id), None)
        if not question:
            return {'error': 'Question not found'}
        
        # Evaluate response
        evaluation = self._evaluate_response(question, response)
        
        # Store response
        session.responses.append({
            'question_id': question_id,
            'response': response,
            'time_taken': time_taken,
            'evaluation': evaluation,
            'submitted_at': datetime.now().isoformat()
        })
        
        self._save_sessions()
        
        return evaluation
    
    def _evaluate_response(self, question: InterviewQuestion, response: str) -> Dict[str, Any]:
        """Evaluate a response using AI or heuristics"""
        evaluation = {
            'score': 0,
            'strengths': [],
            'improvements': [],
            'keyword_coverage': 0,
            'star_method_used': False,
            'feedback': ""
        }
        
        # Check for STAR method components
        star_components = {
            'situation': ['situation', 'context', 'background', 'when', 'where'],
            'task': ['task', 'goal', 'objective', 'responsibility', 'challenge'],
            'action': ['action', 'did', 'implemented', 'created', 'led'],
            'result': ['result', 'outcome', 'achieved', 'improved', 'reduced']
        }
        
        response_lower = response.lower()
        star_found = []
        
        for component, keywords in star_components.items():
            if any(kw in response_lower for kw in keywords):
                star_found.append(component)
        
        evaluation['star_method_used'] = len(star_found) >= 3
        
        # Check keyword coverage
        if question.keywords:
            keywords_found = sum(1 for kw in question.keywords if kw.lower() in response_lower)
            evaluation['keyword_coverage'] = keywords_found / len(question.keywords) * 100
        
        # Calculate base score
        base_score = 50
        
        # Length check
        word_count = len(response.split())
        if word_count >= 100 and word_count <= 300:
            base_score += 10
            evaluation['strengths'].append("Good response length")
        elif word_count < 50:
            evaluation['improvements'].append("Response could be more detailed")
        elif word_count > 400:
            evaluation['improvements'].append("Consider being more concise")
        
        # STAR method bonus
        if evaluation['star_method_used']:
            base_score += 20
            evaluation['strengths'].append("Good use of STAR method structure")
        else:
            evaluation['improvements'].append("Consider using STAR method (Situation, Task, Action, Result)")
        
        # Keyword coverage bonus
        if evaluation['keyword_coverage'] >= 50:
            base_score += 15
            evaluation['strengths'].append("Good coverage of relevant keywords")
        else:
            evaluation['improvements'].append("Try to incorporate more relevant terms")
        
        # Specificity check
        if any(char.isdigit() for char in response):
            base_score += 5
            evaluation['strengths'].append("Good use of specific metrics/numbers")
        else:
            evaluation['improvements'].append("Add specific metrics or numbers to strengthen your answer")
        
        evaluation['score'] = min(base_score, 100)
        
        # Use AI for detailed feedback if available
        if self.ai_client:
            ai_feedback = self._get_ai_feedback(question, response)
            if ai_feedback:
                evaluation['feedback'] = ai_feedback
        else:
            evaluation['feedback'] = self._generate_basic_feedback(evaluation)
        
        return evaluation
    
    def _get_ai_feedback(self, question: InterviewQuestion, response: str) -> str:
        """Get AI-powered feedback on response"""
        try:
            prompt = f"""Evaluate this interview response:

Question: {question.question}
Category: {question.category}

Response: {response}

Provide constructive feedback in 2-3 sentences, highlighting one strength and one area for improvement."""

            if hasattr(self.ai_client, 'chat') and hasattr(self.ai_client.chat, 'completions'):
                result = self.ai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": "You are a supportive interview coach providing constructive feedback."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    max_tokens=200
                )
                
                return result.choices[0].message.content
        except Exception as e:
            logger.error(f"Failed to get AI feedback: {e}")
        
        return ""
    
    def _generate_basic_feedback(self, evaluation: Dict[str, Any]) -> str:
        """Generate basic feedback without AI"""
        feedback_parts = []
        
        if evaluation['strengths']:
            feedback_parts.append(f"Strengths: {', '.join(evaluation['strengths'][:2])}.")
        
        if evaluation['improvements']:
            feedback_parts.append(f"To improve: {evaluation['improvements'][0]}.")
        
        return " ".join(feedback_parts)
    
    def complete_session(self, session_id: str) -> Dict[str, Any]:
        """Complete a practice session and generate overall feedback"""
        session = self.sessions.get(session_id)
        if not session:
            return {'error': 'Session not found'}
        
        session.completed_at = datetime.now()
        
        # Calculate overall score
        if session.responses:
            scores = [r['evaluation']['score'] for r in session.responses]
            session.overall_score = sum(scores) / len(scores)
        
        # Generate overall feedback
        session.feedback = self._generate_session_feedback(session)
        
        self._save_sessions()
        
        return {
            'session_id': session_id,
            'overall_score': session.overall_score,
            'questions_answered': len(session.responses),
            'total_questions': len(session.questions),
            'feedback': session.feedback,
            'completed_at': session.completed_at.isoformat()
        }
    
    def _generate_session_feedback(self, session: PracticeSession) -> str:
        """Generate overall session feedback"""
        score = session.overall_score
        
        if score >= 80:
            return f"Excellent performance! You scored {score:.0f}%. Your responses demonstrated strong communication skills and relevant experience. Keep practicing to maintain this level."
        elif score >= 60:
            return f"Good job! You scored {score:.0f}%. Your answers show promise. Focus on using the STAR method more consistently and include specific metrics to strengthen your responses."
        else:
            return f"You scored {score:.0f}%. There's room for improvement. Practice structuring your answers using the STAR method and prepare more specific examples from your experience."
    
    def get_session_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get practice session history"""
        sessions = sorted(
            self.sessions.values(),
            key=lambda s: s.started_at,
            reverse=True
        )[:limit]
        
        return [s.to_dict() for s in sessions]
    
    def get_progress_stats(self) -> Dict[str, Any]:
        """Get interview prep progress statistics"""
        completed_sessions = [s for s in self.sessions.values() if s.completed_at]
        
        if not completed_sessions:
            return {
                'total_sessions': 0,
                'total_questions_answered': 0,
                'average_score': 0,
                'improvement_trend': 0,
                'strongest_category': None,
                'weakest_category': None
            }
        
        scores = [s.overall_score for s in completed_sessions]
        
        # Calculate improvement trend
        if len(scores) >= 2:
            recent = scores[:len(scores)//2]
            older = scores[len(scores)//2:]
            improvement = sum(recent) / len(recent) - sum(older) / len(older)
        else:
            improvement = 0
        
        # Find strongest/weakest categories
        category_scores = {}
        for session in completed_sessions:
            for response in session.responses:
                question = next(
                    (q for q in session.questions if q.id == response['question_id']),
                    None
                )
                if question:
                    if question.category not in category_scores:
                        category_scores[question.category] = []
                    category_scores[question.category].append(response['evaluation']['score'])
        
        category_averages = {
            cat: sum(scores) / len(scores)
            for cat, scores in category_scores.items()
            if scores
        }
        
        strongest = max(category_averages, key=category_averages.get) if category_averages else None
        weakest = min(category_averages, key=category_averages.get) if category_averages else None
        
        total_questions = sum(len(s.responses) for s in completed_sessions)
        
        return {
            'total_sessions': len(completed_sessions),
            'total_questions_answered': total_questions,
            'average_score': sum(scores) / len(scores),
            'improvement_trend': improvement,
            'strongest_category': strongest,
            'weakest_category': weakest,
            'category_breakdown': category_averages
        }
    
    def _load_sessions(self):
        """Load saved sessions"""
        sessions_file = self._get_storage_path()
        
        if os.path.exists(sessions_file):
            try:
                with open(sessions_file, 'r') as f:
                    data = json.load(f)
                
                for item in data.get('sessions', []):
                    questions = []
                    for q in item.get('questions', []):
                        questions.append(InterviewQuestion(
                            id=q['id'],
                            question=q['question'],
                            question_type=QuestionType(q['question_type']),
                            difficulty=DifficultyLevel(q['difficulty']),
                            category=q['category'],
                            sample_answer=q.get('sample_answer', ''),
                            tips=q.get('tips', []),
                            follow_up_questions=q.get('follow_up_questions', []),
                            keywords=q.get('keywords', [])
                        ))
                    
                    session = PracticeSession(
                        id=item['id'],
                        job_title=item['job_title'],
                        company=item['company'],
                        questions=questions,
                        responses=item.get('responses', []),
                        started_at=datetime.fromisoformat(item['started_at']),
                        completed_at=datetime.fromisoformat(item['completed_at']) if item.get('completed_at') else None,
                        overall_score=item.get('overall_score', 0),
                        feedback=item.get('feedback', '')
                    )
                    
                    self.sessions[session.id] = session
                
                self._session_counter = data.get('session_counter', 0)
                self._question_counter = data.get('question_counter', 0)
                
            except Exception as e:
                logger.error(f"Failed to load sessions: {e}")
    
    def _save_sessions(self):
        """Save sessions to storage"""
        sessions_file = self._get_storage_path()
        
        try:
            data = {
                'sessions': [s.to_dict() for s in self.sessions.values()],
                'session_counter': self._session_counter,
                'question_counter': self._question_counter
            }
            
            os.makedirs(os.path.dirname(sessions_file), exist_ok=True)
            
            with open(sessions_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save sessions: {e}")
    
    def _get_storage_path(self) -> str:
        """Get session storage path"""
        base_path = self.config.get('storage_path', os.path.expanduser('~/.aismartapply'))
        return os.path.join(base_path, 'interview_prep.json')


# Singleton instance
_interview_prep: Optional[InterviewPrepSystem] = None


def get_interview_prep(config: Dict[str, Any] = None, ai_client=None) -> InterviewPrepSystem:
    """Get or create interview prep system singleton"""
    global _interview_prep
    if _interview_prep is None:
        _interview_prep = InterviewPrepSystem(config, ai_client)
    return _interview_prep
