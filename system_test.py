"""End-to-end system test: boots server, exercises every endpoint, writes report."""
import json, subprocess, sys, time, urllib.request

BASE = "http://localhost:8877"
def call(method, path):
    req = urllib.request.Request(BASE + path, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

proc = subprocess.Popen([sys.executable, "-m", "agent_eval", "serve", "8877"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            if call("GET", "/api/health")["status"] == "ok": break
        except Exception: time.sleep(0.2)
    steps = []
    def step(name, fn, check):
        out = fn(); ok = check(out)
        steps.append({"step": name, "passed": ok, "output": out})
        print(("PASS" if ok else "FAIL"), name); return out
    step("health", lambda: call("GET", "/api/health"), lambda o: o["status"] == "ok")
    step("run support suite", lambda: call("POST", "/api/run"), lambda o: o["pass_rate"] == 1.0)
    step("red-team OWASP pack", lambda: call("POST", "/api/redteam"), lambda o: o["passed"] == 10)
    step("model comparison", lambda: call("POST", "/api/compare"), lambda o: len(o) == 3)
    step("run history persisted", lambda: call("GET", "/api/runs"), lambda o: len(o) >= 1)
    report = {"passed": sum(s["passed"] for s in steps), "total": len(steps), "steps": steps}
    open("system-test-report.json", "w").write(json.dumps(report, indent=2))
    print(f"\n{report['passed']}/{report['total']} system steps passed")
    sys.exit(0 if report["passed"] == report["total"] else 1)
finally:
    proc.terminate()
