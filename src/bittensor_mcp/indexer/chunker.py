"""Chunk Bittensor documents for embedding."""

import hashlib
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from langchain_text_splitters import (
    Language,
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

logger = logging.getLogger(__name__)


def generate_chunk_id(
    project: str,
    source_type: str,
    source_file: str,
    chunk_index: int,
    content: str,
) -> str:
    """Generate a unique, deterministic chunk ID."""
    path_hash = hashlib.sha256(source_file.encode()).hexdigest()[:8]
    content_hash = hashlib.sha256(content.encode()).hexdigest()[:8]
    return f"{project}_{source_type}_{path_hash}_{chunk_index:04d}_{content_hash}"


@dataclass(frozen=True)
class Chunk:
    """A document chunk with metadata."""

    content: str
    source: str  # Repo-relative file path (e.g., pallets/subtensor/src/lib.rs)
    section: str | None
    chunk_type: str  # 'pallet', 'sdk', 'bit', 'docs', 'template'
    metadata: dict
    repo: str = ""  # Repository name (subtensor, bittensor, bits, developer-docs, subnet-template)
    chunk_id: str = ""


def chunk_documents(
    subtensor_files: list[Path],
    sdk_files: list[Path],
    bits_files: list[Path],
    docs_files: list[Path],
    template_files: list[Path],
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    base_path: Path | None = None,
) -> list[Chunk]:
    """
    Chunk all Bittensor documents for embedding.

    Args:
        subtensor_files: Rust files from subtensor
        sdk_files: Python files from SDK
        bits_files: BIT markdown files
        docs_files: Documentation markdown files
        template_files: Subnet template Python files
        chunk_size: Target chunk size
        chunk_overlap: Overlap between chunks
        base_path: Base path for relative paths (e.g., ~/.bittensor-mcp)

    Returns:
        List of chunks with metadata
    """
    chunks = []

    # Chunk subtensor (Rust)
    rust_splitter = RecursiveCharacterTextSplitter.from_language(
        language=Language.RUST,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    subtensor_base = base_path / "subtensor" if base_path else None
    for file in subtensor_files:
        chunks.extend(_chunk_rust_file(file, rust_splitter, subtensor_base, "subtensor"))

    # Chunk SDK (Python)
    python_splitter = RecursiveCharacterTextSplitter.from_language(
        language=Language.PYTHON,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    sdk_base = base_path / "bittensor" if base_path else None
    for file in sdk_files:
        chunks.extend(_chunk_python_file(file, python_splitter, "sdk", sdk_base, "bittensor"))

    # Chunk template (Python)
    template_base = base_path / "subnet-template" if base_path else None
    for file in template_files:
        chunks.extend(
            _chunk_python_file(file, python_splitter, "template", template_base, "subnet-template")
        )

    # Chunk BITs (Markdown)
    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")]
    )
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    bits_base = base_path / "bits" if base_path else None
    for file in bits_files:
        chunks.extend(_chunk_bit_file(file, md_splitter, text_splitter, bits_base, "bits"))

    # Chunk docs (Markdown)
    docs_base = base_path / "developer-docs" if base_path else None
    for file in docs_files:
        chunks.extend(
            _chunk_docs_file(file, md_splitter, text_splitter, docs_base, "developer-docs")
        )

    # Assign chunk IDs
    return _assign_chunk_ids(chunks)


def _chunk_rust_file(
    file_path: Path,
    splitter: RecursiveCharacterTextSplitter,
    repo_base: Path | None,
    repo_name: str,
) -> list[Chunk]:
    """Chunk a Rust source file."""
    chunks = []
    try:
        content = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        logger.warning("Failed to read %s: %s", file_path, e)
        return []

    # Get relative path within repo
    rel_path = str(file_path.relative_to(repo_base)) if repo_base else str(file_path)

    # Detect pallet name from path
    pallet_name = _extract_pallet_name(file_path)

    # Split into chunks
    text_chunks = splitter.split_text(content)

    for chunk_content in text_chunks:
        chunk_type = _detect_rust_chunk_type(chunk_content)

        chunks.append(
            Chunk(
                content=chunk_content,
                source=rel_path,
                section=pallet_name,
                chunk_type=chunk_type,
                metadata={
                    "language": "rust",
                    "pallet": pallet_name,
                    "file_name": file_path.name,
                },
                repo=repo_name,
            )
        )

    return chunks


def _chunk_python_file(
    file_path: Path,
    splitter: RecursiveCharacterTextSplitter,
    source_type: str,
    repo_base: Path | None,
    repo_name: str,
) -> list[Chunk]:
    """Chunk a Python source file."""
    chunks = []
    try:
        content = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        logger.warning("Failed to read %s: %s", file_path, e)
        return []

    # Get relative path within repo
    rel_path = str(file_path.relative_to(repo_base)) if repo_base else str(file_path)

    # Extract module info
    module_name = file_path.stem

    text_chunks = splitter.split_text(content)

    for chunk_content in text_chunks:
        chunk_type = _detect_python_chunk_type(chunk_content, source_type)

        chunks.append(
            Chunk(
                content=chunk_content,
                source=rel_path,
                section=module_name,
                chunk_type=chunk_type,
                metadata={
                    "language": "python",
                    "module": module_name,
                    "source_type": source_type,
                },
                repo=repo_name,
            )
        )

    return chunks


def _chunk_bit_file(
    file_path: Path,
    md_splitter: MarkdownHeaderTextSplitter,
    text_splitter: RecursiveCharacterTextSplitter,
    repo_base: Path | None,
    repo_name: str,
) -> list[Chunk]:
    """Chunk a BIT (improvement proposal) file."""
    chunks = []
    try:
        content = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        logger.warning("Failed to read %s: %s", file_path, e)
        return []

    # Get relative path within repo
    rel_path = str(file_path.relative_to(repo_base)) if repo_base else str(file_path)

    # Extract BIT number
    bit_match = re.search(r"bit-?(\d+)", file_path.name, re.IGNORECASE)
    bit_number = bit_match.group(1) if bit_match else "unknown"

    # Extract frontmatter
    frontmatter = _extract_frontmatter(content)

    # Split by headers
    md_docs = md_splitter.split_text(content)

    for doc in md_docs:
        section = doc.metadata.get("h2") or doc.metadata.get("h1") or "unknown"

        if len(doc.page_content) > 1500:
            sub_chunks = text_splitter.split_text(doc.page_content)
            for sub_content in sub_chunks:
                chunks.append(
                    Chunk(
                        content=sub_content,
                        source=rel_path,
                        section=section,
                        chunk_type="bit",
                        metadata={
                            "bit_number": bit_number,
                            "title": frontmatter.get("title"),
                            "status": frontmatter.get("status"),
                            "author": frontmatter.get("author"),
                            **doc.metadata,
                        },
                        repo=repo_name,
                    )
                )
        else:
            chunks.append(
                Chunk(
                    content=doc.page_content,
                    source=rel_path,
                    section=section,
                    chunk_type="bit",
                    metadata={
                        "bit_number": bit_number,
                        "title": frontmatter.get("title"),
                        "status": frontmatter.get("status"),
                        "author": frontmatter.get("author"),
                        **doc.metadata,
                    },
                    repo=repo_name,
                )
            )

    return chunks


def _chunk_docs_file(
    file_path: Path,
    md_splitter: MarkdownHeaderTextSplitter,
    text_splitter: RecursiveCharacterTextSplitter,
    repo_base: Path | None,
    repo_name: str,
) -> list[Chunk]:
    """Chunk a documentation markdown file."""
    chunks = []
    try:
        content = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        logger.warning("Failed to read %s: %s", file_path, e)
        return []

    # Get relative path within repo
    rel_path = str(file_path.relative_to(repo_base)) if repo_base else str(file_path)

    md_docs = md_splitter.split_text(content)

    for doc in md_docs:
        section = doc.metadata.get("h2") or doc.metadata.get("h1") or file_path.stem

        if len(doc.page_content) > 1500:
            sub_chunks = text_splitter.split_text(doc.page_content)
            for sub_content in sub_chunks:
                chunks.append(
                    Chunk(
                        content=sub_content,
                        source=rel_path,
                        section=section,
                        chunk_type="docs",
                        metadata={
                            "file_name": file_path.name,
                            **doc.metadata,
                        },
                        repo=repo_name,
                    )
                )
        else:
            chunks.append(
                Chunk(
                    content=doc.page_content,
                    source=rel_path,
                    section=section,
                    chunk_type="docs",
                    metadata={
                        "file_name": file_path.name,
                        **doc.metadata,
                    },
                    repo=repo_name,
                )
            )

    return chunks


def _extract_pallet_name(path: Path) -> str | None:
    """Extract pallet name from file path."""
    parts = path.parts
    for i, part in enumerate(parts):
        if part == "pallets" and i + 1 < len(parts):
            return parts[i + 1]
    return None


def _detect_rust_chunk_type(content: str) -> str:
    """Detect the type of Rust code chunk."""
    if re.search(r"#\[pallet::call\]", content):
        return "pallet_call"
    if re.search(r"#\[pallet::storage\]", content):
        return "pallet_storage"
    if re.search(r"#\[pallet::event\]", content):
        return "pallet_event"
    if re.search(r"#\[pallet::error\]", content):
        return "pallet_error"
    if re.search(r"pub\s+fn\s+\w+", content):
        return "pallet_function"
    if re.search(r"pub\s+struct\s+\w+", content):
        return "pallet_struct"
    return "pallet"


def _detect_python_chunk_type(content: str, source_type: str) -> str:
    """Detect the type of Python code chunk."""
    if re.search(r"class\s+\w+.*Synapse", content):
        return f"{source_type}_synapse"
    if re.search(r"class\s+\w+.*Module", content):
        return f"{source_type}_module"
    if re.search(r"class\s+\w+", content):
        return f"{source_type}_class"
    if re.search(r"def\s+\w+", content):
        return f"{source_type}_function"
    return source_type


def _extract_frontmatter(content: str) -> dict:
    """Extract YAML frontmatter from markdown."""
    frontmatter = {}
    match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if match:
        for line in match.group(1).split("\n"):
            if ":" in line:
                key, value = line.split(":", 1)
                frontmatter[key.strip()] = value.strip()
    return frontmatter


def _assign_chunk_ids(chunks: list[Chunk]) -> list[Chunk]:
    """Assign unique chunk IDs to chunks."""
    from collections import defaultdict

    # Group by source (already relative paths)
    file_chunks: dict[str, list[tuple[int, Chunk]]] = defaultdict(list)
    for idx, chunk in enumerate(chunks):
        file_chunks[chunk.source].append((idx, chunk))

    new_chunks = [None] * len(chunks)
    for source, indexed_chunks in file_chunks.items():
        for chunk_idx, (original_idx, chunk) in enumerate(indexed_chunks):
            chunk_id = generate_chunk_id(
                project="bt",
                source_type=chunk.chunk_type,
                source_file=source,
                chunk_index=chunk_idx,
                content=chunk.content,
            )
            new_chunk = Chunk(
                content=chunk.content,
                source=chunk.source,
                section=chunk.section,
                chunk_type=chunk.chunk_type,
                metadata=chunk.metadata,
                repo=chunk.repo,
                chunk_id=chunk_id,
            )
            new_chunks[original_idx] = new_chunk

    return new_chunks
