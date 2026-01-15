"""CLI entry point for Papervisor."""

import sys
from datetime import datetime
from typing import List, Optional

import click
from rich.console import Console

from .config import Config, get_config
from .digest import DigestGenerator
from .filters import VenueFilter
from .llm_scorer import LLMScorer, KeywordScorer, get_scorer
from .semantic_scholar import SemanticScholarClient


console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """Papervisor - Academic paper filtering and digest tool.

    Pull papers from Semantic Scholar, filter by top ML venues,
    and score relevance to your research topics.
    """
    pass


@cli.command()
@click.option(
    "--period",
    "-p",
    type=click.Choice(["daily", "weekly"]),
    default="weekly",
    help="Digest period (daily=7 days, weekly=30 days)",
)
@click.option(
    "--topics",
    "-t",
    multiple=True,
    help="Research topics for relevance scoring (can be specified multiple times)",
)
@click.option(
    "--year",
    "-y",
    type=int,
    default=None,
    help="Filter to specific year (default: current and previous year)",
)
@click.option(
    "--limit",
    "-l",
    type=int,
    default=10,
    help="Maximum papers in digest",
)
@click.option(
    "--min-score",
    "-s",
    type=float,
    default=0.4,
    help="Minimum relevance score (0.0-1.0)",
)
@click.option(
    "--output",
    "-o",
    type=click.Choice(["console", "table", "markdown", "json"]),
    default="console",
    help="Output format",
)
@click.option(
    "--save",
    is_flag=True,
    help="Save digest to file",
)
@click.option(
    "--no-llm",
    is_flag=True,
    help="Use keyword scoring instead of LLM",
)
def digest(
    period: str,
    topics: tuple,
    year: Optional[int],
    limit: int,
    min_score: float,
    output: str,
    save: bool,
    no_llm: bool,
):
    """Generate a paper digest based on your research interests.

    Examples:

        # Weekly digest with default topics
        papervisor digest

        # Daily digest with custom topics
        papervisor digest -p daily -t "medical imaging" -t "transformers"

        # Save as markdown
        papervisor digest --save -o markdown

        # Filter to 2024 papers only
        papervisor digest -y 2024
    """
    config = get_config()

    # Use provided topics or defaults
    topic_list = list(topics) if topics else config.default_topics

    console.print(f"[cyan]🔍 Searching for papers...[/cyan]")
    console.print(f"[dim]Topics: {', '.join(topic_list)}[/dim]")
    console.print(f"[dim]Period: {period}[/dim]\n")

    # Initialize clients
    ss_client = SemanticScholarClient(config)
    venue_filter = VenueFilter(config)

    # Determine year range
    if year:
        search_year = year
    else:
        current_year = datetime.now().year
        search_year = current_year

    # Search for papers across topics
    all_papers = []
    seen_ids = set()

    with console.status("[bold green]Fetching papers from Semantic Scholar..."):
        for topic in topic_list:
            papers = ss_client.search_papers(
                query=topic,
                limit=100,
                year_range=(search_year - 1, search_year),
            )

            for paper in papers:
                if paper.paper_id not in seen_ids:
                    seen_ids.add(paper.paper_id)
                    all_papers.append(paper)

    total_searched = len(all_papers)
    console.print(f"[green]✓[/green] Found {total_searched} papers")

    # Apply venue filter
    with console.status("[bold green]Filtering by venue..."):
        venue_filtered = venue_filter.filter_papers(all_papers)

    total_venue_filtered = len(venue_filtered)
    console.print(
        f"[green]✓[/green] {total_venue_filtered} papers from target venues "
        f"(NeurIPS, ICML, ICLR, CVPR)"
    )

    if not venue_filtered:
        console.print(
            "\n[yellow]No papers found from target venues. "
            "Try broadening your search or checking different years.[/yellow]"
        )
        return

    # Score papers for relevance
    if no_llm or not config.openai_api_key:
        if not no_llm:
            console.print(
                "[yellow]No OpenAI API key found, using keyword scoring[/yellow]"
            )
        scorer = KeywordScorer(topics=topic_list, config=config)
    else:
        scorer = LLMScorer(config)

    with console.status("[bold green]Scoring paper relevance..."):
        scored_papers = scorer.score_papers(
            venue_filtered,
            topics=topic_list if isinstance(scorer, LLMScorer) else None,
            min_score=min_score,
        )

    console.print(
        f"[green]✓[/green] {len(scored_papers)} papers above relevance threshold ({min_score})"
    )

    # Generate digest
    generator = DigestGenerator(config)
    config.digest_size = limit

    paper_digest = generator.create_digest(
        papers=scored_papers,
        topics=topic_list,
        period=period,
        total_searched=total_searched,
        total_after_venue_filter=total_venue_filtered,
    )

    # Output
    console.print()
    if output == "console":
        generator.format_console(paper_digest)
    elif output == "table":
        generator.format_table(paper_digest)
    elif output == "markdown":
        md_content = generator.format_markdown(paper_digest)
        console.print(md_content)
    elif output == "json":
        json_content = generator.format_json(paper_digest)
        console.print(json_content)

    # Save if requested
    if save:
        save_format = "json" if output == "json" else "markdown"
        filepath = generator.save_digest(paper_digest, format=save_format)
        console.print(f"\n[green]✓[/green] Saved digest to: {filepath}")


