"""LLM-based abstract scoring for relevance filtering."""

import json
from typing import List, Optional

from openai import OpenAI

from .config import Config, get_config
from .semantic_scholar import Paper


SCORING_PROMPT = """You are a research paper relevance scorer. Given an academic paper's title and abstract, score its relevance to the specified research topics.

Research Topics:
{topics}

Paper Title: {title}

Paper Abstract:
{abstract}

Score the paper's relevance from 0.0 to 1.0 where:
- 0.0-0.2: Not relevant at all
- 0.2-0.4: Tangentially related
- 0.4-0.6: Somewhat relevant
- 0.6-0.8: Highly relevant
- 0.8-1.0: Directly addresses the topics

Respond with ONLY a JSON object in this exact format:
{{"score": <float>, "reason": "<brief 1-sentence explanation>"}}
"""


class LLMScorer:
    """Score paper relevance using LLM."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self.client = None
        self._init_client()

    def _init_client(self) -> None:
        """Initialize OpenAI client."""
        if self.config.openai_api_key:
            self.client = OpenAI(api_key=self.config.openai_api_key)

    def score_paper(
        self,
        paper: Paper,
        topics: Optional[List[str]] = None,
    ) -> tuple[float, str]:
        """Score a single paper's relevance to topics.

        Returns:
            Tuple of (score, reason)
        """
        if not self.client:
            # No API key, return neutral score
            return 0.5, "LLM scoring disabled (no API key)"

        if not paper.abstract:
            return 0.3, "No abstract available"

        topics = topics or self.config.default_topics
        topics_str = "\n".join(f"- {t}" for t in topics)

        prompt = SCORING_PROMPT.format(
            topics=topics_str,
            title=paper.title,
            abstract=paper.abstract[:2000],  # Truncate long abstracts
        )

        try:
            response = self.client.chat.completions.create(
                model=self.config.llm_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=150,
            )

            content = response.choices[0].message.content.strip()

            # Parse JSON response
            result = json.loads(content)
            score = float(result.get("score", 0.5))
            reason = result.get("reason", "No reason provided")

            # Clamp score to valid range
            score = max(0.0, min(1.0, score))

            return score, reason

        except json.JSONDecodeError:
            # Try to extract score from non-JSON response
            return self._fallback_parse(content)
        except Exception as e:
            return 0.5, f"Scoring error: {str(e)}"

    def _fallback_parse(self, content: str) -> tuple[float, str]:
        """Try to extract score from malformed response."""
        import re

        # Look for a decimal number
        match = re.search(r"(\d+\.?\d*)", content)
        if match:
            try:
                score = float(match.group(1))
                if score > 1.0:
                    score = score / 10.0  # Handle scores like "7" meaning 0.7
                return min(1.0, max(0.0, score)), "Parsed from response"
            except ValueError:
                pass

        return 0.5, "Could not parse LLM response"

    def score_papers(
        self,
        papers: List[Paper],
        topics: Optional[List[str]] = None,
        min_score: Optional[float] = None,
    ) -> List[Paper]:
        """Score multiple papers and optionally filter by minimum score.

        Args:
            papers: List of papers to score
            topics: Topics for relevance scoring
            min_score: Minimum score threshold (default from config)

        Returns:
            List of papers with relevance_score set, sorted by score descending
        """
        min_score = min_score if min_score is not None else self.config.relevance_threshold

        scored_papers = []
        for paper in papers:
            score, reason = self.score_paper(paper, topics)
            paper.relevance_score = score

            if score >= min_score:
                scored_papers.append(paper)

        # Sort by relevance score descending
        scored_papers.sort(key=lambda p: p.relevance_score or 0, reverse=True)

        return scored_papers


class KeywordScorer:
    """Simple keyword-based scoring as fallback when no LLM is available."""

    def __init__(self, topics: Optional[List[str]] = None, config: Optional[Config] = None):
        self.config = config or get_config()
        self.topics = topics or self.config.default_topics
        self._build_keywords()

    def _build_keywords(self) -> None:
        """Build keyword set from topics."""
        self.keywords = set()
        for topic in self.topics:
            # Split topics into individual keywords
            words = topic.lower().replace("-", " ").split()
            self.keywords.update(words)

        # Remove common stop words
        stop_words = {"the", "a", "an", "in", "on", "for", "to", "of", "and", "or"}
        self.keywords -= stop_words

    def score_paper(self, paper: Paper) -> float:
        """Score paper based on keyword matches."""
        if not paper.abstract and not paper.title:
            return 0.0

        text = f"{paper.title} {paper.abstract or ''}".lower()

        matches = sum(1 for kw in self.keywords if kw in text)
        max_possible = len(self.keywords)

        if max_possible == 0:
            return 0.5

        # Scale score - more matches = higher score
        raw_score = matches / max_possible
        # Boost papers with multiple matches
        if matches >= 3:
            raw_score = min(1.0, raw_score * 1.5)

        return raw_score

    def score_papers(
        self,
        papers: List[Paper],
        min_score: float = 0.3,
    ) -> List[Paper]:
        """Score and filter papers by keyword relevance."""
        scored = []
        for paper in papers:
            score = self.score_paper(paper)
            paper.relevance_score = score
            if score >= min_score:
                scored.append(paper)

        scored.sort(key=lambda p: p.relevance_score or 0, reverse=True)
        return scored


def get_scorer(config: Optional[Config] = None) -> LLMScorer | KeywordScorer:
    """Get the best available scorer."""
    config = config or get_config()

    if config.openai_api_key:
        return LLMScorer(config)
    else:
        return KeywordScorer(config=config)
