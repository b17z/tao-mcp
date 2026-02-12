"""CLI for Bittensor MCP management."""

from pathlib import Path

import click

from .indexer.chunker import chunk_documents
from .indexer.downloader import (
    BITTENSOR_REPOS,
    download_repos,
    get_bits_files,
    get_btcli_files,
    get_btwallet_files,
    get_docs_files,
    get_miners_files,
    get_sdk_files,
    get_substrate_interface_files,
    get_subtensor_files,
    get_template_files,
    get_validators_files,
)
from .indexer.embedder import BittensorSearcher, embed_and_store

DEFAULT_DATA_DIR = Path.home() / ".bittensor-mcp"


def _collect_all_files(data_path: Path) -> dict[str, list[Path]]:
    """Collect files from all repositories."""
    return {
        "subtensor": get_subtensor_files(data_path / "subtensor"),
        "bittensor": get_sdk_files(data_path / "bittensor"),
        "btcli": get_btcli_files(data_path / "btcli"),
        "btwallet": get_btwallet_files(data_path / "btwallet"),
        "async-substrate-interface": get_substrate_interface_files(
            data_path / "async-substrate-interface"
        ),
        "subnet-template": get_template_files(data_path / "subnet-template"),
        "validators": get_validators_files(data_path / "validators"),
        "miners": get_miners_files(data_path / "miners"),
        "bits": get_bits_files(data_path / "bits"),
        "developer-docs": get_docs_files(data_path / "developer-docs"),
    }


@click.group()
def main():
    """Bittensor MCP - RAG-powered Bittensor search."""
    pass


@main.command()
@click.option(
    "--data-dir", type=click.Path(), default=str(DEFAULT_DATA_DIR), help="Data directory"
)
@click.option("--force", is_flag=True, help="Force re-download")
@click.option("--repo", multiple=True, help="Specific repos to download (default: all)")
def download(data_dir: str, force: bool, repo: tuple):
    """Download Bittensor repositories from GitHub."""
    data_path = Path(data_dir)
    click.echo(f"Downloading to {data_path}...")

    repos_to_download = list(repo) if repo else None
    results = download_repos(data_path, repos=repos_to_download, force=force)

    click.echo("\nDownloaded repositories:")
    for name, path in results.items():
        click.echo(f"  {name}: {path}")


@main.command()
@click.option(
    "--data-dir", type=click.Path(), default=str(DEFAULT_DATA_DIR), help="Data directory"
)
@click.option("--chunk-size", default=1000, help="Chunk size in characters")
@click.option("--chunk-overlap", default=200, help="Chunk overlap in characters")
def index(data_dir: str, chunk_size: int, chunk_overlap: int):
    """Build vector index from downloaded repositories."""
    data_path = Path(data_dir)
    db_path = data_path / "lancedb"

    click.echo("Collecting files...")
    all_files = _collect_all_files(data_path)

    # Display file counts
    click.echo("\nFiles found:")
    total_files = 0
    for repo_name, files in all_files.items():
        if files:
            click.echo(f"  {repo_name}: {len(files)} files")
            total_files += len(files)

    if total_files == 0:
        click.echo("Error: No files found. Run 'download' first.")
        raise click.Abort()

    click.echo(f"\nTotal: {total_files} files")

    click.echo("\nChunking documents...")
    chunks = chunk_documents(
        subtensor_files=all_files["subtensor"],
        sdk_files=(
            all_files["bittensor"]
            + all_files["btcli"]
            + all_files["btwallet"]
            + all_files["async-substrate-interface"]
        ),
        bits_files=all_files["bits"],
        docs_files=all_files["developer-docs"],
        template_files=(
            all_files["subnet-template"]
            + all_files["validators"]
            + all_files["miners"]
        ),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        base_path=data_path,
    )
    click.echo(f"Created {len(chunks)} chunks")

    click.echo("\nEmbedding and storing...")
    count = embed_and_store(chunks, db_path)
    click.echo(f"Indexed {count} chunks to {db_path}")


