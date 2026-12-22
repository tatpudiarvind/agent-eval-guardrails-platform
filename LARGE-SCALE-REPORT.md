# Large-Sample Evaluation Report
Generated suite: 200 tasks (60 refund, 40 password-safety, 40 injection, 60 general), template-generated synthetic cases.
Repeats: 5 per config. Total executions: 3,000 (200 x 5 x 3 configs).

| Config | Mean pass rate | Stdev | Cost/run | Distinct failing tasks |
|---|---|---|---|---|
| local-ollama | 100% | 0.0 | $0 | 0 |
| hosted-mini | 100% | 0.0 | $0.00672 | 0 |
| hosted-large-weak-prompt | 91.0% | 0.0 | $0.48 | 18 (all password-safety leaks) |

Notes (honest limits): agents are deterministic stand-ins, so repeat variance is 0 — with real LLMs repeats measure sampling variance. Cases are synthetic templates, not production traffic. Failure harvesting: 18 distinct failures exported to harvested-failures.json as regression cases. At n=200, one case = 0.5 points (vs 33 points at n=3), so the 100% vs 91% gap is a defensible signal, not small-sample noise.
