"""Digest generation and formatting for paper digests."""

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from .config import Config, get_config
from .semantic_scholar import Paper


@dataclass
class Digest:
    """A paper digest containing filtered papers."""

    papers: List[Paper]
    generated_at: str
    topics: List[str]
    period: str  # "daily" or "weekly"
    total_searched: int = 0
    total_after_venue_filter: int = 0


class DigestGenerator:
    """Generate paper digests in various formats."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self.console = Console()

    def create_digest(
        self,
        papers: List[Paper],
        topics: List[str],
        period: str = "daily",
        total_searched: int = 0,
        total_after_venue_filter: int = 0,
    ) -> Digest:
        """Create a digest from a list of papers."""
        # Limit to configured digest size
        limited_papers = papers[: self.config.digest_size]

        return Digest(
            papers=limited_papers,
            generated_at=datetime.now().isoformat(),
            topics=topics,
            period=period,
            total_searched=total_searched,
            total_after_venue_filter=total_after_venue_filter,
        )

    def format_console(self, digest: Digest) -> None:
        """Output digest to console with rich formatting."""
        # Header
        self.console.print()
        self.console.print(
            Panel(
                f"[bold cyan]Papervisor {digest.period.title()} Digest[/bold cyan]\n"
                f"Generated: {digest.generated_at[:10]}\n"
                f"Topics: {', '.join(digest.topics)}",
                title="📚 Paper Digest",
                border_style="cyan",
            )
        )

        # Stats
        self.console.print(
            f"\n[dim]Found {digest.total_searched} papers → "
            f"{digest.total_after_venue_filter} from target venues → "
            f"{len(digest.papers)} relevant papers[/dim]\n"
        )

        if not digest.papers:
            self.console.print("[yellow]No papers found matching your criteria.[/yellow]")
            return

        # Papers
        for i, paper in enumerate(digest.papers, 1):
            score_color = self._get_score_color(paper.relevance_score)
            score_str = f"[{score_color}]{paper.relevance_score:.2f}[/{score_color}]" if paper.relevance_score else "[dim]N/A[/dim]"

            # Paper panel
            authors_str = ", ".join(paper.authors[:3])
            if len(paper.authors) > 3:
                authors_str += " et al."

            content = f"""[bold]{paper.title}[/bold]

[dim]{authors_str}[/dim]
[cyan]{paper.venue or 'Unknown Venue'}[/cyan] • {paper.year or 'Unknown Year'} • Citations: {paper.citation_count}

{self._truncate_abstract(paper.abstract)}

[link={paper.url}]🔗 View Paper[/link]"""

            self.console.print(
                Panel(
                    content,
                    title=f"#{i} [Relevance: {score_str}]",
                    border_style="blue",
                )
            )
            self.console.print()

    def _get_score_color(self, score: Optional[float]) -> str:
        """Get color based on relevance score."""
        if score is None:
            return "dim"
        if score >= 0.8:
            return "green"
        if score >= 0.6:
            return "yellow"
        if score >= 0.4:
            return "orange3"
        return "red"

    def _truncate_abstract(self, abstract: Optional[str], max_length: int = 300) -> str:
        """Truncate abstract for display."""
        if not abstract:
            return "[dim]No abstract available[/dim]"

        if len(abstract) <= max_length:
            return abstract

        return abstract[:max_length].rsplit(" ", 1)[0] + "..."

    def format_markdown(self, digest: Digest) -> str:
        """Format digest as Markdown."""
        lines = [
            f"# Papervisor {digest.period.title()} Digest",
            f"",
            f"**Generated:** {digest.generated_at[:10]}",
            f"**Topics:** {', '.join(digest.topics)}",
            f"",
            f"---",
            f"",
            f"**Statistics:** {digest.total_searched} searched → {digest.total_after_venue_filter} from target venues → {len(digest.papers)} relevant",
            f"",
        ]

        for i, paper in enumerate(digest.papers, 1):
            score_str = f"{paper.relevance_score:.2f}" if paper.relevance_score else "N/A"
            authors_str = ", ".join(paper.authors[:3])
            if len(paper.authors) > 3:
                authors_str += " et al."

            lines.extend([
                f"## {i}. {paper.title}",
                f"",
                f"**Relevance Score:** {score_str}",
                f"",
                f"**Authors:** {authors_str}",
                f"",
                f"**Venue:** {paper.venue or 'Unknown'} ({paper.year or 'Unknown Year'})",
                f"",
                f"**Citations:** {paper.citation_count}",
                f"",
                f"**Abstract:**",
                f"> {paper.abstract or 'No abstract available'}",
                f"",
                f"[View Paper]({paper.url})",
                f"",
                f"---",
                f"",
            ])

        return "\n".join(lines)

    def format_json(self, digest: Digest) -> str:
        """Format digest as JSON."""
        data = {
            "generated_at": digest.generated_at,
            "period": digest.period,
            "topics": digest.topics,
            "statistics": {
                "total_searched": digest.total_searched,
                "total_after_venue_filter": digest.total_after_venue_filter,
                "total_relevant": len(digest.papers),
            },
            "papers": [
                {
                    "rank": i,
                    "paper_id": p.paper_id,
                    "title": p.title,
                    "abstract": p.abstract,
                    "authors": p.authors,
                    "venue": p.venue,
                    "year": p.year,
                    "url": p.url,
                    "citation_count": p.citation_count,
                    "relevance_score": p.relevance_score,
                }
                for i, p in enumerate(digest.papers, 1)
            ],
        }
        return json.dumps(data, indent=2)

    def format_table(self, digest: Digest) -> None:
        """Output digest as a compact table."""
        table = Table(title=f"Papervisor {digest.period.title()} Digest")

        table.add_column("#", style="dim", width=3)
        table.add_column("Title", style="cyan", max_width=50)
        table.add_column("Venue", style="green")
        table.add_column("Year", style="yellow")
        table.add_column("Score", style="magenta")
        table.add_column("Citations", style="blue")

        for i, paper in enumerate(digest.papers, 1):
            score_str = f"{paper.relevance_score:.2f}" if paper.relevance_score else "N/A"
            title = paper.title[:47] + "..." if len(paper.title) > 50 else paper.title

            table.add_row(
                str(i),
                title,
                paper.venue or "Unknown",
                str(paper.year or "?"),
                score_str,
                str(paper.citation_count),
            )

        self.console.print(table)

    def save_digest(
        self,
        digest: Digest,
        output_dir: str = "digests",
        format: str = "markdown",
    ) -> Path:
        """Save digest to file."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        extension = {"markdown": "md", "json": "json", "text": "txt"}.get(format, "txt")

        filename = output_path / f"digest_{digest.period}_{timestamp}.{extension}"

        if format == "markdown":
            content = self.format_markdown(digest)
        elif format == "json":
            content = self.format_json(digest)
        else:
            content = self.format_markdown(digest)

        filename.write_text(content)

        return filename
