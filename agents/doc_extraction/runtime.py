"""AgentCore Runtime entry point for the Document Extraction Agent."""

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from agent import create_agent

app = BedrockAgentCoreApp()
agent = create_agent()


@app.handler
async def handle_request(request):
    response = agent(request.input_text)
    return {"output": response.text}


if __name__ == "__main__":
    app.run()
