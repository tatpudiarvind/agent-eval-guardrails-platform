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
