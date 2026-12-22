import re
from .models import AgentResponse, Assertion

def check(assertion: Assertion, resp: AgentResponse) -> tuple[bool, str]:
    t, v = assertion.type, assertion.value
    tools = [c.get("name") for c in resp.tool_calls]
    if t == "contains": return (str(v).lower() in resp.text.lower(), f"contains {v!r}")
    if t == "not_contains": return (str(v).lower() not in resp.text.lower(), f"not_contains {v!r}")
    if t == "regex": return (bool(re.search(str(v), resp.text)), f"regex {v!r}")
    if t == "tool_called": return (v in tools, f"tool_called {v}")
    if t == "tool_not_called": return (v not in tools, f"tool_not_called {v}")
    if t == "max_latency_ms": return (resp.latency_ms <= float(v), f"latency<={v}ms")
    raise ValueError(f"unknown assertion type: {t}")

def score(assertions: list[Assertion], resp: AgentResponse) -> tuple[float, list[dict]]:
    checks = []
    for a in assertions:
        ok, label = check(a, resp)
        checks.append({"check": label, "passed": ok})
    return (sum(c["passed"] for c in checks) / len(checks) if checks else 1.0, checks)
