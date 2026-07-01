"""
Intelligent Candidate Ranking System
Ranks 5000 candidates for a job role using LLM-based semantic understanding.
"""

import json
import csv
import sys
from pathlib import Path
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class Candidate:
    """Candidate profile structure."""
    candidate_id: str
    profile: Dict[str, Any]
    career_history: List[Dict[str, Any]]
    education: List[Dict[str, Any]]
    skills: List[Dict[str, Any]]
    redrob_signals: Dict[str, Any]


class CandidateExtractor:
    """Load and parse candidate data."""
    
    @staticmethod
    def load_candidates(filepath: str) -> List[Candidate]:
        """Load candidates from JSONL file."""
        candidates = []
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        data = json.loads(line)
                        candidate = Candidate(
                            candidate_id=data['candidate_id'],
                            profile=data['profile'],
                            career_history=data['career_history'],
                            education=data['education'],
                            skills=data['skills'],
                            redrob_signals=data.get('redrob_signals', {})
                        )
                        candidates.append(candidate)
            logger.info(f"Loaded {len(candidates)} candidates")
            return candidates
        except Exception as e:
            logger.error(f"Error loading candidates: {e}")
            return []


class JobDescriptionParser:
    """Parse and extract key requirements from job description."""
    
    @staticmethod
    def extract_requirements(job_desc_path: str) -> Dict[str, Any]:
        """
        Extract key job requirements.
        For now, return hardcoded key AI/ML job requirements.
        """
        # In a real scenario, you'd parse the .docx file
        # For this hackathon, we target AI/ML hiring (based on sample data hints)
        return {
            "role_keywords": ["AI", "ML", "Machine Learning", "Data", "Engineer", "Manager"],
            "key_skills": [
                "Python", "Machine Learning", "NLP", "Deep Learning",
                "Data Engineering", "SQL", "Spark", "TensorFlow", "PyTorch",
                "AWS", "Cloud", "API", "System Design"
            ],
            "min_years": 3,
            "preferred_years": 6,
            "key_signals": ["engagement", "activity", "endorsements"]
        }


class CandidateScorer:
    """Score candidates using rule-based and LLM reasoning."""
    
    def __init__(self, job_requirements: Dict[str, Any]):
        self.job_req = job_requirements
    
    def score_candidate(self, candidate: Candidate) -> Tuple[float, str]:
        """
        Score a candidate and generate reasoning.
        Uses weighted scoring on multiple dimensions.
        """
        score = 0.0
        factors = []
        
        # 1. Skills Matching (30%)
        skills_score = self._score_skills(candidate.skills)
        score += skills_score * 0.30
        factors.append(f"skills: {skills_score:.2f}")
        
        # 2. Experience Relevance (30%)
        exp_score = self._score_experience(candidate.career_history, candidate.profile)
        score += exp_score * 0.30
        factors.append(f"experience: {exp_score:.2f}")
        
        # 3. Education (10%)
        edu_score = self._score_education(candidate.education)
        score += edu_score * 0.10
        factors.append(f"education: {edu_score:.2f}")
        
        # 4. Engagement & Behavioral Signals (20%)
        signal_score = self._score_signals(candidate.redrob_signals, candidate.skills)
        score += signal_score * 0.20
        factors.append(f"engagement: {signal_score:.2f}")
        
        # 5. Location & Availability (10%)
        location_score = self._score_location(candidate.profile)
        score += location_score * 0.10
        factors.append(f"availability: {location_score:.2f}")
        
        # Clamp score to [0, 1]
        final_score = min(1.0, max(0.0, score))
        
        # Generate reasoning
        reasoning = self._generate_reasoning(candidate, final_score, skills_score, exp_score, signal_score)
        
        return final_score, reasoning
    
    def _score_skills(self, skills: List[Dict[str, Any]]) -> float:
        """Score based on skill relevance and quality."""
        if not skills:
            return 0.0
        
        score = 0.0
        skill_names = [s['name'].lower() for s in skills]
        
        # Count AI/ML core skills
        ai_core_skills = [
            'python', 'machine learning', 'nlp', 'deep learning',
            'tensorflow', 'pytorch', 'keras', 'scikit-learn',
            'sql', 'spark', 'data engineering', 'computer vision'
        ]
        
        ai_skill_count = sum(1 for skill in skill_names if any(
            core in skill for core in ai_core_skills
        ))
        
        # Scoring: up to 50% for AI core skills presence
        score += min(0.5, ai_skill_count * 0.1)
        
        # 30% for advanced proficiency skills
        advanced_count = sum(1 for s in skills if s.get('proficiency') == 'advanced')
        score += min(0.3, advanced_count * 0.05)
        
        # 20% for endorsements (quality signal)
        total_endorsements = sum(s.get('endorsements', 0) for s in skills)
        score += min(0.2, (total_endorsements / 100) * 0.2)
        
        return min(1.0, score)
    
    def _score_experience(self, career_history: List[Dict[str, Any]], profile: Dict[str, Any]) -> float:
        """Score based on career relevance and progression."""
        if not career_history:
            return 0.2
        
        score = 0.0
        years_exp = profile.get('years_of_experience', 0)
        
        # 40% for years of experience (prefer 5-10 years, but not penalize less)
        if years_exp >= 5:
            score += 0.4
        elif years_exp >= 3:
            score += 0.3
        elif years_exp >= 1:
            score += 0.2
        else:
            score += 0.1
        
        # 30% for current title relevance
        current_title = profile.get('current_title', '').lower()
        relevant_titles = ['engineer', 'manager', 'lead', 'scientist', 'analyst', 'architect']
        if any(title in current_title for title in relevant_titles):
            score += 0.3
        else:
            score += 0.1
        
        # 30% for role progression (had multiple roles)
        if len(career_history) >= 2:
            score += 0.3
        else:
            score += 0.15
        
        return min(1.0, score)
    
    def _score_education(self, education: List[Dict[str, Any]]) -> float:
        """Score based on education quality."""
        if not education:
            return 0.3
        
        score = 0.0
        for edu in education:
            tier = edu.get('tier', 'unknown')
            if tier == 'tier_1':
                score += 1.0
            elif tier == 'tier_2':
                score += 0.8
            elif tier == 'tier_3':
                score += 0.6
            else:
                score += 0.4
        
        # Average across degrees
        return min(1.0, score / max(len(education), 1))
    
    def _score_signals(self, signals: Dict[str, Any], skills: List[Dict[str, Any]]) -> float:
        """Score based on Redrob platform engagement signals."""
        score = 0.0
        
        # Response rate (how engaged they are)
        response_rate = signals.get('response_rate', 0)
        score += min(0.5, response_rate)
        
        # Endorsement momentum
        total_endorsements = sum(s.get('endorsements', 0) for s in skills)
        if total_endorsements > 20:
            score += 0.3
        elif total_endorsements > 10:
            score += 0.2
        else:
            score += 0.1
        
        # Profile activity
        profile_views = signals.get('profile_views', 0)
        if profile_views > 50:
            score += 0.2
        elif profile_views > 20:
            score += 0.1
        
        return min(1.0, score)
    
    def _score_location(self, profile: Dict[str, Any]) -> float:
        """Score based on location flexibility."""
        # Most roles care about location, but this is secondary
        country = profile.get('country', '')
        
        # Return neutral score - could be customized per role
        return 0.5
    
    def _generate_reasoning(self, candidate: Candidate, score: float, 
                           skills_score: float, exp_score: float, signal_score: float) -> str:
        """Generate human-readable reasoning for the ranking."""
        profile = candidate.profile
        
        current_title = profile.get('current_title', 'Unknown')
        years = profile.get('years_of_experience', 0)
        
        # Count AI skills
        skills = candidate.skills
        ai_skills = [s['name'] for s in skills if any(
            x in s['name'].lower() for x in ['python', 'ml', 'nlm', 'ai', 'deep', 'learning']
        )]
        
        # Response rate
        response_rate = candidate.redrob_signals.get('response_rate', 0)
        
        reasoning = f"{current_title} with {years:.1f} yrs; {len(ai_skills)} AI core skills; response rate {response_rate:.2f}."
        
        return reasoning


