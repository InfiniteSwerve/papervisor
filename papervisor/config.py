"""Configuration settings for Papervisor."""

import os
from dataclasses import dataclass, field
from typing import List

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    """Application configuration."""

    # API keys
    openai_api_key: str = field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY", "")
    )
    semantic_scholar_api_key: str = field(
        default_factory=lambda: os.getenv("SEMANTIC_SCHOLAR_API_KEY", "")
    )

    # Target venues for filtering
    target_venues: List[str] = field(
        default_factory=lambda: [
            "NeurIPS",
            "Neural Information Processing Systems",
            "ICML",
            "International Conference on Machine Learning",
            "ICLR",
            "International Conference on Learning Representations",
            "CVPR",
            "Conference on Computer Vision and Pattern Recognition",
        ]
    )

    # Default topics for relevance scoring
    default_topics: List[str] = field(
        default_factory=lambda: [
            topic.strip()
            for topic in os.getenv(
                "TOPICS",
                "medical imaging, OCT, self-supervised learning, vision transformers",
            ).split(",")
        ]
    )

    # Digest settings
    digest_size: int = field(
        default_factory=lambda: int(os.getenv("DIGEST_SIZE", "10"))
    )

    # Semantic Scholar API settings
    semantic_scholar_base_url: str = "https://api.semanticscholar.org/graph/v1"

    # LLM settings
    llm_model: str = "gpt-4o-mini"
    relevance_threshold: float = 0.6  # Minimum score to include in digest


def get_config() -> Config:
    """Get application configuration."""
    return Config()
