"""Tests for the chunker module."""

import tempfile
from pathlib import Path

import pytest

from bittensor_mcp.indexer.chunker import (
    Chunk,
    _detect_python_chunk_type,
    _detect_rust_chunk_type,
    _extract_frontmatter,
    _extract_pallet_name,
    chunk_documents,
    generate_chunk_id,
)


class TestGenerateChunkId:
    """Tests for chunk ID generation."""

    def test_deterministic_ids(self):
        """Same inputs should produce same ID."""
        id1 = generate_chunk_id("bt", "pallet", "src/lib.rs", 0, "content")
        id2 = generate_chunk_id("bt", "pallet", "src/lib.rs", 0, "content")
        assert id1 == id2

    def test_different_content_different_id(self):
        """Different content should produce different ID."""
        id1 = generate_chunk_id("bt", "pallet", "src/lib.rs", 0, "content1")
        id2 = generate_chunk_id("bt", "pallet", "src/lib.rs", 0, "content2")
        assert id1 != id2

    def test_different_index_different_id(self):
        """Different chunk index should produce different ID."""
        id1 = generate_chunk_id("bt", "pallet", "src/lib.rs", 0, "content")
        id2 = generate_chunk_id("bt", "pallet", "src/lib.rs", 1, "content")
        assert id1 != id2

    def test_id_format(self):
        """ID should follow expected format."""
        chunk_id = generate_chunk_id("bt", "pallet", "src/lib.rs", 5, "content")
        parts = chunk_id.split("_")
        assert len(parts) == 5
        assert parts[0] == "bt"
        assert parts[1] == "pallet"
        assert parts[3] == "0005"  # Zero-padded index


class TestExtractPalletName:
    """Tests for pallet name extraction."""

    def test_extracts_pallet_name(self):
        """Should extract pallet name from path."""
        path = Path("/repo/pallets/subtensor/src/lib.rs")
        assert _extract_pallet_name(path) == "subtensor"

    def test_no_pallet_in_path(self):
        """Should return None if no pallets directory."""
        path = Path("/repo/src/lib.rs")
        assert _extract_pallet_name(path) is None

    def test_nested_pallet(self):
        """Should handle nested pallet paths."""
        path = Path("/repo/pallets/admin-utils/src/lib.rs")
        assert _extract_pallet_name(path) == "admin-utils"


class TestDetectRustChunkType:
    """Tests for Rust chunk type detection."""

    def test_pallet_call(self):
        """Should detect pallet call attribute."""
        content = "#[pallet::call]\nimpl<T: Config> Pallet<T> {}"
        assert _detect_rust_chunk_type(content) == "pallet_call"

    def test_pallet_storage(self):
        """Should detect pallet storage attribute."""
        content = "#[pallet::storage]\npub type MyStorage<T> = StorageValue<_>;"
        assert _detect_rust_chunk_type(content) == "pallet_storage"

    def test_pallet_event(self):
        """Should detect pallet event attribute."""
        content = "#[pallet::event]\npub enum Event<T: Config> {}"
        assert _detect_rust_chunk_type(content) == "pallet_event"

    def test_pallet_error(self):
        """Should detect pallet error attribute."""
        content = "#[pallet::error]\npub enum Error<T> {}"
        assert _detect_rust_chunk_type(content) == "pallet_error"

    def test_public_function(self):
        """Should detect public function."""
        content = "pub fn do_something() -> Result<(), Error> {}"
        assert _detect_rust_chunk_type(content) == "pallet_function"

    def test_public_struct(self):
        """Should detect public struct."""
        content = "pub struct MyConfig { value: u64 }"
        assert _detect_rust_chunk_type(content) == "pallet_struct"

    def test_fallback(self):
        """Should return 'pallet' as fallback."""
        content = "// Just a comment"
        assert _detect_rust_chunk_type(content) == "pallet"


