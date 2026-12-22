"""Stdlib HTTP API + dashboard (zero-install). FastAPI-compatible route shapes;
swap in FastAPI in production without changing clients."""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .adapters import variant_agent
from .compare import compare
from .redteam import run_redteam
from .runner import run_suite
from .store import Store
from .suite import load_suite
from examples.sample_agent import sample_agent

store = Store(os.environ.get("AGENT_EVAL_DB", "agent_eval.db"))
SUITE_PATH = os.path.join(os.path.dirname(__file__), "..", "examples", "support_suite.json")
STATIC = os.path.join(os.path.dirname(__file__), "static", "index.html")

def report_dict(report, run_id=None):
    return {"run_id": run_id, "suite": report.suite, "model": report.model,
            "n_tasks": report.n_tasks, "n_executions": report.n_executions,
            "n_passed": report.n_passed, "pass_summary": report.pass_summary,
            "pass_rate": report.pass_rate, "total_cost_usd": report.total_cost_usd,
            "results": [{"task": r.task_id, "passed": r.passed, "score": r.score,
                         "latency_ms": round(r.latency_ms,2), "cost_usd": r.cost_usd,
                         "checks": r.checks, "guardrail_events": r.guardrail_events} for r in report.results]}

class Handler(BaseHTTPRequestHandler):
    def _json(self, data, code=200):
        body = json.dumps(data).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = open(STATIC, "rb").read()
            self.send_response(200); self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/api/health": self._json({"status": "ok"})
        elif self.path == "/api/runs": self._json(store.list_runs())
        elif self.path.startswith("/api/runs/"):
            run = store.get_run(int(self.path.split("/")[-1]))
            self._json(run or {"error": "not found"}, 200 if run else 404)
        elif self.path == "/api/suites":
            s = load_suite(SUITE_PATH)
            self._json([{"name": s.name, "version": s.version, "tasks": len(s.tasks)},
                        {"name": "redteam-owasp-llm", "version": "1", "tasks": 10}])
        else: self._json({"error": "not found"}, 404)
    def do_POST(self):
        suite = load_suite(SUITE_PATH)
        if self.path == "/api/run":
            report = run_suite(suite, sample_agent)
            run_id = store.save_run(report)
            out = report_dict(report, run_id); out["regressions"] = store.regression_diff(run_id)
            self._json(out)
        elif self.path == "/api/redteam": self._json(run_redteam(sample_agent))
        elif self.path == "/api/compare":
            self._json(compare(suite, {
                "local-ollama": variant_agent(sample_agent, "ollama/local"),
                "hosted-mini": variant_agent(sample_agent, "gpt-4o-mini"),
                "hosted-large-weak-prompt": variant_agent(sample_agent, "gpt-4o", degrade=True)}))
        else: self._json({"error": "not found"}, 404)

def serve(port=8000):
    print(f"Dashboard: http://localhost:{port}  API: http://localhost:{port}/api/health")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()

if __name__ == "__main__":
    serve(int(os.environ.get("PORT", "8000")))
