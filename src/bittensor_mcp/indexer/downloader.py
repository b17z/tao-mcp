"""Download Bittensor repositories from GitHub."""

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

from git import GitCommandError, InvalidGitRepositoryError, Repo

logger = logging.getLogger(__name__)

# Bittensor repositories to index
BITTENSOR_REPOS = {
    # Core blockchain
    "subtensor": {
        "url": "https://github.com/opentensor/subtensor.git",
        "branch": "main",
        "language": "rust",
        "description": "Bittensor blockchain layer (Substrate)",
        "sparse_paths": [
            "pallets",
            "runtime",
            "primitives",
            "node",
        ],
    },
    # Python SDK
    "bittensor": {
        "url": "https://github.com/opentensor/bittensor.git",
        "branch": "master",
        "language": "python",
        "description": "Bittensor Python SDK",
        "sparse_paths": None,  # Full clone - it's the main SDK
    },
    # Improvement proposals
    "bits": {
        "url": "https://github.com/opentensor/bits.git",
        "branch": "main",
        "language": "markdown",
        "description": "Bittensor Improvement Tenets (BITs)",
        "sparse_paths": None,
    },
    # Subnet template
    "subnet-template": {
        "url": "https://github.com/opentensor/bittensor-subnet-template.git",
        "branch": "main",
        "language": "python",
        "description": "Template for building subnets",
        "sparse_paths": None,
    },
    # Developer docs (new location since June 2025)
    "developer-docs": {
        "url": "https://github.com/latent-to/developer-docs.git",
        "branch": "main",
        "language": "markdown",
        "description": "Developer documentation",
        "sparse_paths": None,
    },
}


@dataclass(frozen=True)
class RepoConfig:
    """Configuration for a repository."""

    url: str
    branch: str
    language: str
    description: str
    sparse_paths: list[str] | None = None


def download_repos(
    data_dir: Path,
    repos: list[str] | None = None,
    force: bool = False,
) -> dict[str, Path]:
    """
    Download Bittensor repositories.

    Args:
        data_dir: Directory to store downloaded repos
        repos: List of repo names to download (default: all)
        force: If True, re-download even if exists

    Returns:
        Dict mapping repo name to local path
    """
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    if repos is None:
        repos = list(BITTENSOR_REPOS.keys())

    results = {}
    for name in repos:
        if name not in BITTENSOR_REPOS:
            logger.warning("Unknown repo: %s", name)
            continue

        config = BITTENSOR_REPOS[name]
        repo_dir = data_dir / name

        if force and repo_dir.exists():
            shutil.rmtree(repo_dir)

        if not repo_dir.exists():
            logger.info("Cloning %s from %s...", name, config["url"])
            Repo.clone_from(
                config["url"],
                repo_dir,
                branch=config["branch"],
                depth=1,
            )
        else:
            logger.info("%s already exists, pulling latest...", name)
            try:
                repo = Repo(repo_dir)
                repo.remotes.origin.pull()
            except (GitCommandError, InvalidGitRepositoryError) as e:
                logger.warning("Pull failed for %s: %s, skipping", name, e)

        results[name] = repo_dir

    return results


def get_subtensor_files(subtensor_dir: Path) -> list[Path]:
    """Get Rust source files from subtensor."""
    files = []

    # Pallets (core blockchain logic)
    pallets_dir = subtensor_dir / "pallets"
    if pallets_dir.exists():
        files.extend(pallets_dir.rglob("*.rs"))

    # Runtime
    runtime_dir = subtensor_dir / "runtime"
    if runtime_dir.exists():
        files.extend(runtime_dir.rglob("*.rs"))

    # Primitives
    primitives_dir = subtensor_dir / "primitives"
    if primitives_dir.exists():
        files.extend(primitives_dir.rglob("*.rs"))

    return files


def get_sdk_files(sdk_dir: Path) -> list[Path]:
    """Get Python source files from Bittensor SDK."""
    bittensor_pkg = sdk_dir / "bittensor"
    if not bittensor_pkg.exists():
        return []

    return list(bittensor_pkg.rglob("*.py"))


def get_bits_files(bits_dir: Path) -> list[Path]:
    """Get BIT (improvement proposal) markdown files."""
    if not bits_dir.exists():
        return []

    return list(bits_dir.glob("bit-*.md")) + list(bits_dir.glob("BIT-*.md"))


def get_docs_files(docs_dir: Path) -> list[Path]:
    """Get documentation markdown files."""
    if not docs_dir.exists():
        return []

    return list(docs_dir.rglob("*.md"))


def get_template_files(template_dir: Path) -> list[Path]:
    """Get subnet template Python files."""
    if not template_dir.exists():
        return []

    files = []
    for pattern in ["*.py", "neurons/*.py", "template/*.py"]:
        files.extend(template_dir.glob(pattern))

    return files
