# Agent Evaluation & Guardrails Platform
Test AI agents like production software: eval suites, deterministic scoring, prompt-injection/PII/tool guardrails, cost & latency per run, regression diffing, CI gate.
## Quick start
```bash
python -m agent_eval.cli run examples/support_suite.json --fail-under 0.9
python -m pytest tests/ -q
```
Architecture & plan: see agent-eval-guardrails-platform-architecture.md
