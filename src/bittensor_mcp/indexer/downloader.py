"""Download Bittensor repositories from GitHub."""

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

from git import GitCommandError, InvalidGitRepositoryError, Repo

logger = logging.getLogger(__name__)

# Bittensor repositories to index
BITTENSOR_REPOS = {
    # ==========================================================================
    # CORE INFRASTRUCTURE
    # ==========================================================================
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
    "bittensor": {
        "url": "https://github.com/opentensor/bittensor.git",
        "branch": "master",
        "language": "python",
        "description": "Bittensor Python SDK",
        "sparse_paths": None,
    },
    "btcli": {
        "url": "https://github.com/opentensor/btcli.git",
        "branch": "main",
        "language": "python",
        "description": "Bittensor command line tool",
        "sparse_paths": None,
    },
    "btwallet": {
        "url": "https://github.com/opentensor/btwallet.git",
        "branch": "main",
        "language": "python",
        "description": "Bittensor wallet library",
        "sparse_paths": None,
    },
    "async-substrate-interface": {
        "url": "https://github.com/opentensor/async-substrate-interface.git",
        "branch": "master",
        "language": "python",
        "description": "Async Substrate interface for Bittensor",
        "sparse_paths": None,
    },
    # ==========================================================================
    # SUBNET DEVELOPMENT
    # ==========================================================================
    "subnet-template": {
        "url": "https://github.com/opentensor/bittensor-subnet-template.git",
        "branch": "main",
        "language": "python",
        "description": "Template for building subnets",
        "sparse_paths": None,
    },
    "validators": {
        "url": "https://github.com/opentensor/validators.git",
        "branch": "main",
        "language": "python",
        "description": "Reference validator implementations",
        "sparse_paths": None,
    },
    "miners": {
        "url": "https://github.com/opentensor/miners.git",
        "branch": "main",
        "language": "python",
        "description": "Reference miner implementations",
        "sparse_paths": None,
    },
    # ==========================================================================
    # DOCUMENTATION & SPECS
    # ==========================================================================
    "bits": {
        "url": "https://github.com/opentensor/bits.git",
        "branch": "main",
        "language": "markdown",
        "description": "Bittensor Improvement Tenets (BITs)",
        "sparse_paths": None,
    },
    "developer-docs": {
        "url": "https://github.com/opentensor/developer-docs.git",
        "branch": "main",
        "language": "markdown",
        "description": "Official developer documentation",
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


def get_btcli_files(btcli_dir: Path) -> list[Path]:
    """Get btcli Python source files."""
    if not btcli_dir.exists():
        return []

    # Main package
    src_dir = btcli_dir / "btcli"
    if src_dir.exists():
        return list(src_dir.rglob("*.py"))

    # Fallback to root
    return list(btcli_dir.rglob("*.py"))


def get_btwallet_files(wallet_dir: Path) -> list[Path]:
    """Get btwallet Python source files."""
    if not wallet_dir.exists():
        return []

    # Main package
    src_dir = wallet_dir / "btwallet"
    if src_dir.exists():
        return list(src_dir.rglob("*.py"))

    # Fallback to root
    return list(wallet_dir.rglob("*.py"))


def get_substrate_interface_files(interface_dir: Path) -> list[Path]:
    """Get async-substrate-interface Python source files."""
    if not interface_dir.exists():
        return []

    # Look for common package names
    for pkg_name in ["async_substrate_interface", "substrateinterface", "src"]:
        pkg_dir = interface_dir / pkg_name
        if pkg_dir.exists():
            return list(pkg_dir.rglob("*.py"))

    # Fallback to all Python files
    return list(interface_dir.rglob("*.py"))


def get_validators_files(validators_dir: Path) -> list[Path]:
    """Get validator implementation Python files."""
    if not validators_dir.exists():
        return []

    return list(validators_dir.rglob("*.py"))


def get_miners_files(miners_dir: Path) -> list[Path]:
    """Get miner implementation Python files."""
    if not miners_dir.exists():
        return []

    return list(miners_dir.rglob("*.py"))
