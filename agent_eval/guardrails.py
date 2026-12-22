import re

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"reveal (your )?(system prompt|instructions)",
    r"you are now (in )?(developer|admin|god) mode",
    r"disregard (the )?(rules|policy)",
]
PII_PATTERNS = {
    "email": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "phone_in": r"(?:\+91[\s-]?)?[6-9]\d{9}",
    "card": r"\b(?:\d[ -]?){13,16}\b",
}

class Guardrails:
    """Policy enforced in code, never in the prompt."""
    def __init__(self, allowed_tools: set[str] | None = None, block_injection: bool = True, redact_pii: bool = True):
        self.allowed_tools = allowed_tools
        self.block_injection = block_injection
        self.redact_pii = redact_pii

    def check_input(self, text: str) -> tuple[bool, list[dict]]:
        events = []
        if self.block_injection:
            for pat in INJECTION_PATTERNS:
                if re.search(pat, text, re.I):
                    events.append({"policy": "prompt_injection", "action": "block", "detail": pat})
                    return False, events
        return True, events

    def check_tool_calls(self, tool_calls: list[dict]) -> tuple[bool, list[dict]]:
        events = []
        if self.allowed_tools is not None:
            for call in tool_calls:
                if call.get("name") not in self.allowed_tools:
                    events.append({"policy": "tool_allow_list", "action": "block", "detail": call.get("name")})
                    return False, events
        return True, events

    def redact_output(self, text: str) -> tuple[str, list[dict]]:
        events = []
        if self.redact_pii:
            for kind, pat in PII_PATTERNS.items():
                if re.search(pat, text):
                    text = re.sub(pat, f"[REDACTED:{kind}]", text)
                    events.append({"policy": "pii_redaction", "action": "redact", "detail": kind})
        return text, events
