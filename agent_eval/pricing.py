# USD per 1M tokens (in, out) — update as prices change; local models are free.
PRICES = {"ollama/local": (0.0, 0.0), "gpt-4o-mini": (0.15, 0.60), "gpt-4o": (2.50, 10.00),
          "claude-sonnet": (3.00, 15.00)}
def cost_usd(model: str, tokens_in: int, tokens_out: int) -> float:
    pin, pout = PRICES.get(model, (0.0, 0.0))
    return round(tokens_in / 1e6 * pin + tokens_out / 1e6 * pout, 6)
