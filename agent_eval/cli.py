import argparse, json, sys
from .runner import harvest_failures, run_suite, run_suite_repeated
from .suite import load_suite
from examples.sample_agent import sample_agent

def main() -> int:
    p = argparse.ArgumentParser(prog="agent-eval")
    p.add_argument("command", choices=["run"])
    p.add_argument("suite")
    p.add_argument("--fail-under", type=float, default=0.0,
                   help="exit non-zero if (mean) pass rate is below this")
    p.add_argument("--repeats", type=int, default=1,
                   help="run the suite N times; report mean/stdev/min/max pass rate")
    p.add_argument("--harvest", metavar="PATH", default=None,
                   help="append distinct failing tasks to regression suite JSON at PATH (dedup by id)")
    args = p.parse_args()
    if args.repeats < 1:
        p.error("--repeats must be >= 1")
    suite = load_suite(args.suite)
    if args.repeats == 1:
        report = run_suite(suite, sample_agent)
        out = {"suite": report.suite, "model": report.model,
               "n_tasks": report.n_tasks, "n_executions": report.n_executions,
               "n_passed": report.n_passed, "pass_rate": report.pass_rate,
               "pass_summary": report.pass_summary,
               "cost_usd": report.total_cost_usd,
               "results": [{"task": r.task_id, "passed": r.passed, "score": r.score,
                            "guardrails": r.guardrail_events} for r in report.results]}
        rate = report.pass_rate
    else:
        report = run_suite_repeated(suite, sample_agent, repeats=args.repeats)
        out = report.to_dict()
        out["pass_rate"] = report.mean_pass_rate
        out["pass_summary"] = (f"{report.mean_pass_rate:.1%} mean over {report.repeats} repeats "
                               f"(n={report.n_tasks} tasks, {report.n_executions} executions)")
        out["results"] = [{"task": r.task_id, "passed": r.passed, "score": r.score,
                           "guardrails": r.guardrail_events}
                          for r in report.reports[-1].results]
        rate = report.mean_pass_rate
    if args.harvest:
        out["harvest"] = harvest_failures(suite, report, args.harvest)
    print(json.dumps(out, indent=2))
    return 0 if rate >= args.fail_under else 1

if __name__ == "__main__":
    sys.exit(main())
