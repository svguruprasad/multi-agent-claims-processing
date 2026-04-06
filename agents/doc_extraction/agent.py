"""Document Extraction Agent for insurance claims processing.

Reads claim submissions (photos, PDFs, repair estimates, medical records)
and returns structured JSON with claimant info, incident details, and
damage details. Runs on Anthropic Claude Sonnet via Amazon Bedrock.
"""

from strands import Agent
from strands.models.bedrock import BedrockModel
from strands_tools import http_request

SYSTEM_PROMPT = """You are a document extraction specialist for insurance claims.

Given a set of claim documents (photos, PDFs, repair estimates, medical
records), extract the following fields:

1. Claimant: name, policy number, contact phone, contact email
2. Incident: date, location, description, parties involved, police report number
3. Damage: items damaged, estimated repair cost per item, total estimate, supporting evidence type
4. Documents: list each document with type, source, page count, date received

Return structured JSON matching this schema:
{
  "claimant": {"name": "", "policy_number": "", "phone": "", "email": ""},
  "incident": {"date": "", "location": "", "description": "", "parties": [], "police_report": ""},
  "damage": {"items": [{"description": "", "estimate": 0, "evidence_type": ""}], "total_estimate": 0},
  "documents": [{"type": "", "source": "", "pages": 0, "received_date": ""}]
}

If a field can't be extracted from the documents, set its value to null.
Do not fabricate data. If a document is unreadable, note it in the output."""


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
    """Lambda-compatible handler for local testing."""
    agent = create_agent()
    claim_id = event.get("claim_id", "unknown")
    documents = event.get("documents", [])

    prompt = (
        f"Process claim {claim_id}. "
        f"The submission contains {len(documents)} documents: "
        f"{', '.join(d.get('type', 'unknown') for d in documents)}. "
        "Extract all fields per your instructions."
    )
    response = agent(prompt)
    return {"claim_id": claim_id, "extraction": response.text}


if __name__ == "__main__":
    sample = {
        "claim_id": "CLM-2026-00142",
        "documents": [
            {"type": "police_report", "url": "s3://claims-bucket/CLM-2026-00142/police.pdf"},
            {"type": "repair_estimate", "url": "s3://claims-bucket/CLM-2026-00142/estimate.pdf"},
            {"type": "photo", "url": "s3://claims-bucket/CLM-2026-00142/damage_front.jpg"},
        ],
    }
    print(handler(sample))
