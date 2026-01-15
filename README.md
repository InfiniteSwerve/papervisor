# Papervisor

A command-line tool that pulls academic papers from Semantic Scholar, filters them by top ML/AI venues, and uses LLM-based scoring to find papers relevant to your research interests.

## Features

- **Semantic Scholar Integration**: Pull papers from the comprehensive Semantic Scholar database
- **Venue Filtering**: Focus on top-tier venues (NeurIPS, ICML, ICLR, CVPR)
- **LLM Relevance Scoring**: Use GPT to score abstracts for relevance to your research topics
- **Keyword Fallback**: Works without an OpenAI API key using keyword matching
- **Multiple Output Formats**: Console, table, Markdown, or JSON
- **Configurable Digests**: Daily or weekly digests with customizable size

## Installation

```bash
# Clone the repository
git clone https://github.com/InfiniteSwerve/papervisor.git
cd papervisor

# Install with UV
uv sync

# Or run directly without installing
uv run papervisor --help
```

## Configuration

Copy the example environment file and configure:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```bash
# OpenAI API key for LLM-based abstract scoring (optional but recommended)
OPENAI_API_KEY=your_openai_api_key_here

# Semantic Scholar API key (optional, for higher rate limits)
# Get one at: https://www.semanticscholar.org/product/api
SEMANTIC_SCHOLAR_API_KEY=

# Default topics for relevance filtering
TOPICS="medical imaging, OCT, self-supervised learning, vision transformers"

# Number of papers to include in digest
DIGEST_SIZE=10
```

## Usage

### Generate a Digest

```bash
# Weekly digest with default topics
uv run papervisor digest

# Daily digest
uv run papervisor digest -p daily

# Custom topics
uv run papervisor digest -t "medical imaging" -t "transformers" -t "segmentation"

# Filter to specific year
uv run papervisor digest -y 2024

# Save output to file
uv run papervisor digest --save -o markdown

# Table view for quick scanning
uv run papervisor digest -o table

# JSON output for programmatic use
uv run papervisor digest -o json

# Use keyword scoring instead of LLM
uv run papervisor digest --no-llm
```

### Search Papers

```bash
# Basic search
uv run papervisor search "vision transformers medical imaging"

# Search with year filter
uv run papervisor search "self-supervised learning" -y 2024

# Search without venue filtering
uv run papervisor search "attention mechanisms" --no-venue-filter
```

### View Configuration

```bash
# Show configured topics
uv run papervisor topics

# Show target venues
uv run papervisor venues
```

## Example Output

```
$ uv run papervisor digest -t "medical imaging" -t "vision transformers" -l 5

🔍 Searching for papers...
Topics: medical imaging, vision transformers
Period: weekly

✓ Found 156 papers
✓ 23 papers from target venues (NeurIPS, ICML, ICLR, CVPR)
✓ 8 papers above relevance threshold (0.4)

╭──────────────────── 📚 Paper Digest ────────────────────╮
│ Papervisor Weekly Digest                                │
│ Generated: 2025-01-15                                   │
│ Topics: medical imaging, vision transformers            │
╰─────────────────────────────────────────────────────────╯

Found 156 papers → 23 from target venues → 5 relevant papers

╭─────────── #1 [Relevance: 0.92] ───────────╮
│ Vision Transformers for Medical Image...   │
│ Smith, J., Johnson, A. et al.              │
│ CVPR • 2024 • Citations: 45                │
│                                            │
│ We present a novel approach to medical...  │
│                                            │
│ 🔗 View Paper                              │
╰────────────────────────────────────────────╯
```

## Target Venues

Papers are filtered to these top-tier ML/AI venues:

| Venue | Full Name |
|-------|-----------|
| NeurIPS | Conference on Neural Information Processing Systems |
| ICML | International Conference on Machine Learning |
| ICLR | International Conference on Learning Representations |
| CVPR | Conference on Computer Vision and Pattern Recognition |

## How It Works

1. **Search**: Query Semantic Scholar with your research topics
2. **Filter**: Keep only papers from target venues (NeurIPS, ICML, ICLR, CVPR)
3. **Score**: Use LLM to score each paper's abstract for relevance to your topics
4. **Rank**: Sort by relevance score and select top papers
5. **Output**: Format as digest with configurable output format

## API Keys

### OpenAI (Recommended)

For best relevance scoring, set up an OpenAI API key:
1. Get an API key from [OpenAI](https://platform.openai.com/api-keys)
2. Add to `.env`: `OPENAI_API_KEY=sk-...`

Without an API key, the tool falls back to keyword-based scoring.

### Semantic Scholar (Optional)

For higher rate limits:
1. Get an API key from [Semantic Scholar](https://www.semanticscholar.org/product/api)
2. Add to `.env`: `SEMANTIC_SCHOLAR_API_KEY=...`

## Project Structure

```
papervisor/
├── papervisor/
│   ├── __init__.py
│   ├── config.py           # Configuration management
│   ├── semantic_scholar.py # Semantic Scholar API client
│   ├── filters.py          # Venue and year filtering
│   ├── llm_scorer.py       # LLM-based relevance scoring
│   ├── digest.py           # Digest generation and formatting
│   └── main.py             # CLI entry point
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

## License

MIT
