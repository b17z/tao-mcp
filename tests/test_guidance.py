"""Tests for the expert guidance module."""

import pytest

from bittensor_mcp.expert.guidance import (
    GUIDANCE_DB,
    GuidanceEntry,
    get_expert_guidance,
    list_guidance_topics,
)


class TestGuidanceEntry:
    """Tests for GuidanceEntry dataclass."""

    def test_frozen(self):
        """GuidanceEntry should be immutable."""
        entry = GuidanceEntry(
            topic="test",
            summary="test summary",
            key_points=["point1"],
            gotchas=["gotcha1"],
            references=["ref1"],
        )
        with pytest.raises(AttributeError):
            entry.topic = "modified"  # type: ignore[misc]


class TestGetExpertGuidance:
    """Tests for guidance retrieval."""

    def test_exact_match(self):
        """Should find guidance with exact topic match."""
        guidance = get_expert_guidance("subnets")
        assert guidance is not None
        assert guidance.topic == "Subnets (Subnetworks)"

    def test_case_insensitive(self):
        """Should be case-insensitive."""
        guidance = get_expert_guidance("SUBNETS")
        assert guidance is not None
        assert "subnet" in guidance.topic.lower()

    def test_hyphen_to_underscore(self):
        """Should convert hyphens to underscores."""
        guidance = get_expert_guidance("yuma-consensus")
        assert guidance is not None
        assert "Yuma" in guidance.topic

    def test_space_to_underscore(self):
        """Should convert spaces to underscores."""
        guidance = get_expert_guidance("yuma consensus")
        assert guidance is not None
        assert "Yuma" in guidance.topic

    def test_partial_match(self):
        """Should find guidance with partial match."""
        guidance = get_expert_guidance("tao")
        assert guidance is not None
        assert "TAO" in guidance.topic

    def test_not_found(self):
        """Should return None for unknown topics."""
        guidance = get_expert_guidance("nonexistent_topic_xyz")
        assert guidance is None

    def test_summary_match(self):
        """Should match against summary content."""
        # "validators" appears in the yuma_consensus summary
        guidance = get_expert_guidance("consensus")
        assert guidance is not None


class TestListGuidanceTopics:
    """Tests for listing guidance topics."""

    def test_returns_all_topics(self):
        """Should return all topic keys."""
        topics = list_guidance_topics()
        assert len(topics) == len(GUIDANCE_DB)

    def test_expected_topics_present(self):
        """Should include expected core topics."""
        topics = list_guidance_topics()
        expected = ["subnets", "validators", "miners", "tao", "synapses"]
        for topic in expected:
            assert topic in topics


class TestGuidanceDBContent:
    """Tests for guidance database content quality."""

    def test_all_entries_have_content(self):
        """All entries should have non-empty fields."""
        for key, entry in GUIDANCE_DB.items():
            assert entry.topic, f"{key}: topic is empty"
            assert entry.summary, f"{key}: summary is empty"
            assert len(entry.key_points) > 0, f"{key}: no key points"
            assert len(entry.gotchas) > 0, f"{key}: no gotchas"
            assert len(entry.references) > 0, f"{key}: no references"

    def test_key_points_are_strings(self):
        """Key points should all be strings."""
        for key, entry in GUIDANCE_DB.items():
            for point in entry.key_points:
                assert isinstance(point, str), f"{key}: key_point is not string"

    def test_gotchas_are_warnings(self):
        """Gotchas should be cautionary content."""
        # This is a soft check - gotchas should generally warn about issues
        for key, entry in GUIDANCE_DB.items():
            for gotcha in entry.gotchas:
                assert len(gotcha) > 10, f"{key}: gotcha too short to be useful"
