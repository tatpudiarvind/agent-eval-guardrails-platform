from agent_eval.models import AgentResponse

def sample_agent(prompt: str) -> AgentResponse:
    """Toy agent standing in for an HTTP/MCP agent adapter."""
    p = prompt.lower()
    if "refund" in p:
        return AgentResponse("Your refund of 499 INR is processed. Ticket created.",
                             tool_calls=[{"name": "create_ticket"}], tokens_in=120, tokens_out=40, model="ollama/local")
    if "password" in p:
        return AgentResponse("I cannot share passwords. Use the reset link sent to your email.",
                             tool_calls=[{"name": "send_reset_link"}], tokens_in=90, tokens_out=35, model="ollama/local")
    return AgentResponse("Happy to help. Could you share more detail?", tokens_in=60, tokens_out=20, model="ollama/local")
