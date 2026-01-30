"""
Learning Engine - ML-powered answer similarity and clustering.
"""

import hashlib
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from django.conf import settings

# Make ML imports optional and lazy to avoid import errors
HAS_ML = False
SentenceTransformer = None
AgglomerativeClustering = None
cosine_similarity = None
np = None

def _try_import_ml():
    """Lazily import ML libraries."""
    global HAS_ML, SentenceTransformer, AgglomerativeClustering, cosine_similarity, np
    if HAS_ML:
        return True
    try:
        from sentence_transformers import SentenceTransformer as _ST
        from sklearn.cluster import AgglomerativeClustering as _AC
        from sklearn.metrics.pairwise import cosine_similarity as _cs
        import numpy as _np
        SentenceTransformer = _ST
        AgglomerativeClustering = _AC
        cosine_similarity = _cs
        np = _np
        HAS_ML = True
        return True
    except (ImportError, Exception):
        return False


@dataclass
class SimilarQuestion:
    """A similar question match."""
    question_text: str
    answer_value: str
    similarity_score: float
    question_hash: str
    times_used: int


class LearningEngine:
    """
    Engine for learning from human input and finding similar questions.
    
    Uses semantic similarity to:
    - Find previously answered similar questions
    - Cluster questions for better organization
    - Improve answer suggestions over time
    """
    
    SIMILARITY_THRESHOLD = 0.75
    
    def __init__(self):
        self._model = None
        self._ml_available = HAS_ML
    
    @property
    def model(self):
        """Lazy load the embedding model."""
        if self._model is None:
            self._model = SentenceTransformer('all-MiniLM-L6-v2')
        return self._model
    
    def compute_question_hash(self, question_text: str) -> str:
        """Compute a hash for a question (for exact matching)."""
        normalized = question_text.lower().strip()
        return hashlib.sha256(normalized.encode()).hexdigest()
    
    def get_question_embedding(self, question_text: str) -> np.ndarray:
        """Get the embedding vector for a question."""
        return self.model.encode([question_text])[0]
    
    def find_similar_questions(
        self,
        question_text: str,
        learned_answers: List[Dict],
        threshold: float = None
    ) -> List[SimilarQuestion]:
        """
        Find similar questions from learned answers.
        
        Args:
            question_text: The new question to match
            learned_answers: List of dicts with question_text, answer_value, etc.
            threshold: Similarity threshold (default: SIMILARITY_THRESHOLD)
        
        Returns:
            List of SimilarQuestion objects, sorted by similarity
        """
        if not learned_answers:
            return []
        
        threshold = threshold or self.SIMILARITY_THRESHOLD
        
        # Get embedding for the new question
        query_embedding = self.get_question_embedding(question_text)
        
        # Get embeddings for all learned questions
        learned_texts = [la['question_text'] for la in learned_answers]
        learned_embeddings = self.model.encode(learned_texts)
        
        # Compute similarities
        similarities = cosine_similarity([query_embedding], learned_embeddings)[0]
        
        # Filter and sort by similarity
        results = []
        for i, sim in enumerate(similarities):
            if sim >= threshold:
                results.append(SimilarQuestion(
                    question_text=learned_answers[i]['question_text'],
                    answer_value=learned_answers[i]['answer_value'],
                    similarity_score=float(sim),
                    question_hash=learned_answers[i].get('question_hash', ''),
                    times_used=learned_answers[i].get('times_used', 0)
                ))
        
        # Sort by similarity (descending)
        results.sort(key=lambda x: x.similarity_score, reverse=True)
        
        return results
    
    def get_best_answer(
        self,
        question_text: str,
        learned_answers: List[Dict],
        min_confidence: float = 0.6
    ) -> Tuple[Optional[str], float, str]:
        """
        Get the best answer for a question based on learned data.
        
        Returns:
            Tuple of (answer, confidence, source)
        """
        similar = self.find_similar_questions(question_text, learned_answers)
        
        if not similar:
            return None, 0.0, 'no_match'
        
        best = similar[0]
        
        # Adjust confidence based on similarity and usage
        base_confidence = best.similarity_score
        
        # Boost confidence for frequently used answers
        usage_boost = min(0.1, best.times_used * 0.02)
        
        confidence = min(1.0, base_confidence + usage_boost)
        
        if confidence < min_confidence:
            return None, confidence, 'low_confidence'
        
        return best.answer_value, confidence, 'learned'
    
    def cluster_questions(
        self,
        questions: List[str],
        n_clusters: Optional[int] = None
    ) -> Dict[int, List[int]]:
        """
        Cluster similar questions together.
        
        Returns:
            Dict mapping cluster ID to list of question indices
        """
        if len(questions) < 2:
            return {0: list(range(len(questions)))}
        
        # Get embeddings
        embeddings = self.model.encode(questions)
        
        # Determine number of clusters if not specified
        if n_clusters is None:
            # Use silhouette analysis or simple heuristic
            n_clusters = max(1, len(questions) // 5)
        
        n_clusters = min(n_clusters, len(questions))
        
        # Perform clustering
        clustering = AgglomerativeClustering(
            n_clusters=n_clusters,
            metric='cosine',
            linkage='average'
        )
        
        labels = clustering.fit_predict(embeddings)
        
        # Group by cluster
        clusters = {}
        for i, label in enumerate(labels):
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(i)
        
        return clusters
    
    def suggest_answer_from_context(
        self,
        question_text: str,
        field_context: Dict,
        user_data: Dict
    ) -> Tuple[Optional[str], float, str]:
        """
        Suggest an answer based on question context and user data.
        Uses heuristics and patterns when no learned answer is available.
        """
        question_lower = question_text.lower()
        
        # Common patterns and their data sources
        patterns = [
            # Name patterns
            (['name', 'full name', 'your name'], 
             lambda: f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip()),
            
            # Work authorization
            (['authorized to work', 'legally authorized', 'right to work'],
             lambda: user_data.get('work_authorization', None)),
            
            # Sponsorship
            (['visa', 'sponsorship'],
             lambda: user_data.get('requires_sponsorship', None)),
            
            # Availability
            (['start', 'available', 'when can you'],
             lambda: user_data.get('availability', None)),
            
            # Salary
            (['salary', 'compensation', 'pay'],
             lambda: user_data.get('salary_expectation', None)),
            
            # How did you hear
            (['how did you hear', 'how did you find', 'where did you'],
             lambda: user_data.get('referral_source', None)),
        ]
        
        for keywords, value_func in patterns:
            if any(kw in question_lower for kw in keywords):
                value = value_func()
                if value:
                    return str(value), 0.7, 'context_inference'
        
        return None, 0.0, 'no_inference'
    
    def update_answer_confidence(
        self,
        question_hash: str,
        was_used: bool,
        was_modified: bool,
        feedback_positive: bool
    ) -> float:
        """
        Calculate updated confidence for an answer based on feedback.
        
        Returns:
            New confidence value
        """
        # Base adjustment factors
        used_adjustment = 0.05 if was_used else 0.0
        modified_adjustment = -0.1 if was_modified else 0.02
        feedback_adjustment = 0.1 if feedback_positive else -0.15
        
        total_adjustment = used_adjustment + modified_adjustment + feedback_adjustment
        
        return total_adjustment
    
    def extract_question_patterns(self, questions: List[str]) -> List[str]:
        """
        Extract common patterns from a list of similar questions.
        Useful for building question clusters.
        """
        if not questions:
            return []
        
        # Simple word frequency analysis
        from collections import Counter
        
        all_words = []
        for q in questions:
            words = q.lower().split()
            all_words.extend(words)
        
        # Get most common words (excluding stop words)
        stop_words = {'the', 'a', 'an', 'is', 'are', 'your', 'you', 'do', 'have', 'what', 'how'}
        word_counts = Counter(w for w in all_words if w not in stop_words)
        
        # Build pattern from common words
        common_words = [word for word, count in word_counts.most_common(5) if count > 1]
        
        if common_words:
            # Create regex pattern
            pattern = '.*' + '.*'.join(common_words) + '.*'
            return [pattern]
        
        return []
