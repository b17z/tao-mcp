"""Tests for the MCP server module."""

from unittest.mock import patch

from bittensor_mcp.expert.guidance import get_expert_guidance, list_guidance_topics
from bittensor_mcp.server import (
    GITHUB_REPOS,
    NOTABLE_SUBNETS,
    _add_github_url,
    get_searcher,
)


class TestGitHubRepos:
    """Tests for GitHub repository configuration."""

    def test_all_repos_have_url_and_branch(self):
        """All repos should have url and branch."""
        for name, config in GITHUB_REPOS.items():
            assert "url" in config, f"{name}: missing url"
            assert "branch" in config, f"{name}: missing branch"

    def test_urls_are_valid(self):
        """URLs should be valid GitHub URLs."""
        for name, config in GITHUB_REPOS.items():
            url = config["url"]
            assert url.startswith("https://github.com/"), f"{name}: invalid URL"


class TestAddGitHubUrl:
    """Tests for _add_github_url function."""

    def test_adds_url_for_known_repo(self):
        """Should add github_url for known repository."""
        result = {
            "repo": "subtensor",
            "source": "pallets/subtensor/src/lib.rs",
            "content": "test",
            "section": "",
            "chunk_type": "pallet",
            "score": 0.9,
            "pallet": None,
            "module": None,
            "bit_number": None,
            "language": "rust",
        }
        enriched = _add_github_url(result)

        assert "github_url" in enriched
        assert "github.com/opentensor/subtensor" in enriched["github_url"]
        assert "pallets/subtensor/src/lib.rs" in enriched["github_url"]

    def test_preserves_existing_fields(self):
        """Should preserve all existing fields."""
        result = {
            "repo": "bittensor",
            "source": "bittensor/wallet.py",
            "content": "test content",
            "score": 0.95,
            "section": "",
            "chunk_type": "sdk",
            "pallet": None,
            "module": None,
            "bit_number": None,
            "language": "python",
        }
        enriched = _add_github_url(result)

        assert enriched["content"] == "test content"
        assert enriched["score"] == 0.95

    def test_no_url_for_unknown_repo(self):
        """Should not add URL for unknown repository."""
        result = {
            "repo": "unknown_repo",
            "source": "test.py",
            "content": "",
            "section": "",
            "chunk_type": "sdk",
            "score": 0.9,
            "pallet": None,
            "module": None,
            "bit_number": None,
            "language": None,
        }
        enriched = _add_github_url(result)

        assert "github_url" not in enriched

    def test_no_url_for_missing_repo(self):
        """Should handle missing repo field."""
        result = {
            "source": "test.py",
            "repo": "",
            "content": "",
            "section": "",
            "chunk_type": "sdk",
            "score": 0.9,
            "pallet": None,
            "module": None,
            "bit_number": None,
            "language": None,
        }
        enriched = _add_github_url(result)

        assert "github_url" not in enriched


class TestNotableSubnets:
    """Tests for notable subnets data."""

    def test_root_network_is_zero(self):
        """Subnet 0 should be root network."""
        assert 0 in NOTABLE_SUBNETS
        assert "root" in NOTABLE_SUBNETS[0]["name"].lower()

    def test_all_subnets_have_required_fields(self):
        """All subnets should have name and purpose."""
        for netuid, info in NOTABLE_SUBNETS.items():
            assert "name" in info, f"Subnet {netuid}: missing name"
            assert "purpose" in info, f"Subnet {netuid}: missing purpose"

    def test_returns_all_subnets_as_list(self):
        """Should be able to convert subnets to list format."""
        result = [
            {"netuid": netuid, **info}
            for netuid, info in NOTABLE_SUBNETS.items()
        ]
        assert len(result) == len(NOTABLE_SUBNETS)
        for subnet in result:
            assert "netuid" in subnet
            assert "name" in subnet
            assert "purpose" in subnet


class TestGetSearcher:
    """Tests for get_searcher function."""

    @patch("bittensor_mcp.server.BittensorSearcher")
    def test_creates_searcher_with_default_path(self, mock_searcher_class):
        """Should create searcher with default DB path."""
        get_searcher()
        mock_searcher_class.assert_called_once()


class TestExpertGuidanceIntegration:
    """Integration tests for expert guidance via server."""

    def test_returns_guidance_for_known_topic(self):
        """Should return guidance for known topics."""
        guidance = get_expert_guidance("subnets")

        assert guidance is not None
        assert guidance.topic == "Subnets (Subnetworks)"
        assert len(guidance.key_points) > 0
        assert len(guidance.gotchas) > 0
        assert len(guidance.references) > 0

    def test_returns_none_for_unknown_topic(self):
        """Should return None for unknown topic."""
        guidance = get_expert_guidance("nonexistent_topic_xyz")
        assert guidance is None

    def test_list_topics_returns_all(self):
        """Should list all available topics."""
        topics = list_guidance_topics()
        assert len(topics) > 0
        assert "subnets" in topics
        assert "validators" in topics


class TestSearchWithGitHubUrls:
    """Tests for search result enrichment with GitHub URLs."""

    def test_enriches_subtensor_results(self):
        """Should add GitHub URL for subtensor results."""
        mock_result = {
            "content": "stake function",
            "source": "pallets/subtensor/src/staking.rs",
            "repo": "subtensor",
            "score": 0.95,
            "section": "staking",
            "chunk_type": "pallet",
            "pallet": "subtensor",
            "module": None,
            "bit_number": None,
            "language": "rust",
        }

        enriched = _add_github_url(mock_result)

        assert "github_url" in enriched
        assert "github.com/opentensor/subtensor" in enriched["github_url"]
        assert "blob/main" in enriched["github_url"]

    def test_enriches_sdk_results(self):
        """Should add GitHub URL for SDK results."""
        mock_result = {
            "content": "wallet class",
            "source": "bittensor/wallet.py",
            "repo": "bittensor",
            "score": 0.90,
            "section": "wallet",
            "chunk_type": "sdk",
            "pallet": None,
            "module": "wallet",
            "bit_number": None,
            "language": "python",
        }

        enriched = _add_github_url(mock_result)

        assert "github_url" in enriched
        assert "github.com/opentensor/bittensor" in enriched["github_url"]
        assert "blob/master" in enriched["github_url"]  # bittensor uses master branch

    def test_enriches_bits_results(self):
        """Should add GitHub URL for BIT results."""
        mock_result = {
            "content": "proposal content",
            "source": "bit-001.md",
            "repo": "bits",
            "score": 0.85,
            "section": "abstract",
            "chunk_type": "bit",
            "pallet": None,
            "module": None,
            "bit_number": "001",
            "language": None,
        }

        enriched = _add_github_url(mock_result)

        assert "github_url" in enriched
        assert "github.com/opentensor/bits" in enriched["github_url"]
