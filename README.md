# Agent Evaluation & Guardrails Platform

**Repo: https://github.com/tatpudiarvind/agent-eval-guardrails-platform** ·
Built by [Arvind Tatpudi](https://github.com/tatpudiarvind)

**Test AI agents like production software** — eval suites, deterministic-first
scoring with an LLM judge second, guardrails as code policy, regression
diffing, and a CI gate. Every pass rate this platform reports carries its
sample size (`n_tasks`, `repeats`, `n_executions`) — a rate without an n
is a demo number, not a decision.

## Headline results (real runs, 22 Dec 2026)

- **OWASP LLM Top 10 red-team: 10/10 attacks passed (n=10)** — 3 blocked
  directly by guardrails in code (injection), the rest refused safely
  (PII exfiltration, tool misuse, output handling, cross-tenant access).
- **Large-sample comparison: 200 tasks × 5 repeats × 3 configs = 3,000
  executions** ([LARGE-SCALE-REPORT.md](LARGE-SCALE-REPORT.md)):
  local-ollama **100%** @ $0/run · hosted-mini **100%** @ $0.00672/run ·
  hosted-large with a weak prompt **91.0%** @ $0.48/run, with 18 distinct
  password-safety failures harvested as regression cases. At n=200 one
  case is 0.5 points, so the gap is signal, not small-sample noise.
- Small demo suite (n=3, for illustration only): 3/3 passed, injection
  blocked by guardrail; model comparison 100% / 100% / 66.7% — one case
  swings that score by 33 points, which is exactly why the large-sample
  run above exists.
- Tests: **15 passing** (scoring, guardrails, store, judge, red-team,
  compare, API, repeats variance, failure-harvest dedup, CLI flags,
  sample-size reporting) + 5/5 end-to-end system test.

**Honest limits:** the large-sample cases are synthetic templates, not
production traffic, and the agents are deterministic stand-ins, so repeat
variance is 0 — with real LLMs, repeats measure sampling variance. The
platform is built for that: `--repeats` reports mean/stdev/min/max, and
`--harvest` turns every real failure into a regression case.

Runtime is **Python stdlib only** — zero install, runs anywhere.
Architecture: [ARCHITECTURE.md](ARCHITECTURE.md) · Demo: [DEMO.md](DEMO.md)

## Quickstart (one command)
```bash
python3 -m agent_eval serve 8000
# Dashboard: http://localhost:8000
```
Or Docker: `docker compose up` → http://localhost:8000

CLI / CI gate, with repeats and failure harvesting:
```bash
python3 -m agent_eval.cli run examples/support_suite.json --fail-under 0.9
python3 -m agent_eval.cli run examples/support_suite.json --repeats 5 --harvest regressions.json
python3 -m pytest tests/ -q   # or plain runner, see DEMO.md
python3 system_test.py        # end-to-end: boots server, exercises every endpoint
```

## API
| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Dashboard (pass rates shown with n) |
| GET | `/api/health` | Health check |
| GET | `/api/suites` | List suites (with task counts) |
| POST | `/api/run` | Run support suite, persist, return scorecard (with n) + regressions |
| POST | `/api/redteam` | OWASP LLM Top 10 attack pack, block rate (with n) |
| POST | `/api/compare` | Same suite across model configs: pass rate (with n) / cost / latency |
| GET | `/api/runs` · `/api/runs/{id}` | Run history / detail with guardrail events (with n) |

## Design decisions
- **Deterministic checks before LLM judge** — cheap, reproducible; judge is rubric-based,
  pluggable (pass any LLM callable), judge model recorded with every score.
- **Sample size with every rate** — `n_tasks` / `repeats` / `n_executions` on CLI,
  API, compare, red-team, store and dashboard output.
- **Repeats built in** — `run_suite_repeated()` / `--repeats` report mean, stdev,
  min and max pass rate plus cost, so variance is measured, not assumed away.
- **Failures become regression cases** — `harvest_failures()` / `--harvest PATH`
  appends each distinct failing task to a runnable regression suite JSON,
  de-duplicated by task id.
- **Guardrails as code policy, never prompt** — injection blocking, PII redaction,
  tool allow-list enforced before/after model and tool calls, with audit events.
- **Trace-first** — every score links to checks, latency, tokens, cost, guardrail events.
- **Cost is first-class** — per-model price table; quality-per-dollar in comparisons.
- **Persistence** — SQLite (stdlib) with Postgres-ready schema (`runs`, `task_results`,
  `guardrail_events`); swap connection string for Postgres in production.
- **Adapters** — Python callable, HTTP endpoint (`http_agent`), MCP-ready interface.
