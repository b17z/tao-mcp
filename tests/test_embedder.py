"""Tests for the embedder module."""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bittensor_mcp.indexer.chunker import Chunk
from bittensor_mcp.indexer.embedder import (
    DEFAULT_MODEL,
    TABLE_NAME,
    BittensorSearcher,
    embed_and_store,
)


class TestEmbedAndStore:
    """Tests for embed_and_store function."""

    def test_returns_zero_for_empty_chunks(self):
        """Should return 0 if no chunks provided."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_db"
            result = embed_and_store([], db_path)
            assert result == 0

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_creates_db_directory(self, mock_lancedb, mock_model):
        """Should create database directory."""
        import numpy as np

        mock_model_instance = MagicMock()
        mock_model.return_value = mock_model_instance
        mock_model_instance.encode.return_value = np.array([[0.1] * 384])

        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.create_table.return_value = mock_table

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "new_db"
            chunks = [
                Chunk(
                    content="test content",
                    source="test.py",
                    section="test",
                    chunk_type="sdk",
                    metadata={"language": "python"},
                    repo="test",
                    chunk_id="test_id",
                )
            ]

            embed_and_store(chunks, db_path)

            assert db_path.exists()

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_returns_chunk_count(self, mock_lancedb, mock_model):
        """Should return number of chunks stored."""
        import numpy as np

        mock_model_instance = MagicMock()
        mock_model.return_value = mock_model_instance
        mock_model_instance.encode.return_value = np.array([[0.1] * 384] * 3)

        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.create_table.return_value = mock_table

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_db"
            chunks = [
                Chunk(
                    content=f"content {i}",
                    source="test.py",
                    section="test",
                    chunk_type="sdk",
                    metadata={},
                    repo="test",
                    chunk_id=f"id_{i}",
                )
                for i in range(3)
            ]

            result = embed_and_store(chunks, db_path)

            assert result == 3

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_creates_vector_index(self, mock_lancedb, mock_model):
        """Should create vector index on table."""
        import numpy as np

        mock_model_instance = MagicMock()
        mock_model.return_value = mock_model_instance
        mock_model_instance.encode.return_value = np.array([[0.1] * 384])

        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.create_table.return_value = mock_table

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_db"
            chunks = [
                Chunk(
                    content="test",
                    source="test.py",
                    section="test",
                    chunk_type="sdk",
                    metadata={},
                    repo="test",
                    chunk_id="id",
                )
            ]

            embed_and_store(chunks, db_path)

            mock_table.create_index.assert_called_once()
            call_kwargs = mock_table.create_index.call_args[1]
            assert call_kwargs["metric"] == "cosine"


class TestBittensorSearcher:
    """Tests for BittensorSearcher class."""

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_init(self, mock_lancedb, mock_model):
        """Should initialize with database and model."""
        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir)
            BittensorSearcher(db_path)

            mock_lancedb.connect.assert_called_with(str(db_path))
            mock_model.assert_called_with(DEFAULT_MODEL)

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_search_returns_results(self, mock_lancedb, mock_model):
        """Should return search results."""
        import numpy as np

        mock_model_instance = MagicMock()
        mock_model.return_value = mock_model_instance
        mock_model_instance.encode.return_value = np.array([0.1] * 384)

        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.open_table.return_value = mock_table

        # Mock search results
        mock_table.search.return_value.limit.return_value.to_list.return_value = [
            {
                "content": "test content",
                "source": "test.py",
                "repo": "test",
                "section": "test",
                "chunk_type": "sdk",
                "_distance": 0.1,
                "pallet": None,
                "module": "test",
                "bit_number": None,
                "language": "python",
            }
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir)
            searcher = BittensorSearcher(db_path)
            results = searcher.search("test query")

            assert len(results) == 1
            assert results[0]["content"] == "test content"
            assert results[0]["score"] == pytest.approx(0.9)  # 1 - 0.1

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_search_filters_by_chunk_type(self, mock_lancedb, mock_model):
        """Should filter results by chunk_type."""
        import numpy as np

        mock_model_instance = MagicMock()
        mock_model.return_value = mock_model_instance
        mock_model_instance.encode.return_value = np.array([0.1] * 384)

        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.open_table.return_value = mock_table

        mock_table.search.return_value.limit.return_value.to_list.return_value = [
            {"chunk_type": "sdk", "content": "sdk", "_distance": 0.1,
             "source": "", "repo": "", "section": "", "pallet": None,
             "module": None, "bit_number": None, "language": None},
            {"chunk_type": "pallet", "content": "pallet", "_distance": 0.2,
             "source": "", "repo": "", "section": "", "pallet": None,
             "module": None, "bit_number": None, "language": None},
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir)
            searcher = BittensorSearcher(db_path)
            results = searcher.search("test", chunk_type="sdk")

            assert len(results) == 1
            assert results[0]["chunk_type"] == "sdk"

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_search_filters_by_pallet(self, mock_lancedb, mock_model):
        """Should filter results by pallet name."""
        import numpy as np

        mock_model_instance = MagicMock()
        mock_model.return_value = mock_model_instance
        mock_model_instance.encode.return_value = np.array([0.1] * 384)

        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.open_table.return_value = mock_table

        mock_table.search.return_value.limit.return_value.to_list.return_value = [
            {"pallet": "subtensor", "content": "stake", "_distance": 0.1,
             "source": "", "repo": "", "section": "", "chunk_type": "pallet",
             "module": None, "bit_number": None, "language": "rust"},
            {"pallet": "balances", "content": "transfer", "_distance": 0.2,
             "source": "", "repo": "", "section": "", "chunk_type": "pallet",
             "module": None, "bit_number": None, "language": "rust"},
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir)
            searcher = BittensorSearcher(db_path)
            results = searcher.search("test", pallet="subtensor")

            assert len(results) == 1
            assert results[0]["pallet"] == "subtensor"

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_search_pallet(self, mock_lancedb, mock_model):
        """Should search within specific pallet."""
        import numpy as np

        mock_model_instance = MagicMock()
        mock_model.return_value = mock_model_instance
        mock_model_instance.encode.return_value = np.array([0.1] * 384)

        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.open_table.return_value = mock_table
        mock_table.search.return_value.limit.return_value.to_list.return_value = []

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir)
            searcher = BittensorSearcher(db_path)
            searcher.search_pallet("subtensor", "staking")

            # Should have encoded a query
            mock_model_instance.encode.assert_called()

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_search_sdk(self, mock_lancedb, mock_model):
        """Should filter for Python language."""
        import numpy as np

        mock_model_instance = MagicMock()
        mock_model.return_value = mock_model_instance
        mock_model_instance.encode.return_value = np.array([0.1] * 384)

        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.open_table.return_value = mock_table

        mock_table.search.return_value.limit.return_value.to_list.return_value = [
            {"language": "python", "content": "wallet", "_distance": 0.1,
             "source": "", "repo": "", "section": "", "chunk_type": "sdk",
             "pallet": None, "module": "wallet", "bit_number": None},
            {"language": "rust", "content": "pallet", "_distance": 0.2,
             "source": "", "repo": "", "section": "", "chunk_type": "pallet",
             "pallet": "subtensor", "module": None, "bit_number": None},
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir)
            searcher = BittensorSearcher(db_path)
            results = searcher.search_sdk("wallet")

            assert len(results) == 1
            assert results[0]["language"] == "python"

    @patch("bittensor_mcp.indexer.embedder.SentenceTransformer")
    @patch("bittensor_mcp.indexer.embedder.lancedb")
    def test_get_stats(self, mock_lancedb, mock_model):
        """Should return index statistics."""
        mock_db = MagicMock()
        mock_lancedb.connect.return_value = mock_db
        mock_table = MagicMock()
        mock_db.open_table.return_value = mock_table
        mock_table.count_rows.return_value = 1000
        mock_table.name = TABLE_NAME

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir)
            searcher = BittensorSearcher(db_path)
            stats = searcher.get_stats()

            assert stats["total_chunks"] == 1000
            assert stats["table_name"] == TABLE_NAME
