"""MCP server for Bittensor search."""

import logging
from pathlib import Path
from typing import TypedDict

from fastmcp import FastMCP

from .expert.guidance import get_expert_guidance, list_guidance_topics
from .indexer.embedder import BittensorSearcher, SearchResult

logger = logging.getLogger(__name__)

# Initialize MCP server
mcp = FastMCP("bittensor-mcp")

# Default paths
DEFAULT_DATA_DIR = Path.home() / ".bittensor-mcp"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "lancedb"

# GitHub URL mappings for source references
GITHUB_REPOS = {
    # Core infrastructure
    "subtensor": {
        "url": "https://github.com/opentensor/subtensor",
        "branch": "main",
    },
    "bittensor": {
        "url": "https://github.com/opentensor/bittensor",
        "branch": "master",
    },
    "btcli": {
        "url": "https://github.com/opentensor/btcli",
        "branch": "main",
    },
    "btwallet": {
        "url": "https://github.com/opentensor/btwallet",
        "branch": "main",
    },
    "async-substrate-interface": {
        "url": "https://github.com/opentensor/async-substrate-interface",
        "branch": "master",
    },
    # Subnet development
    "subnet-template": {
        "url": "https://github.com/opentensor/bittensor-subnet-template",
        "branch": "main",
    },
    "validators": {
        "url": "https://github.com/opentensor/validators",
        "branch": "main",
    },
    "miners": {
        "url": "https://github.com/opentensor/miners",
        "branch": "main",
    },
    # Documentation & specs
    "bits": {
        "url": "https://github.com/opentensor/bits",
        "branch": "main",
    },
    "developer-docs": {
        "url": "https://github.com/opentensor/developer-docs",
        "branch": "main",
    },
}


class SearchResultWithUrl(TypedDict, total=False):
    """Search result with optional GitHub URL."""

    content: str
    source: str
    repo: str
    section: str
    chunk_type: str
    score: float
    pallet: str | None
    module: str | None
    bit_number: str | None
    language: str | None
    github_url: str


def _add_github_url(result: SearchResult) -> SearchResultWithUrl:
    """
    Add github_url field to a search result using repo + relative source path.

    Args:
        result: Search result with 'repo' and 'source' fields

    Returns:
        Result dict with github_url added if repo is recognized
    """
    output: SearchResultWithUrl = dict(result)  # type: ignore[assignment]
    repo = result.get("repo", "")
    source = result.get("source", "")

    if repo and source and repo in GITHUB_REPOS:
        repo_info = GITHUB_REPOS[repo]
        output["github_url"] = f"{repo_info['url']}/blob/{repo_info['branch']}/{source}"

    return output

# Subnet information (notable subnets as of Feb 2026)
NOTABLE_SUBNETS = {
    0: {"name": "Root Network", "purpose": "Governance, emission distribution"},
    1: {"name": "Text Prompting", "purpose": "LLM inference and prompting"},
    2: {"name": "Machine Translation", "purpose": "Translation services"},
    3: {"name": "Data Scraping", "purpose": "Web data collection"},
    4: {"name": "Multi-Modality", "purpose": "Image/text generation"},
    5: {"name": "Image Generation", "purpose": "Text-to-image models"},
    8: {"name": "Time Series Prediction", "purpose": "Financial predictions"},
    9: {"name": "Pre-training", "purpose": "LLM pre-training compute"},
    18: {"name": "Cortex.t", "purpose": "Synthetic data generation"},
    19: {"name": "Vision", "purpose": "Computer vision tasks"},
    21: {"name": "Omega", "purpose": "Knowledge graphs"},
}


def get_searcher() -> BittensorSearcher:
    """Get or create Bittensor searcher."""
    return BittensorSearcher(DEFAULT_DB_PATH)


@mcp.tool()
def bt_health() -> dict:
    """
    Check health of the Bittensor MCP server.

    Returns:
        Health status with component checks
    """
    status = {
        "healthy": True,
        "checks": {},
    }

    if DEFAULT_DB_PATH.exists():
        status["checks"]["index_exists"] = "ok"
        try:
            searcher = get_searcher()
            searcher.search("test", limit=1)
            status["checks"]["search"] = "ok"
        except (OSError, ValueError, KeyError) as e:
            logger.warning("Health check search failed: %s", e)
            status["checks"]["search"] = f"error: {e}"
            status["healthy"] = False
    else:
        status["checks"]["index_exists"] = "missing"
        status["healthy"] = False

    status["paths"] = {
        "data_dir": str(DEFAULT_DATA_DIR),
        "db_path": str(DEFAULT_DB_PATH),
    }

    return status


