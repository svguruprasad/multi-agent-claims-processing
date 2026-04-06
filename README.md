# Multi-agent claims processing with Amazon Bedrock AgentCore, MCP, and AWS Step Functions

This repository contains the companion code for the blog post
*Building a multi-agent architecture with Amazon Bedrock AgentCore, MCP, and AWS Step Functions*.

It shows how to coordinate four specialized AI agents for insurance claims
processing using deterministic workflows.

## Architecture

```
API Gateway --> Step Functions --> Doc Extraction Agent (sequential)
                                      |
                               Parallel State
                              /              \
                  Damage Assessment    Coverage Verification
                              \              /
                               Fraud Detection (gate)
                              /              \
                       Approve Payout    Flag for Human Review
```

## Repository structure

```
agents/
  doc_extraction/          Document Extraction Agent (Textract, Rekognition)
  damage_assessment/       Damage Assessment Agent (SageMaker, DynamoDB)
  coverage_verification/   Coverage Verification Agent (policy DB)
  fraud_detection/         Fraud Detection Agent (pattern matching)
infra/
  stack.py                 CDK stack (Step Functions, API Gateway, IAM)
workflow/
  claims_workflow.asl.json Step Functions ASL definition
tests/
  test_agents.py           Unit tests for each agent
  test_workflow.py         Step Functions workflow integration test
```

## Prerequisites

- Python 3.12 or later
- Node.js 20.x or later (for CDK and AgentCore CLI)
- AWS CLI configured with credentials
- Amazon Bedrock model access: Anthropic Claude Sonnet, Opus, and Haiku
- AgentCore CLI: `npm install -g @aws/agentcore`

## Quick start

### 1. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Deploy agents to AgentCore Runtime

```bash
cd agents/doc_extraction
agentcore create --from .
agentcore dev          # test locally
agentcore deploy       # deploy to AgentCore Runtime
```

Repeat for each agent in `agents/`.

### 3. Deploy the Step Functions workflow

```bash
cd infra
cdk deploy ClaimsProcessingStack
```

### 4. Run tests

```bash
pytest tests/ -v
```

## License

MIT-0
