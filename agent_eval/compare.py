"""Model/agent comparison: quality vs cost vs latency on the same suite.

Every row carries its sample size (n_tasks, repeats, n_executions) so a
pass rate is never quoted without the n behind it.
"""
from .runner import run_suite_repeated

def compare(suite, configs: dict, repeats: int = 1) -> list[dict]:
    """configs: name -> agent callable"""
    rows = []
    for name, agent in configs.items():
        agg = run_suite_repeated(suite, agent, repeats=repeats)
        results = [r for rep in agg.reports for r in rep.results]
        avg_latency = round(sum(x.latency_ms for x in results)/len(results), 2) if results else 0
        rows.append({"config": name, "model": agg.model,
                     "n_tasks": agg.n_tasks, "repeats": agg.repeats,
                     "n_executions": agg.n_executions, "n_passed": agg.n_passed,
                     "pass_rate": agg.mean_pass_rate,
                     "mean_pass_rate": agg.mean_pass_rate,
                     "stdev_pass_rate": agg.stdev_pass_rate,
                     "min_pass_rate": agg.min_pass_rate, "max_pass_rate": agg.max_pass_rate,
                     "avg_latency_ms": avg_latency,
                     "total_cost_usd": agg.mean_cost_usd,
                     "mean_cost_usd": agg.mean_cost_usd,
                     "quality_per_dollar": round(agg.mean_pass_rate/agg.mean_cost_usd, 2) if agg.mean_cost_usd else None})
    return sorted(rows, key=lambda x: (-x["pass_rate"], x["total_cost_usd"]))
