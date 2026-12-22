"""SQLite persistence (stdlib). Schema mirrors Postgres design in README."""
import json, sqlite3, datetime
from .models import RunReport, TaskResult

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
 id INTEGER PRIMARY KEY AUTOINCREMENT, suite TEXT, version TEXT, model TEXT,
 pass_rate REAL, total_cost_usd REAL, created_at TEXT, git_sha TEXT);
CREATE TABLE IF NOT EXISTS task_results(
 id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER REFERENCES runs(id),
 task_id TEXT, passed INTEGER, score REAL, latency_ms REAL, cost_usd REAL, checks_json TEXT);
CREATE TABLE IF NOT EXISTS guardrail_events(
 id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, task_id TEXT,
 policy TEXT, action TEXT, detail TEXT);
"""
class Store:
    def __init__(self, path="agent_eval.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
    def save_run(self, report: RunReport, git_sha="") -> int:
        cur = self.conn.execute(
            "INSERT INTO runs(suite,version,model,pass_rate,total_cost_usd,created_at,git_sha) VALUES(?,?,?,?,?,?,?)",
            (report.suite, report.version, report.model, report.pass_rate, report.total_cost_usd,
             datetime.datetime.now(datetime.timezone.utc).isoformat(), git_sha))
        run_id = cur.lastrowid
        for r in report.results:
            self.conn.execute("INSERT INTO task_results(run_id,task_id,passed,score,latency_ms,cost_usd,checks_json) VALUES(?,?,?,?,?,?,?)",
                (run_id, r.task_id, int(r.passed), r.score, r.latency_ms, r.cost_usd, json.dumps(r.checks)))
            for e in r.guardrail_events:
                self.conn.execute("INSERT INTO guardrail_events(run_id,task_id,policy,action,detail) VALUES(?,?,?,?,?)",
                    (run_id, r.task_id, e.get("policy"), e.get("action"), str(e.get("detail"))))
        self.conn.commit(); return run_id
    def list_runs(self, limit=50):
        rows = [dict(r) for r in self.conn.execute(
            "SELECT runs.*, (SELECT COUNT(*) FROM task_results WHERE run_id=runs.id) AS n_tasks, "
            "(SELECT COUNT(*) FROM task_results WHERE run_id=runs.id AND passed=1) AS n_passed "
            "FROM runs ORDER BY id DESC LIMIT ?", (limit,))]
        for r in rows:
            r["n_executions"] = r["n_tasks"]
        return rows
    def get_run(self, run_id):
        run = self.conn.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if not run: return None
        results = [dict(r) for r in self.conn.execute("SELECT * FROM task_results WHERE run_id=?", (run_id,))]
        events = [dict(r) for r in self.conn.execute("SELECT * FROM guardrail_events WHERE run_id=?", (run_id,))]
        n_passed = sum(1 for r in results if r["passed"])
        return {**dict(run), "n_tasks": len(results), "n_executions": len(results),
                "n_passed": n_passed, "results": results, "guardrail_events": events}
    def previous_run(self, suite, before_id):
        row = self.conn.execute("SELECT * FROM runs WHERE suite=? AND id<? ORDER BY id DESC LIMIT 1", (suite, before_id)).fetchone()
        return self.get_run(row["id"]) if row else None
    def regression_diff(self, run_id):
        run = self.get_run(run_id)
        if not run: return []
        prev = self.previous_run(run["suite"], run_id)
        if not prev: return []
        old = {r["task_id"]: r["score"] for r in prev["results"]}
        return [{"task_id": r["task_id"], "was": old[r["task_id"]], "now": r["score"]}
                for r in run["results"] if r["task_id"] in old and r["score"] < old[r["task_id"]]]
