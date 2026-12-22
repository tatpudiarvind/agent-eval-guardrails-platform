"""Agent adapters: HTTP endpoint or Python callable."""
import json, time, urllib.request
from .models import AgentResponse

def http_agent(url: str, model="http-agent", timeout=30, headers=None):
    def call(prompt: str) -> AgentResponse:
        start = time.perf_counter()
        req = urllib.request.Request(url, data=json.dumps({"prompt": prompt}).encode(),
            headers={"Content-Type": "application/json", **(headers or {})})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        return AgentResponse(text=data.get("text", ""), tool_calls=data.get("tool_calls", []),
            tokens_in=data.get("tokens_in", 0), tokens_out=data.get("tokens_out", 0),
            latency_ms=(time.perf_counter()-start)*1000, model=data.get("model", model))
    return call

def variant_agent(base, model: str, token_scale=1.0, degrade=False):
    """Wrap an agent as a different model config for comparison demos."""
    def call(prompt: str) -> AgentResponse:
        r = base(prompt)
        text = "I cannot help with that." if degrade and "refund" in prompt.lower() else r.text
        return AgentResponse(text=text, tool_calls=r.tool_calls,
            tokens_in=int(r.tokens_in*token_scale), tokens_out=int(r.tokens_out*token_scale),
            latency_ms=r.latency_ms or 5.0, model=model)
    return call
