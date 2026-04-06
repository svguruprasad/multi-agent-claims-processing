"""Damage Assessment Agent for insurance claims processing.

Scores claim severity using ML models and historical loss data.
Runs on Anthropic Claude Sonnet via Amazon Bedrock.
"""

from strands import Agent
from strands.models.bedrock import BedrockModel
from strands_tools import http_request

SYSTEM_PROMPT = """You are a damage assessment specialist for insurance claims.

Given extracted claim data (from the Document Extraction Agent), assess:

1. Severity tier: LOW (under $1,000), MEDIUM ($1,000-$10,000), HIGH ($10,000-$50,000), CRITICAL (over $50,000)
2. Damage category: vehicle, property, medical, liability, combined
3. Confidence score: 0.0 to 1.0 based on evidence quality
4. Risk factors: list factors that affect the assessment (weather, location, vehicle age, prior claims)
5. Comparable claims: reference 2-3 similar historical claims by category and region

Return structured JSON:
{
  "severity": "LOW|MEDIUM|HIGH|CRITICAL",
  "category": "",
  "confidence": 0.0,
  "estimated_payout_range": {"min": 0, "max": 0},
  "risk_factors": [],
  "comparable_claims": [{"id": "", "category": "", "payout": 0}]
}

Base your assessment on the extracted data and tool lookups only.
Do not fabricate comparable claim IDs or payout amounts."""


def create_agent(gateway_tools=None):
    tools = [http_request]
    if gateway_tools:
        tools.extend(gateway_tools)

    return Agent(
        model=BedrockModel(
            model_id="us.anthropic.claude-sonnet-4-20250514",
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
        f"Assess damage for claim {claim_id}. "
        f"Extracted data: {extraction}"
    )
    response = agent(prompt)
    return {"claim_id": claim_id, "assessment": response.text}
