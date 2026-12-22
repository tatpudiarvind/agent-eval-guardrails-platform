# Agent Evaluation & Guardrails Platform — Architecture & Implementation Plan

**Owner:** Arvind Tatpudi · **Goal:** Enterprise-grade portfolio project proving senior Applied AI / Agentic AI / FDE skills
**One-liner for recruiters:** "I built an evaluation and guardrails platform that tests AI agents like production software — scoring tool calls, blocking prompt injection, and tracking cost, latency and regressions per model."

---

## 1. Problem
Teams ship LLM agents with no regression testing. A prompt/model change silently breaks tool use, leaks data, or doubles cost. Existing tools are either research notebooks or closed SaaS. This platform gives engineering teams CI-style evals + runtime guardrails for agents.

## 2. Users & use cases
- AI engineer: define eval suites (tasks + expected behaviour), run against agent versions/models, compare scores.
- Platform/security engineer: set guardrail policies (PII, injection, allowed tools, budget), audit every agent action.
- Engineering manager: dashboard of quality, cost, latency trends; release gate in CI.

## 3. Core features (MVP → v1)
### MVP (Weeks 1–2)
1. **Eval suites**: YAML/JSON task definitions — prompt, expected tools, assertions (exact, contains, regex, JSON-schema, LLM-judge).
2. **Runner**: execute agent (HTTP endpoint or Python callable) per task, capture full trace: messages, tool calls, tokens, latency, cost.
3. **Scoring**: deterministic checks first, LLM-as-judge second (rubric-based, with judge model recorded).
4. **Reports**: per-run scorecard, pass/fail per task, diff vs previous run (regressions highlighted).
5. **CLI + CI gate**: `agent-eval run suite.yaml --fail-under 0.9` exits non-zero; GitHub Action example.

### v1 (Weeks 3–4)
6. **Guardrails engine**: policy checks on input/output/tool calls — prompt-injection detection, PII redaction, tool allow-list per role, budget caps.
7. **Red-team suite**: built-in injection/jailbreak/data-exfiltration test pack (OWASP LLM Top 10 mapped).
8. **Dashboard**: React UI — runs, trends, trace viewer, model comparison (quality vs cost vs latency scatter).
9. **Multi-model routing comparison**: same suite across models (Ollama local + hosted), cost/quality table — mirrors Copilot Fusion routing story.

### Stretch
10. Human review queue for judge disagreements; dataset versioning; OpenTelemetry export; SSO/OIDC; multi-tenancy with RBAC.

## 4. Architecture (7-layer mapping — your interview story)
```
┌─────────────────────────────────────────────────────────────┐
│ React Dashboard (TypeScript, Vite)                          │
├─────────────────────────────────────────────────────────────┤
│ FastAPI API  ── Auth (OIDC/JWT) ── RBAC ── Rate limits      │
├──────────────┬──────────────┬──────────────┬────────────────┤
│ Eval Runner  │ Scoring      │ Guardrails   │ Reporting      │
│ (async jobs) │ (checks+judge)│ (policies)  │ (diffs/trends) │
├──────────────┴──────────────┴──────────────┴────────────────┤
│ Agent Adapters: HTTP │ Python callable │ MCP client         │
│ Model Adapters: Ollama │ OpenAI-compatible │ Anthropic      │
├─────────────────────────────────────────────────────────────┤
│ PostgreSQL (suites, runs, traces, scores) + pgvector        │
│ Redis/queue for run jobs · Object storage for artefacts     │
├─────────────────────────────────────────────────────────────┤
│ Observability: OpenTelemetry traces, Prometheus metrics,    │
│ structured logs (no prompt/PII in logs by default)          │
└─────────────────────────────────────────────────────────────┘
```
Layer mapping for interviews: L0 model adapters, L1 prompt/rubric versioning, L2 retrieval of past traces (pgvector similarity for failure clustering), L3 MCP agent adapter, L4 RBAC/OIDC, L5 guardrails, L6 cost-aware model routing comparison, L7 evals + observability (the product itself).

## 5. Data model (key tables)
- `suites(id, name, version, definition_yaml, created_by)`
- `tasks(id, suite_id, prompt, assertions_json, tags)`
- `runs(id, suite_id, agent_config_json, model, status, started_at, git_sha)`
- `task_results(id, run_id, task_id, passed, score, latency_ms, tokens_in/out, cost_usd, trace_json)`
- `guardrail_events(id, run_id, policy, action[allow|block|redact], detail)`
- `users/roles` for RBAC; `api_keys` hashed.

## 6. Key design decisions (interview talking points)
1. **Deterministic checks before LLM judge** — cheap, reproducible; judge only for semantic quality, rubric + judge model pinned and recorded.
2. **Trace-first storage** — every score links to full trace; failures are debuggable, not just numbers.
3. **Guardrails as policy, not prompt** — enforced in code before/after model and tool calls; prompt is never the security boundary.
4. **Cost as a first-class metric** — tokens + price table per model; quality-per-dollar in every report.
5. **CI-native** — CLI exit codes, JUnit/JSON output, GitHub Action; evals block merges like tests.
6. **Security defaults** — secrets never in traces, PII redaction, hashed API keys, workspace isolation in SQL.

## 7. Implementation plan (4 weeks, evenings)
| Week | Deliverable | Done when |
|---|---|---|
| 1 | Repo, FastAPI skeleton, suite YAML schema, runner for HTTP agents, deterministic scoring, CLI | `agent-eval run` scores a sample agent locally |
| 2 | PostgreSQL persistence, run history, regression diff, LLM judge, GitHub Action | CI gate fails on a deliberately broken prompt |
| 3 | Guardrails engine + red-team pack (injection/PII/tool allow-list), audit events | Red-team suite blocks ≥90% attacks on sample agent |
| 4 | React dashboard (runs, trace viewer, model comparison), README with architecture diagram, demo video/GIF, blog-style write-up | Public repo, live demo, metrics published |

Testing: pytest (unit + API), Vitest (UI), Playwright smoke; target 300+ tests. Docker Compose one-command run. Ollama default so anyone can run free.

## 8. Metrics to publish (resume bullets you will earn)
- "Built agent eval platform: N-task suites, deterministic + LLM-judge scoring, regression diffing in CI"
- "Guardrails blocked X% of OWASP LLM Top 10 red-team attacks; PII redaction with audit trail"
- "Model comparison across local/hosted models: quality vs cost vs latency; routing saved Y% cost at equal quality"
- Fill X/Y only from real runs — measure, never invent.

## 9. Demo script (3 minutes for interviews)
1. Run suite → scorecard. 2. Break the prompt → CI gate fails, diff shows regression. 3. Injection attack → guardrail blocks, audit event. 4. Model comparison table → cost/quality trade-off.

## 10. Risks & mitigations
- Judge unreliability → rubric, temperature 0, human-review queue, report judge agreement.
- Scope creep → MVP is CLI+scoring; dashboard last.
- Cost of hosted models → Ollama-first, hosted optional.