class TestDetectPythonChunkType:
    """Tests for Python chunk type detection."""

    def test_synapse_class(self):
        """Should detect Synapse class."""
        content = "class MyRequest(Synapse):\n    pass"
        assert _detect_python_chunk_type(content, "sdk") == "sdk_synapse"

    def test_module_class(self):
        """Should detect Module class."""
        content = "class Validator(Module):\n    pass"
        assert _detect_python_chunk_type(content, "template") == "template_module"

    def test_regular_class(self):
        """Should detect regular class."""
        content = "class Config:\n    pass"
        assert _detect_python_chunk_type(content, "sdk") == "sdk_class"

    def test_function(self):
        """Should detect function."""
        content = "def process_request(req):\n    pass"
        assert _detect_python_chunk_type(content, "sdk") == "sdk_function"

    def test_fallback(self):
        """Should return source_type as fallback."""
        content = "# Just imports\nimport os"
        assert _detect_python_chunk_type(content, "sdk") == "sdk"


class TestExtractFrontmatter:
    """Tests for YAML frontmatter extraction."""

    def test_extracts_frontmatter(self):
        """Should extract frontmatter fields."""
        content = """---
title: My BIT
status: Draft
author: Alice
---
# Content here
"""
        fm = _extract_frontmatter(content)
        assert fm["title"] == "My BIT"
        assert fm["status"] == "Draft"
        assert fm["author"] == "Alice"

    def test_no_frontmatter(self):
        """Should return empty dict if no frontmatter."""
        content = "# Just a heading\n\nContent"
        fm = _extract_frontmatter(content)
        assert fm == {}

    def test_handles_colons_in_value(self):
        """Should handle colons in values."""
        content = """---
title: My BIT: A Proposal
---
"""
        fm = _extract_frontmatter(content)
        assert fm["title"] == "My BIT: A Proposal"


class TestChunkDocuments:
    """Integration tests for document chunking."""

    def test_chunks_rust_file(self):
        """Should chunk Rust files correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            subtensor_dir = base / "subtensor"
            pallets_dir = subtensor_dir / "pallets" / "subtensor" / "src"
            pallets_dir.mkdir(parents=True)

            rust_file = pallets_dir / "lib.rs"
            rust_file.write_text("pub fn stake() -> u64 { 0 }")

            chunks = chunk_documents(
                subtensor_files=[rust_file],
                sdk_files=[],
                bits_files=[],
                docs_files=[],
                template_files=[],
                base_path=base,
            )

            assert len(chunks) >= 1
            assert chunks[0].repo == "subtensor"
            assert chunks[0].metadata["language"] == "rust"
            assert chunks[0].chunk_id  # Should have ID assigned

    def test_chunks_python_file(self):
        """Should chunk Python files correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            sdk_dir = base / "bittensor"
            sdk_dir.mkdir(parents=True)

            py_file = sdk_dir / "wallet.py"
            py_file.write_text("class Wallet:\n    def __init__(self):\n        pass")

            chunks = chunk_documents(
                subtensor_files=[],
                sdk_files=[py_file],
                bits_files=[],
                docs_files=[],
                template_files=[],
                base_path=base,
            )

            assert len(chunks) >= 1
            assert chunks[0].repo == "bittensor"
            assert chunks[0].metadata["language"] == "python"

    def test_handles_unreadable_file(self):
        """Should skip unreadable files gracefully."""
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            sdk_dir = base / "bittensor"
            sdk_dir.mkdir(parents=True)

            # Create a file path that doesn't exist
            nonexistent = sdk_dir / "missing.py"

            chunks = chunk_documents(
                subtensor_files=[],
                sdk_files=[nonexistent],
                bits_files=[],
                docs_files=[],
                template_files=[],
                base_path=base,
            )

            assert chunks == []

    def test_empty_input(self):
        """Should handle empty input lists."""
        chunks = chunk_documents(
            subtensor_files=[],
            sdk_files=[],
            bits_files=[],
            docs_files=[],
            template_files=[],
        )
        assert chunks == []


class TestChunkDataclass:
    """Tests for Chunk dataclass."""

    def test_frozen(self):
        """Chunk should be immutable."""
        chunk = Chunk(
            content="test",
            source="test.py",
            section="test",
            chunk_type="sdk",
            metadata={},
            repo="test",
            chunk_id="test_id",
        )
        with pytest.raises(AttributeError):
            chunk.content = "modified"  # type: ignore[misc]
