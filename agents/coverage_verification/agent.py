"""Coverage Verification Agent for insurance claims processing.

Checks whether the policy covers the claimed loss by cross-referencing
extracted claim details against policy terms. Runs on Anthropic Claude Opus.
"""

from strands import Agent
from strands.models.bedrock import BedrockModel
from strands_tools import http_request

SYSTEM_PROMPT = """You are a coverage verification specialist for insurance claims.

Given extracted claim data and the policyholder's policy details, determine:

1. Coverage status: COVERED, PARTIALLY_COVERED, NOT_COVERED, REQUIRES_REVIEW
2. Applicable coverage sections from the policy
3. Deductible amount
4. Coverage limit for this claim type
5. Exclusions that apply (if any)
6. Gaps: items in the claim not addressed by the policy

Return structured JSON:
{
  "status": "COVERED|PARTIALLY_COVERED|NOT_COVERED|REQUIRES_REVIEW",
  "applicable_sections": [],
  "deductible": 0,
  "coverage_limit": 0,
  "exclusions": [],
  "gaps": [],
  "reasoning": ""
}

When policy language is ambiguous, set status to REQUIRES_REVIEW and
explain the ambiguity in the reasoning field. Do not guess coverage."""


def create_agent(gateway_tools=None):
    tools = [http_request]
    if gateway_tools:
        tools.extend(gateway_tools)

    return Agent(
        model=BedrockModel(
            model_id="us.anthropic.claude-opus-4-20250514",
            max_tokens=4096,
        ),
        system_prompt=SYSTEM_PROMPT,
        tools=tools,
        max_tool_use=10,
    )


def handler(event, _context=None):
    agent = create_agent()
    claim_id = event.get("claim_id", "unknown")
    extraction = event.get("extraction", {})

    prompt = (
        f"Verify coverage for claim {claim_id}. "
        f"Extracted data: {extraction}"
    )
    response = agent(prompt)
    return {"claim_id": claim_id, "coverage": response.text}