@main.command()
@click.option(
    "--data-dir", type=click.Path(), default=str(DEFAULT_DATA_DIR), help="Data directory"
)
@click.option("--force", is_flag=True, help="Force re-download")
def build(data_dir: str, force: bool):
    """Full build: download and index."""
    data_path = Path(data_dir)

    # Download
    click.echo("=== Downloading repositories ===")
    results = download_repos(data_path, force=force)
    click.echo(f"Downloaded {len(results)} repositories")

    # Collect files
    click.echo("\n=== Collecting files ===")
    all_files = _collect_all_files(data_path)

    total_files = sum(len(files) for files in all_files.values())
    click.echo(f"Found {total_files} files across {len(BITTENSOR_REPOS)} repos")

    # Chunk
    click.echo("\n=== Chunking documents ===")
    chunks = chunk_documents(
        subtensor_files=all_files["subtensor"],
        sdk_files=(
            all_files["bittensor"]
            + all_files["btcli"]
            + all_files["btwallet"]
            + all_files["async-substrate-interface"]
        ),
        bits_files=all_files["bits"],
        docs_files=all_files["developer-docs"],
        template_files=(
            all_files["subnet-template"]
            + all_files["validators"]
            + all_files["miners"]
        ),
        base_path=data_path,
    )
    click.echo(f"Created {len(chunks)} chunks")

    # Embed and store
    click.echo("\n=== Building vector index ===")
    db_path = data_path / "lancedb"
    count = embed_and_store(chunks, db_path)

    click.echo("\n=== Build complete ===")
    click.echo(f"Indexed {count} chunks to {db_path}")


@main.command()
@click.argument("query")
@click.option(
    "--data-dir", type=click.Path(), default=str(DEFAULT_DATA_DIR), help="Data directory"
)
@click.option("--limit", default=5, help="Max results")
def search(query: str, data_dir: str, limit: int):
    """Search the indexed content."""
    data_path = Path(data_dir)
    db_path = data_path / "lancedb"

    if not db_path.exists():
        click.echo("Error: Index not found. Run 'build' first.")
        raise click.Abort()

    searcher = BittensorSearcher(db_path)
    results = searcher.search(query, limit=limit)

    for i, r in enumerate(results, 1):
        click.echo(f"\n--- Result {i} (score: {r['score']:.3f}) ---")
        click.echo(f"Type: {r['chunk_type']} | Section: {r['section']}")
        if r.get("pallet"):
            click.echo(f"Pallet: {r['pallet']}")
        if r.get("module"):
            click.echo(f"Module: {r['module']}")
        click.echo(f"Source: {r['source']}")
        click.echo(f"\n{r['content'][:500]}...")


@main.command()
@click.option(
    "--data-dir", type=click.Path(), default=str(DEFAULT_DATA_DIR), help="Data directory"
)
def status(data_dir: str):
    """Show index status."""
    data_path = Path(data_dir)

    click.echo(f"Data directory: {data_path}")
    click.echo(f"  Exists: {data_path.exists()}")

    click.echo("\nRepositories:")
    for name, config in BITTENSOR_REPOS.items():
        repo_path = data_path / name
        if repo_path.exists():
            status_icon = click.style("✓", fg="green")
            click.echo(f"  {status_icon} {name} ({config['language']})")
        else:
            status_icon = click.style("✗", fg="red")
            click.echo(f"  {status_icon} {name} (not downloaded)")

    db_path = data_path / "lancedb"
    click.echo(f"\nVector index: {db_path}")
    click.echo(f"  Exists: {db_path.exists()}")

    if db_path.exists():
        try:
            searcher = BittensorSearcher(db_path)
            stats = searcher.get_stats()
            click.echo(f"  Total chunks: {stats['total_chunks']}")
        except (OSError, ValueError, KeyError) as e:
            click.echo(f"  Error reading index: {e}")


if __name__ == "__main__":
    main()
