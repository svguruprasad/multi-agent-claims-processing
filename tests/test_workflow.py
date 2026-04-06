"""Integration tests for the Step Functions workflow definition.

Validates the ASL structure, state transitions, and error handling
paths without deploying to AWS.
"""

import json
from pathlib import Path

import pytest

WORKFLOW_PATH = Path(__file__).parent.parent / "workflow" / "claims_workflow.asl.json"


@pytest.fixture
def workflow():
    return json.loads(WORKFLOW_PATH.read_text())


class TestWorkflowStructure:
    def test_starts_with_document_extraction(self, workflow):
        assert workflow["StartAt"] == "DocumentExtraction"

    def test_all_states_present(self, workflow):
        expected = {
            "DocumentExtraction",
            "ParallelAssessAndVerify",
            "FraudDetection",
            "FraudGate",
            "ApprovePayout",
            "FlagForHumanReview",
            "HandleExtractionFailure",
        }
        assert set(workflow["States"].keys()) == expected

    def test_parallel_state_has_two_branches(self, workflow):
        parallel = workflow["States"]["ParallelAssessAndVerify"]
        assert parallel["Type"] == "Parallel"
        assert len(parallel["Branches"]) == 2

    def test_fraud_gate_is_choice_state(self, workflow):
        gate = workflow["States"]["FraudGate"]
        assert gate["Type"] == "Choice"
        assert len(gate["Choices"]) == 2

    def test_fraud_gate_default_is_human_review(self, workflow):
        gate = workflow["States"]["FraudGate"]
        assert gate["Default"] == "FlagForHumanReview"


class TestWorkflowTransitions:
    def test_extraction_leads_to_parallel(self, workflow):
        assert workflow["States"]["DocumentExtraction"]["Next"] == "ParallelAssessAndVerify"

    def test_parallel_leads_to_fraud(self, workflow):
        assert workflow["States"]["ParallelAssessAndVerify"]["Next"] == "FraudDetection"

    def test_fraud_leads_to_gate(self, workflow):
        assert workflow["States"]["FraudDetection"]["Next"] == "FraudGate"

    def test_pass_leads_to_approval(self, workflow):
        choices = workflow["States"]["FraudGate"]["Choices"]
        pass_choice = next(c for c in choices if c.get("StringEquals") == "PASS")
        assert pass_choice["Next"] == "ApprovePayout"

    def test_review_leads_to_human_review(self, workflow):
        choices = workflow["States"]["FraudGate"]["Choices"]
        review_choice = next(c for c in choices if c.get("StringEquals") == "REVIEW")
        assert review_choice["Next"] == "FlagForHumanReview"

    def test_terminal_states_have_end(self, workflow):
        for name in ["ApprovePayout", "FlagForHumanReview", "HandleExtractionFailure"]:
            assert workflow["States"][name]["End"] is True


class TestErrorHandling:
    def test_extraction_has_retry(self, workflow):
        retries = workflow["States"]["DocumentExtraction"]["Retry"]
        assert len(retries) == 1
        assert "AgentTimeoutError" in retries[0]["ErrorEquals"]
        assert retries[0]["MaxAttempts"] == 3

    def test_extraction_has_catch(self, workflow):
        catches = workflow["States"]["DocumentExtraction"]["Catch"]
        assert catches[0]["Next"] == "HandleExtractionFailure"

    def test_extraction_has_timeout(self, workflow):
        assert workflow["States"]["DocumentExtraction"]["TimeoutSeconds"] == 300

    def test_fraud_detection_has_retry(self, workflow):
        retries = workflow["States"]["FraudDetection"]["Retry"]
        assert retries[0]["MaxAttempts"] == 2

    def test_parallel_branches_have_retry(self, workflow):
        branches = workflow["States"]["ParallelAssessAndVerify"]["Branches"]
        for branch in branches:
            state_name = branch["StartAt"]
            state = branch["States"][state_name]
            assert "Retry" in state
            assert state["Retry"][0]["MaxAttempts"] == 3