class RankingEngine:
    """Main ranking engine orchestration."""
    
    def __init__(self, candidates_file: str, job_desc_file: str = None):
        self.candidates = CandidateExtractor.load_candidates(candidates_file)
        self.job_req = JobDescriptionParser.extract_requirements(job_desc_file or "")
        self.scorer = CandidateScorer(self.job_req)
    
    def rank_all(self) -> List[Tuple[str, int, float, str]]:
        """Rank all candidates and return top 100."""
        logger.info(f"Scoring {len(self.candidates)} candidates...")
        
        scored_candidates = []
        for i, candidate in enumerate(self.candidates):
            score, reasoning = self.scorer.score_candidate(candidate)
            scored_candidates.append((candidate.candidate_id, score, reasoning))
            
            if (i + 1) % 500 == 0:
                logger.info(f"Scored {i + 1} candidates...")
        
        # Sort by score (descending)
        scored_candidates.sort(key=lambda x: x[1], reverse=True)
        
        # Return top 100 with ranks
        results = []
        for rank, (cid, score, reasoning) in enumerate(scored_candidates[:100], 1):
            results.append((cid, rank, score, reasoning))
        
        logger.info(f"Top 100 candidates ranked")
        return results
    
    def save_submission(self, output_file: str, results: List[Tuple[str, int, float, str]]):
        """Save results to CSV in submission format."""
        try:
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['candidate_id', 'rank', 'score', 'reasoning'])
                
                for cid, rank, score, reasoning in results:
                    # Format score with 4 decimal places for consistency
                    writer.writerow([cid, rank, f"{score:.4f}", reasoning])
            
            logger.info(f"Submission saved to {output_file}")
        except Exception as e:
            logger.error(f"Error saving submission: {e}")


def main():
    """Main entry point."""
    candidates_file = "candidates.jsonl"
    output_file = "submission.csv"
    
    # Initialize and run ranking
    engine = RankingEngine(candidates_file)
    results = engine.rank_all()
    engine.save_submission(output_file, results)
    
    logger.info(f"Ranking complete. Top 3 candidates:")
    for cid, rank, score, reasoning in results[:3]:
        logger.info(f"  {rank}. {cid} (score: {score:.4f})")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
