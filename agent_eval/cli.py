import argparse, json, sys
from .runner import run_suite
from .suite import load_suite
from examples.sample_agent import sample_agent

def main() -> int:
    p = argparse.ArgumentParser(prog="agent-eval")
    p.add_argument("command", choices=["run"])
    p.add_argument("suite")
    p.add_argument("--fail-under", type=float, default=0.0)
    args = p.parse_args()
    report = run_suite(load_suite(args.suite), sample_agent)
    print(json.dumps({"suite": report.suite, "pass_rate": report.pass_rate,
                      "cost_usd": report.total_cost_usd,
                      "results": [{"task": r.task_id, "passed": r.passed, "score": r.score,
                                   "guardrails": r.guardrail_events} for r in report.results]}, indent=2))
    return 0 if report.pass_rate >= args.fail_under else 1

if __name__ == "__main__":
    sys.exit(main())