@mcp.tool()
def bt_search(query: str, limit: int = 5) -> list[dict]:
    """
    Search Bittensor documentation, SDK, and specs.

    This is the primary search tool - searches across all indexed content
    including subtensor pallets, Python SDK, BITs, and documentation.

    Args:
        query: Search query (e.g., "stake delegation", "synapse protocol")
        limit: Maximum results to return

    Returns:
        List of relevant chunks with source, similarity score, and github_url
    """
    searcher = get_searcher()
    results = searcher.search(query, limit=limit)
    return [_add_github_url(r) for r in results]


@mcp.tool()
def bt_search_pallets(query: str, pallet: str | None = None, limit: int = 5) -> list[dict]:
    """
    Search subtensor pallets (Rust blockchain code).

    Args:
        query: Search query
        pallet: Optional pallet name filter (e.g., "subtensor", "balances")
        limit: Maximum results

    Returns:
        List of pallet code chunks with github_url
    """
    searcher = get_searcher()

    if pallet:
        results = searcher.search_pallet(pallet, query)
        return [_add_github_url(r) for r in results]

    results = searcher.search(query, limit=limit * 2)
    filtered = [r for r in results if r.get("language") == "rust"][:limit]
    return [_add_github_url(r) for r in filtered]


@mcp.tool()
def bt_search_sdk(query: str, limit: int = 5) -> list[dict]:
    """
    Search Bittensor Python SDK code.

    Args:
        query: Search query (e.g., "wallet creation", "dendrite")
        limit: Maximum results

    Returns:
        List of SDK code chunks with github_url
    """
    searcher = get_searcher()
    results = searcher.search_sdk(query)[:limit]
    return [_add_github_url(r) for r in results]


@mcp.tool()
def bt_search_bits(query: str, limit: int = 5) -> list[dict]:
    """
    Search Bittensor Improvement Tenets (BITs).

    BITs are Bittensor's improvement proposals, similar to EIPs for Ethereum.

    Args:
        query: Search query
        limit: Maximum results

    Returns:
        List of BIT chunks with proposal metadata and github_url
    """
    searcher = get_searcher()
    results = searcher.search_bits(query)[:limit]
    return [_add_github_url(r) for r in results]


@mcp.tool()
def bt_search_docs(query: str, limit: int = 5) -> list[dict]:
    """
    Search Bittensor developer documentation.

    Args:
        query: Search query
        limit: Maximum results

    Returns:
        List of documentation chunks with github_url
    """
    searcher = get_searcher()
    results = searcher.search_docs(query)[:limit]
    return [_add_github_url(r) for r in results]


@mcp.tool()
def bt_list_subnets() -> list[dict]:
    """
    List notable Bittensor subnets.

    Returns:
        List of subnets with their purpose
    """
    return [
        {"netuid": netuid, **info}
        for netuid, info in NOTABLE_SUBNETS.items()
    ]


@mcp.tool()
def bt_expert_guidance(topic: str) -> dict | None:
    """
    Get curated expert guidance on Bittensor topics.

    Provides nuanced knowledge beyond what's in the docs, including
    development patterns, common gotchas, and best practices.

    Args:
        topic: Topic to get guidance on (e.g., "subnets", "validators", "tao")

    Returns:
        Expert guidance with key points, gotchas, and references
    """
    guidance = get_expert_guidance(topic)

    if guidance:
        return {
            "topic": topic,
            "summary": guidance.summary,
            "key_points": guidance.key_points,
            "gotchas": guidance.gotchas,
            "references": guidance.references,
        }

    available = list_guidance_topics()
    return {
        "topic": topic,
        "error": f"No guidance found for '{topic}'",
        "available_topics": available,
    }


@mcp.tool()
def bt_get_index_stats() -> dict:
    """
    Get statistics about the indexed content.

    Returns:
        Index statistics including chunk counts by type
    """
    try:
        searcher = get_searcher()
        stats = searcher.get_stats()

        # Add data directory info
        stats["data_dir"] = str(DEFAULT_DATA_DIR)
        stats["repos"] = []

        for repo in ["subtensor", "bittensor", "bits", "developer-docs", "subnet-template"]:
            repo_path = DEFAULT_DATA_DIR / repo
            if repo_path.exists():
                stats["repos"].append(repo)

        return stats

    except (OSError, ValueError, KeyError) as e:
        logger.error("Failed to get index stats: %s", e)
        return {"error": str(e), "suggestion": "Run 'bittensor-mcp build' to create the index"}


def run():
    """Run the MCP server."""
    mcp.run()


if __name__ == "__main__":
    run()
