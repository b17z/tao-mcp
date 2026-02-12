"""Tests for the downloader module."""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bittensor_mcp.indexer.downloader import (
    BITTENSOR_REPOS,
    RepoConfig,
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


class TestBittensorRepos:
    """Tests for repository configuration."""

    def test_required_repos_present(self):
        """Should have all required repositories configured."""
        required = [
            # Core infrastructure
            "subtensor",
            "bittensor",
            "btcli",
            "btwallet",
            "async-substrate-interface",
            # Subnet development
            "subnet-template",
            "validators",
            "miners",
            # Documentation
            "bits",
            "developer-docs",
        ]
        for repo in required:
            assert repo in BITTENSOR_REPOS

    def test_repo_config_fields(self):
        """Each repo should have required config fields."""
        for name, config in BITTENSOR_REPOS.items():
            assert "url" in config, f"{name}: missing url"
            assert "branch" in config, f"{name}: missing branch"
            assert "language" in config, f"{name}: missing language"
            assert "description" in config, f"{name}: missing description"

    def test_urls_are_github(self):
        """All URLs should be GitHub URLs."""
        for name, config in BITTENSOR_REPOS.items():
            assert "github.com" in config["url"], f"{name}: not a GitHub URL"

    def test_subtensor_has_sparse_paths(self):
        """Subtensor should have sparse paths for efficiency."""
        config = BITTENSOR_REPOS["subtensor"]
        assert config["sparse_paths"] is not None
        assert "pallets" in config["sparse_paths"]


class TestRepoConfig:
    """Tests for RepoConfig dataclass."""

    def test_frozen(self):
        """RepoConfig should be immutable."""
        config = RepoConfig(
            url="https://github.com/test/test.git",
            branch="main",
            language="python",
            description="Test repo",
        )
        with pytest.raises(AttributeError):
            config.url = "modified"  # type: ignore[misc]

    def test_sparse_paths_optional(self):
        """Sparse paths should be optional."""
        config = RepoConfig(
            url="https://github.com/test/test.git",
            branch="main",
            language="python",
            description="Test repo",
        )
        assert config.sparse_paths is None


class TestDownloadRepos:
    """Tests for download_repos function."""

    @patch("bittensor_mcp.indexer.downloader.Repo")
    def test_creates_data_dir(self, mock_repo):
        """Should create data directory if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir) / "new_dir"
            assert not data_dir.exists()

            download_repos(data_dir, repos=["subtensor"])
            assert data_dir.exists()

    @patch("bittensor_mcp.indexer.downloader.Repo")
    def test_clones_repo(self, mock_repo):
        """Should clone repo if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)

            download_repos(data_dir, repos=["subtensor"])

            mock_repo.clone_from.assert_called_once()
            call_args = mock_repo.clone_from.call_args
            assert "subtensor" in call_args[0][0]  # URL
            assert call_args[1]["depth"] == 1  # Shallow clone

    @patch("bittensor_mcp.indexer.downloader.Repo")
    def test_pulls_existing_repo(self, mock_repo):
        """Should pull if repo already exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            repo_dir = data_dir / "subtensor"
            repo_dir.mkdir()

            mock_instance = MagicMock()
            mock_repo.return_value = mock_instance

            download_repos(data_dir, repos=["subtensor"])

            mock_repo.assert_called_with(repo_dir)
            mock_instance.remotes.origin.pull.assert_called_once()

    def test_skips_unknown_repo(self, caplog):
        """Should skip unknown repositories with warning."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)

            result = download_repos(data_dir, repos=["nonexistent_repo"])

            assert "nonexistent_repo" not in result

    @patch("bittensor_mcp.indexer.downloader.Repo")
    def test_downloads_all_by_default(self, mock_repo):
        """Should download all repos if none specified."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)

            download_repos(data_dir)

            # Should attempt to clone each repo
            assert mock_repo.clone_from.call_count == len(BITTENSOR_REPOS)


class TestGetSubtensorFiles:
    """Tests for get_subtensor_files function."""

    def test_finds_rust_files(self):
        """Should find Rust files in pallets directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            subtensor_dir = Path(tmpdir)
            pallets_dir = subtensor_dir / "pallets" / "subtensor" / "src"
            pallets_dir.mkdir(parents=True)
            (pallets_dir / "lib.rs").write_text("// Rust code")
            (pallets_dir / "staking.rs").write_text("// More Rust")

            files = get_subtensor_files(subtensor_dir)

            assert len(files) == 2
            assert all(f.suffix == ".rs" for f in files)

    def test_finds_runtime_files(self):
        """Should find files in runtime directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            subtensor_dir = Path(tmpdir)
            runtime_dir = subtensor_dir / "runtime" / "src"
            runtime_dir.mkdir(parents=True)
            (runtime_dir / "lib.rs").write_text("// Runtime")

            files = get_subtensor_files(subtensor_dir)

            assert len(files) == 1

    def test_handles_missing_dirs(self):
        """Should return empty list if directories don't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            subtensor_dir = Path(tmpdir)
            # Don't create any subdirectories

            files = get_subtensor_files(subtensor_dir)

            assert files == []


