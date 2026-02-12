"""Generate embeddings and store in LanceDB."""

import contextlib
import logging
from pathlib import Path
from typing import Any, TypedDict

import lancedb
from sentence_transformers import SentenceTransformer

from .chunker import Chunk

logger = logging.getLogger(__name__)


DEFAULT_MODEL = "all-MiniLM-L6-v2"
TABLE_NAME = "bittensor_docs"


class SearchResult(TypedDict):
    """Typed search result."""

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


def embed_and_store(
    chunks: list[Chunk],
    db_path: Path,
    model_name: str = DEFAULT_MODEL,
    table_name: str = TABLE_NAME,
) -> int:
    """
    Generate embeddings for chunks and store in LanceDB.

    Args:
        chunks: List of document chunks
        db_path: Path to LanceDB database
        model_name: Sentence transformer model name
        table_name: Name of table to create/update

    Returns:
        Number of chunks embedded and stored
    """
    if not chunks:
        logger.warning("No chunks to embed")
        return 0

    logger.info("Loading embedding model: %s", model_name)
    model = SentenceTransformer(model_name)

    logger.info("Generating embeddings for %d chunks...", len(chunks))
    texts = [chunk.content for chunk in chunks]
    embeddings = model.encode(texts, show_progress_bar=True)

    # Prepare records for LanceDB
    records = []
    for chunk, embedding in zip(chunks, embeddings, strict=True):
        record = {
            "chunk_id": chunk.chunk_id,
            "content": chunk.content,
            "source": chunk.source,  # Repo-relative path
            "repo": chunk.repo,  # Repository name
            "section": chunk.section or "",
            "chunk_type": chunk.chunk_type,
            "vector": embedding.tolist(),
            # Metadata
            "language": chunk.metadata.get("language", ""),
            "pallet": chunk.metadata.get("pallet", ""),
            "module": chunk.metadata.get("module", ""),
            "bit_number": chunk.metadata.get("bit_number", ""),
            "title": chunk.metadata.get("title", ""),
            "status": chunk.metadata.get("status", ""),
        }
        records.append(record)

    # Store in LanceDB
    db_path.mkdir(parents=True, exist_ok=True)
    db = lancedb.connect(str(db_path))

    # Drop existing table if it exists (expected to fail if table doesn't exist)
    with contextlib.suppress(ValueError, KeyError):
        db.drop_table(table_name)

    logger.info("Storing %d records in LanceDB...", len(records))
    table = db.create_table(table_name, records)

    # Create vector index
    logger.info("Creating vector index...")
    table.create_index(metric="cosine", num_partitions=16, num_sub_vectors=32)

    logger.info("Successfully stored %d chunks in %s", len(records), db_path)
    return len(records)


class BittensorSearcher:
    """Search interface for Bittensor documents."""

    def __init__(
        self,
        db_path: Path,
        model_name: str = DEFAULT_MODEL,
        table_name: str = TABLE_NAME,
    ):
        self.db = lancedb.connect(str(db_path))
        self.table = self.db.open_table(table_name)
        self.model = SentenceTransformer(model_name)

    def search(
        self,
        query: str,
        limit: int = 5,
        chunk_type: str | None = None,
        pallet: str | None = None,
    ) -> list[SearchResult]:
        """
        Search for relevant chunks.

        Args:
            query: Search query
            limit: Maximum results
            chunk_type: Filter by chunk type
            pallet: Filter by pallet name

        Returns:
            List of matching chunks with scores
        """
        query_embedding = self.model.encode(query).tolist()

        fetch_limit = limit * 2 if (chunk_type or pallet) else limit
        results = self.table.search(query_embedding).limit(fetch_limit).to_list()

        matches: list[SearchResult] = []
        for r in results:
            if chunk_type and r.get("chunk_type") != chunk_type:
                continue
            if pallet and r.get("pallet") != pallet:
                continue

            matches.append({
                "content": r["content"],
                "source": r["source"],  # Repo-relative path
                "repo": r.get("repo", ""),  # Repository name
                "section": r["section"],
                "chunk_type": r["chunk_type"],
                "score": 1 - r["_distance"],
                "pallet": r.get("pallet"),
                "module": r.get("module"),
                "bit_number": r.get("bit_number"),
                "language": r.get("language"),
            })

            if len(matches) >= limit:
                break

        return matches

    def search_pallet(self, pallet_name: str, query: str = "") -> list[SearchResult]:
        """Search within a specific pallet."""
        if not query:
            query = f"pallet {pallet_name}"
        return self.search(query, limit=10, pallet=pallet_name)

    def search_sdk(self, query: str) -> list[SearchResult]:
        """Search SDK code."""
        results = self.search(query, limit=10)
        return [r for r in results if r.get("language") == "python"]

    def search_bits(self, query: str) -> list[SearchResult]:
        """Search BITs (improvement proposals)."""
        return self.search(query, limit=10, chunk_type="bit")

    def search_docs(self, query: str) -> list[SearchResult]:
        """Search documentation."""
        return self.search(query, limit=10, chunk_type="docs")

    def get_stats(self) -> dict[str, Any]:
        """Get index statistics."""
        count = self.table.count_rows()
        return {
            "total_chunks": count,
            "table_name": self.table.name,
        }
