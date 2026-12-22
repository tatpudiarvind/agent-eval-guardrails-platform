"""Model/agent comparison: quality vs cost vs latency on the same suite."""
from .runner import run_suite

def compare(suite, configs: dict) -> list[dict]:
    """configs: name -> agent callable"""
    rows = []
    for name, agent in configs.items():
        r = run_suite(suite, agent)
        avg_latency = round(sum(x.latency_ms for x in r.results)/len(r.results), 2) if r.results else 0
        rows.append({"config": name, "model": r.model, "pass_rate": r.pass_rate,
                     "avg_latency_ms": avg_latency, "total_cost_usd": r.total_cost_usd,
                     "quality_per_dollar": round(r.pass_rate/r.total_cost_usd, 2) if r.total_cost_usd else None})
    return sorted(rows, key=lambda x: (-x["pass_rate"], x["total_cost_usd"]))