class TestGetSdkFiles:
    """Tests for get_sdk_files function."""

    def test_finds_python_files(self):
        """Should find Python files in bittensor package."""
        with tempfile.TemporaryDirectory() as tmpdir:
            sdk_dir = Path(tmpdir)
            pkg_dir = sdk_dir / "bittensor"
            pkg_dir.mkdir()
            (pkg_dir / "__init__.py").write_text("")
            (pkg_dir / "wallet.py").write_text("# Wallet")

            files = get_sdk_files(sdk_dir)

            assert len(files) == 2
            assert all(f.suffix == ".py" for f in files)

    def test_handles_missing_package(self):
        """Should return empty list if package doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            sdk_dir = Path(tmpdir)

            files = get_sdk_files(sdk_dir)

            assert files == []


class TestGetBitsFiles:
    """Tests for get_bits_files function."""

    def test_finds_bit_files(self):
        """Should find BIT markdown files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bits_dir = Path(tmpdir)
            (bits_dir / "bit-001.md").write_text("# BIT 1")
            (bits_dir / "BIT-002.md").write_text("# BIT 2")
            (bits_dir / "README.md").write_text("# Not a BIT")

            files = get_bits_files(bits_dir)

            assert len(files) == 2
            assert all("bit" in f.name.lower() for f in files)

    def test_handles_missing_dir(self):
        """Should return empty list if directory doesn't exist."""
        files = get_bits_files(Path("/nonexistent"))
        assert files == []


class TestGetDocsFiles:
    """Tests for get_docs_files function."""

    def test_finds_markdown_files(self):
        """Should find all markdown files recursively."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_dir = Path(tmpdir)
            (docs_dir / "README.md").write_text("# Readme")
            subdir = docs_dir / "guides"
            subdir.mkdir()
            (subdir / "getting-started.md").write_text("# Guide")

            files = get_docs_files(docs_dir)

            assert len(files) == 2


class TestGetTemplateFiles:
    """Tests for get_template_files function."""

    def test_finds_template_files(self):
        """Should find Python files in template locations."""
        with tempfile.TemporaryDirectory() as tmpdir:
            template_dir = Path(tmpdir)
            (template_dir / "main.py").write_text("# Main")
            neurons_dir = template_dir / "neurons"
            neurons_dir.mkdir()
            (neurons_dir / "miner.py").write_text("# Miner")

            files = get_template_files(template_dir)

            assert len(files) == 2


class TestGetBtcliFiles:
    """Tests for get_btcli_files function."""

    def test_finds_btcli_package(self):
        """Should find Python files in btcli package."""
        with tempfile.TemporaryDirectory() as tmpdir:
            btcli_dir = Path(tmpdir)
            pkg_dir = btcli_dir / "btcli"
            pkg_dir.mkdir()
            (pkg_dir / "__init__.py").write_text("")
            (pkg_dir / "cli.py").write_text("# CLI")

            files = get_btcli_files(btcli_dir)

            assert len(files) == 2

    def test_handles_missing_dir(self):
        """Should return empty list if directory doesn't exist."""
        files = get_btcli_files(Path("/nonexistent"))
        assert files == []


class TestGetBtwalletFiles:
    """Tests for get_btwallet_files function."""

    def test_finds_wallet_package(self):
        """Should find Python files in btwallet package."""
        with tempfile.TemporaryDirectory() as tmpdir:
            wallet_dir = Path(tmpdir)
            pkg_dir = wallet_dir / "btwallet"
            pkg_dir.mkdir()
            (pkg_dir / "__init__.py").write_text("")
            (pkg_dir / "wallet.py").write_text("# Wallet")

            files = get_btwallet_files(wallet_dir)

            assert len(files) == 2

    def test_handles_missing_dir(self):
        """Should return empty list if directory doesn't exist."""
        files = get_btwallet_files(Path("/nonexistent"))
        assert files == []


class TestGetSubstrateInterfaceFiles:
    """Tests for get_substrate_interface_files function."""

    def test_finds_interface_package(self):
        """Should find Python files in substrate interface package."""
        with tempfile.TemporaryDirectory() as tmpdir:
            interface_dir = Path(tmpdir)
            pkg_dir = interface_dir / "async_substrate_interface"
            pkg_dir.mkdir()
            (pkg_dir / "__init__.py").write_text("")
            (pkg_dir / "base.py").write_text("# Base")

            files = get_substrate_interface_files(interface_dir)

            assert len(files) == 2

    def test_handles_missing_dir(self):
        """Should return empty list if directory doesn't exist."""
        files = get_substrate_interface_files(Path("/nonexistent"))
        assert files == []


class TestGetValidatorsFiles:
    """Tests for get_validators_files function."""

    def test_finds_validator_files(self):
        """Should find Python files recursively."""
        with tempfile.TemporaryDirectory() as tmpdir:
            validators_dir = Path(tmpdir)
            (validators_dir / "validator.py").write_text("# Validator")
            subdir = validators_dir / "neurons"
            subdir.mkdir()
            (subdir / "base.py").write_text("# Base")

            files = get_validators_files(validators_dir)

            assert len(files) == 2

    def test_handles_missing_dir(self):
        """Should return empty list if directory doesn't exist."""
        files = get_validators_files(Path("/nonexistent"))
        assert files == []


class TestGetMinersFiles:
    """Tests for get_miners_files function."""

    def test_finds_miner_files(self):
        """Should find Python files recursively."""
        with tempfile.TemporaryDirectory() as tmpdir:
            miners_dir = Path(tmpdir)
            (miners_dir / "miner.py").write_text("# Miner")
            subdir = miners_dir / "neurons"
            subdir.mkdir()
            (subdir / "base.py").write_text("# Base")

            files = get_miners_files(miners_dir)

            assert len(files) == 2

    def test_handles_missing_dir(self):
        """Should return empty list if directory doesn't exist."""
        files = get_miners_files(Path("/nonexistent"))
        assert files == []
