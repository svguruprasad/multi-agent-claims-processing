"""Unit tests for claims processing agents.

Tests agent creation, prompt construction, and handler I/O contracts
without calling Bedrock. Uses mocked Agent responses.
"""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add agent directories to path
REPO = Path(__file__).parent.parent
for agent_dir in (REPO / "agents").iterdir():
    if agent_dir.is_dir():
        sys.path.insert(0, str(agent_dir))


class FakeResponse:
    def __init__(self, text):
        self.text = text


@pytest.fixture
def mock_agent():
    with patch("strands.Agent") as mock_cls:
        instance = MagicMock()
        instance.return_value = FakeResponse('{"test": "output"}')
        mock_cls.return_value = instance
        yield instance


class TestDocExtractionAgent:
    def test_handler_returns_claim_id(self, mock_agent):
        from agents.doc_extraction.agent import handler

        result = handler({
            "claim_id": "CLM-001",
            "documents": [{"type": "photo", "url": "s3://bucket/photo.jpg"}],
        })
        assert result["claim_id"] == "CLM-001"
        assert "extraction" in result

    def test_handler_with_empty_documents(self, mock_agent):
        from agents.doc_extraction.agent import handler

        result = handler({"claim_id": "CLM-002", "documents": []})
        assert result["claim_id"] == "CLM-002"

    def test_handler_defaults_claim_id(self, mock_agent):
        from agents.doc_extraction.agent import handler

        result = handler({})
        assert result["claim_id"] == "unknown"


class TestDamageAssessmentAgent:
    def test_handler_returns_assessment(self, mock_agent):
        from agents.damage_assessment.agent import handler

        result = handler({
            "claim_id": "CLM-003",
            "extraction": {"claimant": {"name": "Jane Doe"}},
        })
        assert result["claim_id"] == "CLM-003"
        assert "assessment" in result


class TestCoverageVerificationAgent:
    def test_handler_returns_coverage(self, mock_agent):
        from agents.coverage_verification.agent import handler

        result = handler({
            "claim_id": "CLM-004",
            "extraction": {"incident": {"description": "fender bender"}},
        })
        assert result["claim_id"] == "CLM-004"
        assert "coverage" in result


class TestFraudDetectionAgent:
    def test_handler_returns_fraud_check(self, mock_agent):
        from agents.fraud_detection.agent import handler

        result = handler({
            "claim_id": "CLM-005",
            "extraction": {},
            "assessment": {},
            "coverage": {},
        })
        assert result["claim_id"] == "CLM-005"
        assert "fraud_check" in result

    def test_handler_with_missing_inputs(self, mock_agent):
        from agents.fraud_detection.agent import handler

        result = handler({"claim_id": "CLM-006"})
        assert result["claim_id"] == "CLM-006"