@cli.command()
@click.argument("query")
@click.option(
    "--limit",
    "-l",
    type=int,
    default=20,
    help="Maximum results",
)
@click.option(
    "--year",
    "-y",
    type=int,
    default=None,
    help="Filter to specific year",
)
@click.option(
    "--venue-filter/--no-venue-filter",
    default=True,
    help="Apply venue filtering",
)
def search(query: str, limit: int, year: Optional[int], venue_filter: bool):
    """Search for papers with a specific query.

    Examples:

        papervisor search "vision transformers medical imaging"

        papervisor search "self-supervised learning" -y 2024 -l 10
    """
    config = get_config()
    ss_client = SemanticScholarClient(config)
    vf = VenueFilter(config)

    year_range = (year, year) if year else None

    with console.status("[bold green]Searching..."):
        papers = ss_client.search_papers(
            query=query,
            limit=limit,
            year_range=year_range,
        )

    if venue_filter:
        papers = vf.filter_papers(papers)

    if not papers:
        console.print("[yellow]No papers found[/yellow]")
        return

    console.print(f"\n[green]Found {len(papers)} papers:[/green]\n")

    for i, paper in enumerate(papers, 1):
        authors = ", ".join(paper.authors[:2])
        if len(paper.authors) > 2:
            authors += " et al."

        console.print(
            f"[cyan]{i}.[/cyan] [bold]{paper.title}[/bold]\n"
            f"   [dim]{authors}[/dim]\n"
            f"   {paper.venue or 'Unknown'} ({paper.year or '?'}) • "
            f"Citations: {paper.citation_count}\n"
            f"   [link={paper.url}]{paper.url}[/link]\n"
        )


@cli.command()
def topics():
    """Show configured research topics."""
    config = get_config()

    console.print("\n[bold cyan]Configured Research Topics:[/bold cyan]\n")
    for topic in config.default_topics:
        console.print(f"  • {topic}")

    console.print(
        "\n[dim]Configure topics in .env file or use --topics flag[/dim]\n"
    )


@cli.command()
def venues():
    """Show target venues for filtering."""
    config = get_config()

    console.print("\n[bold cyan]Target Venues:[/bold cyan]\n")

    venues_display = [
        ("NeurIPS", "Conference on Neural Information Processing Systems"),
        ("ICML", "International Conference on Machine Learning"),
        ("ICLR", "International Conference on Learning Representations"),
        ("CVPR", "Conference on Computer Vision and Pattern Recognition"),
    ]

    for abbrev, full in venues_display:
        console.print(f"  • [bold]{abbrev}[/bold] - {full}")

    console.print()


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
