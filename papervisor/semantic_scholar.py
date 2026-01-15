"""Semantic Scholar API client for fetching papers."""

import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional

import requests

from .config import Config, get_config


@dataclass
class Paper:
    """Represents an academic paper."""

    paper_id: str
    title: str
    abstract: Optional[str]
    authors: List[str]
    venue: Optional[str]
    year: Optional[int]
    publication_date: Optional[str]
    url: str
    citation_count: int = 0
    relevance_score: Optional[float] = None

    def __str__(self) -> str:
        authors_str = ", ".join(self.authors[:3])
        if len(self.authors) > 3:
            authors_str += " et al."
        return f"{self.title} ({self.venue}, {self.year}) - {authors_str}"


class SemanticScholarClient:
    """Client for Semantic Scholar API."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self.base_url = self.config.semantic_scholar_base_url
        self.session = requests.Session()

        if self.config.semantic_scholar_api_key:
            self.session.headers["x-api-key"] = self.config.semantic_scholar_api_key

    def _make_request(
        self, endpoint: str, params: Optional[dict] = None, retries: int = 3
    ) -> Optional[dict]:
        """Make a request to the Semantic Scholar API with retry logic."""
        url = f"{self.base_url}/{endpoint}"

        for attempt in range(retries):
            try:
                response = self.session.get(url, params=params, timeout=30)

                if response.status_code == 429:
                    # Rate limited, wait and retry
                    wait_time = 2 ** (attempt + 1)
                    time.sleep(wait_time)
                    continue

                response.raise_for_status()
                return response.json()

            except requests.RequestException as e:
                if attempt < retries - 1:
                    time.sleep(2 ** (attempt + 1))
                else:
                    print(f"Failed to fetch from {url}: {e}")
                    return None

        return None

    def search_papers(
        self,
        query: str,
        limit: int = 100,
        year_range: Optional[tuple] = None,
        fields: Optional[List[str]] = None,
    ) -> List[Paper]:
        """Search for papers matching a query."""
        if fields is None:
            fields = [
                "paperId",
                "title",
                "abstract",
                "authors",
                "venue",
                "year",
                "publicationDate",
                "url",
                "citationCount",
            ]

        params = {
            "query": query,
            "limit": min(limit, 100),  # API max is 100
            "fields": ",".join(fields),
        }

        if year_range:
            params["year"] = f"{year_range[0]}-{year_range[1]}"

        result = self._make_request("paper/search", params)

        if not result or "data" not in result:
            return []

        return [self._parse_paper(p) for p in result["data"] if p]

    def search_by_venue(
        self,
        venue: str,
        year: Optional[int] = None,
        limit: int = 100,
    ) -> List[Paper]:
        """Search for papers from a specific venue."""
        query = f"venue:{venue}"
        year_range = (year, year) if year else None
        return self.search_papers(query, limit=limit, year_range=year_range)

    def get_recent_papers(
        self,
        query: str,
        days: int = 7,
        limit: int = 100,
    ) -> List[Paper]:
        """Get papers published in the last N days."""
        current_year = datetime.now().year
        # Search with current year, then filter by date
        papers = self.search_papers(
            query, limit=limit, year_range=(current_year - 1, current_year)
        )

        cutoff_date = datetime.now() - timedelta(days=days)

        recent_papers = []
        for paper in papers:
            if paper.publication_date:
                try:
                    pub_date = datetime.strptime(paper.publication_date, "%Y-%m-%d")
                    if pub_date >= cutoff_date:
                        recent_papers.append(paper)
                except ValueError:
                    # If date parsing fails, include the paper
                    recent_papers.append(paper)
            else:
                # If no date, include by year
                if paper.year and paper.year >= current_year:
                    recent_papers.append(paper)

        return recent_papers

    def bulk_search_venues(
        self,
        venues: List[str],
        topics: List[str],
        year: Optional[int] = None,
        limit_per_query: int = 50,
    ) -> List[Paper]:
        """Search for papers across multiple venues and topics."""
        all_papers = {}

        for topic in topics:
            for venue in venues:
                # Construct search query
                query = f"{topic}"
                year_range = (year, year) if year else None

                papers = self.search_papers(
                    query, limit=limit_per_query, year_range=year_range
                )

                # Filter by venue and deduplicate
                for paper in papers:
                    if paper.paper_id not in all_papers:
                        if self._matches_venue(paper.venue, venues):
                            all_papers[paper.paper_id] = paper

                # Rate limiting
                time.sleep(0.5)

        return list(all_papers.values())

    def _matches_venue(self, paper_venue: Optional[str], target_venues: List[str]) -> bool:
        """Check if paper venue matches any target venue."""
        if not paper_venue:
            return False

        paper_venue_lower = paper_venue.lower()

        for venue in target_venues:
            venue_lower = venue.lower()
            if venue_lower in paper_venue_lower or paper_venue_lower in venue_lower:
                return True

        return False

    def _parse_paper(self, data: dict) -> Paper:
        """Parse API response into Paper object."""
        authors = []
        if "authors" in data and data["authors"]:
            authors = [a.get("name", "") for a in data["authors"] if a]

        return Paper(
            paper_id=data.get("paperId", ""),
            title=data.get("title", "Unknown Title"),
            abstract=data.get("abstract"),
            authors=authors,
            venue=data.get("venue"),
            year=data.get("year"),
            publication_date=data.get("publicationDate"),
            url=data.get("url", f"https://www.semanticscholar.org/paper/{data.get('paperId', '')}"),
            citation_count=data.get("citationCount", 0),
        )
