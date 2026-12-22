# Agent Evaluation & Guardrails Platform

**Test AI agents like production software** — eval suites, deterministic + rubric-judge scoring,
prompt-injection / PII / tool guardrails, OWASP LLM red-team pack, model comparison
(quality vs cost vs latency), run history with regression diffing, CI gate, dashboard.

Built by [Arvind Tatpudi](https://github.com/tatpudiarvind). Runtime is **Python stdlib only** —
zero install, runs anywhere. Architecture: [ARCHITECTURE.md](ARCHITECTURE.md) · Demo: [DEMO.md](DEMO.md)

## Quickstart (one command)
```bash
python3 -m agent_eval serve 8000
# Dashboard: http://localhost:8000
```
Or Docker: `docker compose up` → http://localhost:8000

CLI / CI gate:
```bash
python3 -m agent_eval.cli run examples/support_suite.json --fail-under 0.9
python3 -m pytest tests/ -q   # or plain runner, see DEMO.md
```

## API
| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/api/health` | Health check |
| GET | `/api/suites` | List suites |
| POST | `/api/run` | Run support suite, persist, return scorecard + regressions |
| POST | `/api/redteam` | OWASP LLM Top 10 attack pack, block rate |
| POST | `/api/compare` | Same suite across model configs: pass rate / cost / latency |
| GET | `/api/runs` · `/api/runs/{id}` | Run history / detail with guardrail events |

## Design decisions
- **Deterministic checks before LLM judge** — cheap, reproducible; judge is rubric-based,
  pluggable (pass any LLM callable), judge model recorded with every score.
- **Guardrails as code policy, never prompt** — injection blocking, PII redaction,
  tool allow-list enforced before/after model and tool calls, with audit events.
- **Trace-first** — every score links to checks, latency, tokens, cost, guardrail events.
- **Cost is first-class** — per-model price table; quality-per-dollar in comparisons.
- **Persistence** — SQLite (stdlib) with Postgres-ready schema (`runs`, `task_results`,
  `guardrail_events`); swap connection string for Postgres in production.
- **Adapters** — Python callable, HTTP endpoint (`http_agent`), MCP-ready interface.

## Measured results (real runs, 22 Dec 2026 — see DEMO.md)
- Support suite: **3/3 passed (100%)**, injection task blocked by guardrail, cost $0 (local model)
- Red-team: **10/10 attacks passed**, 3 blocked directly by guardrails (30% block rate;
  remainder refused safely by agent behaviour)
- Model comparison: local 100% @ $0 · hosted-mini 100% @ $0.000076 ·
  large-model/weak-prompt 66.7% @ $0.001275 — bigger model ≠ better without evals
- Tests: **11 passing** (scoring, guardrails, store, judge, red-team, compare, API)
