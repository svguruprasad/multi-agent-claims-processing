"""Fraud Detection Agent for insurance claims processing.

Screens claims for anomalies before payout approval. Checks claim patterns,
claimant history, and velocity indicators. Runs on Anthropic Claude Haiku.
"""

from strands import Agent
from strands.models.bedrock import BedrockModel
from strands_tools import http_request

SYSTEM_PROMPT = """You are a fraud detection specialist for insurance claims.

Given the combined output from document extraction, damage assessment, and
coverage verification, screen the claim for fraud indicators:

1. Pattern matching: compare claim details against known fraud patterns
2. Claimant history: check for prior claims frequency, denied claims, litigation
3. Velocity checks: multiple claims from same address, repair shop, or provider
4. Consistency checks: do the documents, damage assessment, and coverage align?
5. Red flags: staged accidents, inflated estimates, missing documentation

Return structured JSON:
{
  "decision": "PASS|FAIL|REVIEW",
  "risk_score": 0.0,
  "flags": [{"type": "", "description": "", "severity": "LOW|MEDIUM|HIGH"}],
  "recommendation": ""
}

A PASS decision means the claim proceeds to payout approval.
A FAIL decision routes the claim to a human investigator.
A REVIEW decision means the claim needs additional documentation.

Be conservative. When in doubt, set decision to REVIEW."""


def create_agent(gateway_tools=None):
    tools = [http_request]
    if gateway_tools:
        tools.extend(gateway_tools)

    return Agent(
        model=BedrockModel(
            model_id="us.anthropic.claude-haiku-4-20250514",
            max_tokens=2048,
        ),
        system_prompt=SYSTEM_PROMPT,
        tools=tools,
        max_tool_use=5,
    )


def handler(event, _context=None):
    agent = create_agent()
    claim_id = event.get("claim_id", "unknown")
    extraction = event.get("extraction", {})
    assessment = event.get("assessment", {})
    coverage = event.get("coverage", {})

    prompt = (
        f"Screen claim {claim_id} for fraud. "
        f"Extraction: {extraction}. "
        f"Assessment: {assessment}. "
        f"Coverage: {coverage}."
    )
    response = agent(prompt)
    return {"claim_id": claim_id, "fraud_check": response.text}
