"""Filtering logic for papers by venue and other criteria."""

from typing import List, Optional, Set

from .semantic_scholar import Paper
from .config import Config, get_config


# Venue aliases - map common abbreviations to full names and vice versa
VENUE_ALIASES = {
    # NeurIPS
    "neurips": ["neurips", "nips", "neural information processing systems"],
    # ICML
    "icml": ["icml", "international conference on machine learning"],
    # ICLR
    "iclr": ["iclr", "international conference on learning representations"],
    # CVPR
    "cvpr": ["cvpr", "conference on computer vision and pattern recognition", "computer vision and pattern recognition"],
    # Additional ML/AI venues you might want to include
    "eccv": ["eccv", "european conference on computer vision"],
    "iccv": ["iccv", "international conference on computer vision"],
    "aaai": ["aaai", "association for the advancement of artificial intelligence"],
    "acl": ["acl", "association for computational linguistics"],
    "emnlp": ["emnlp", "empirical methods in natural language processing"],
}


class VenueFilter:
    """Filter papers by venue."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self._build_venue_set()

    def _build_venue_set(self) -> None:
        """Build a set of normalized venue names for fast lookup."""
        self.accepted_venues: Set[str] = set()

        for venue in self.config.target_venues:
            normalized = venue.lower().strip()
            self.accepted_venues.add(normalized)

            # Add known aliases
            for key, aliases in VENUE_ALIASES.items():
                if normalized in aliases or key == normalized:
                    self.accepted_venues.update(aliases)

    def matches_venue(self, paper: Paper) -> bool:
        """Check if a paper's venue matches accepted venues."""
        if not paper.venue:
            return False

        venue_lower = paper.venue.lower().strip()

        # Direct match
        if venue_lower in self.accepted_venues:
            return True

        # Partial match - check if any accepted venue is contained in the paper's venue
        for accepted in self.accepted_venues:
            if accepted in venue_lower or venue_lower in accepted:
                return True

        return False

    def filter_papers(self, papers: List[Paper]) -> List[Paper]:
        """Filter a list of papers to only those from accepted venues."""
        return [p for p in papers if self.matches_venue(p)]

    def add_venue(self, venue: str) -> None:
        """Add a venue to the accepted list."""
        normalized = venue.lower().strip()
        self.accepted_venues.add(normalized)

        # Also add any known aliases
        for key, aliases in VENUE_ALIASES.items():
            if normalized in aliases or key == normalized:
                self.accepted_venues.update(aliases)


class YearFilter:
    """Filter papers by publication year."""

    def __init__(self, min_year: Optional[int] = None, max_year: Optional[int] = None):
        self.min_year = min_year
        self.max_year = max_year

    def matches(self, paper: Paper) -> bool:
        """Check if paper's year is within range."""
        if paper.year is None:
            return True  # Include papers without year info

        if self.min_year and paper.year < self.min_year:
            return False
        if self.max_year and paper.year > self.max_year:
            return False

        return True

    def filter_papers(self, papers: List[Paper]) -> List[Paper]:
        """Filter papers by year range."""
        return [p for p in papers if self.matches(p)]


class CompositeFilter:
    """Combine multiple filters."""

    def __init__(self):
        self.filters: List = []

    def add_filter(self, filter_obj) -> "CompositeFilter":
        """Add a filter to the composite."""
        self.filters.append(filter_obj)
        return self

    def filter_papers(self, papers: List[Paper]) -> List[Paper]:
        """Apply all filters in sequence."""
        result = papers
        for f in self.filters:
            result = f.filter_papers(result)
        return result


def create_default_filter(config: Optional[Config] = None) -> CompositeFilter:
    """Create default filter chain for top ML venues."""
    composite = CompositeFilter()
    composite.add_filter(VenueFilter(config))
    return composite
