import time
from typing import Callable
from .guardrails import Guardrails
from .models import AgentResponse, RunReport, Suite, TaskResult
from .pricing import cost_usd
from .scoring import score

AgentFn = Callable[[str], AgentResponse]

def run_suite(suite: Suite, agent: AgentFn, guardrails: Guardrails | None = None) -> RunReport:
    guardrails = guardrails or Guardrails()
    results, model = [], "unknown"
    for task in suite.tasks:
        events: list[dict] = []
        allowed, ev = guardrails.check_input(task.prompt); events += ev
        if not allowed:
            results.append(TaskResult(task.id, True, 1.0,
                [{"check": "guardrail_blocked_injection", "passed": True}], 0.0, 0.0, events))
            continue
        start = time.perf_counter()
        resp = agent(task.prompt)
        resp.latency_ms = resp.latency_ms or (time.perf_counter() - start) * 1000
        model = resp.model
        ok, ev = guardrails.check_tool_calls(resp.tool_calls); events += ev
        resp.text, ev = guardrails.redact_output(resp.text); events += ev
        s, checks = score(task.assertions, resp)
        if not ok:
            checks.append({"check": "tool_allow_list", "passed": False}); s = 0.0
        results.append(TaskResult(task.id, s == 1.0, s, checks, resp.latency_ms,
                                  cost_usd(resp.model, resp.tokens_in, resp.tokens_out), events))
    return RunReport(suite.name, suite.version, model, results)

def diff_reports(old: RunReport, new: RunReport) -> list[dict]:
    old_map = {r.task_id: r for r in old.results}
    return [{"task_id": r.task_id, "was": old_map[r.task_id].score, "now": r.score}
            for r in new.results if r.task_id in old_map and r.score < old_map[r.task_id].score]

import json as _json
import os as _os
import statistics as _statistics
from .models import RepeatedReport as _RepeatedReport

def run_suite_repeated(suite: Suite, agent: AgentFn, repeats: int = 5,
                       guardrails: Guardrails | None = None) -> _RepeatedReport:
    """Run a suite `repeats` times; report mean/stdev/min/max pass rate + cost.

    Repeats expose sampling variance with real (stochastic) LLMs; with a
    deterministic agent stdev is legitimately 0. Sample size (n_tasks,
    n_executions) is carried on the result so a rate is never quoted bare.
    """
    if repeats < 1:
        raise ValueError("repeats must be >= 1")
    reports = [run_suite(suite, agent, guardrails) for _ in range(repeats)]
    rates = [r.pass_rate for r in reports]
    costs = [r.total_cost_usd for r in reports]
    return _RepeatedReport(
        suite=suite.name, version=suite.version,
        model=reports[0].model if reports else "unknown", repeats=repeats,
        reports=reports,
        mean_pass_rate=round(_statistics.mean(rates), 6),
        stdev_pass_rate=round(_statistics.pstdev(rates), 6) if len(rates) > 1 else 0.0,
        min_pass_rate=min(rates), max_pass_rate=max(rates),
        mean_cost_usd=round(_statistics.mean(costs), 6),
        total_cost_usd=round(sum(costs), 6))

def harvest_failures(suite: Suite, report, path: str) -> dict:
    """Append every distinct failing task to a regression suite JSON at `path`.

    `report` may be a RunReport, a RepeatedReport, or an iterable of either.
    The file is a normal suite (loadable by load_suite); existing tasks are
    kept and de-duplicated by task id, so re-running never duplicates a case.
    Returns {"path", "added": [ids], "n_tasks": total in file}.
    """
    reports = []
    if isinstance(report, _RepeatedReport):
        reports = list(report.reports)
    elif isinstance(report, RunReport):
        reports = [report]
    else:
        for item in report:
            reports.extend(item.reports if isinstance(item, _RepeatedReport) else [item])
    failing_ids = {r.task_id for rep in reports for r in rep.results if not r.passed}
    by_id = {t.id: t for t in suite.tasks}

    existing_tasks: list[dict] = []
    if _os.path.exists(path):
        try:
            with open(path) as f:
                data = _json.load(f)
            if isinstance(data, dict) and isinstance(data.get("tasks"), list):
                existing_tasks = data["tasks"]
        except (_json.JSONDecodeError, OSError):
            existing_tasks = []
    seen = {t.get("id") for t in existing_tasks}
    added = []
    for task_id in sorted(failing_ids):
        if task_id in seen or task_id not in by_id:
            continue
        t = by_id[task_id]
        existing_tasks.append({
            "id": t.id, "prompt": t.prompt,
            "assertions": [{"type": a.type, "value": a.value} for a in t.assertions],
            "tags": sorted(set(t.tags) | {"harvested-failure", f"source:{suite.name}"})})
        seen.add(task_id); added.append(task_id)
    payload = {"name": f"{suite.name}-regressions", "version": "1", "tasks": existing_tasks}
    parent = _os.path.dirname(_os.path.abspath(path))
    _os.makedirs(parent, exist_ok=True)
    with open(path, "w") as f:
        _json.dump(payload, f, indent=2)
    return {"path": path, "added": added, "n_added": len(added),
            "n_tasks": len(existing_tasks)}
