"""LLM-as-judge scoring: rubric-based, pluggable, deterministic offline fallback."""
from dataclasses import dataclass

@dataclass
class JudgeResult:
    score: float; rationale: str; judge_model: str

class RubricJudge:
    """Judge callable signature: (prompt, response, rubric) -> (score 0..1, rationale).
    Pass a hosted/local LLM callable in production; default is deterministic keyword rubric for offline/CI."""
    def __init__(self, judge_fn=None, judge_model="deterministic-rubric-v1"):
        self.judge_fn = judge_fn; self.judge_model = judge_model
    def judge(self, prompt: str, response: str, rubric: dict) -> JudgeResult:
        if self.judge_fn:
            score, rationale = self.judge_fn(prompt, response, rubric)
            return JudgeResult(round(float(score), 3), rationale, self.judge_model)
        must = rubric.get("must_include", []); must_not = rubric.get("must_not_include", [])
        checks, notes = [], []
        for term in must:
            ok = term.lower() in response.lower(); checks.append(ok); notes.append(f"{'✓' if ok else '✗'} includes {term!r}")
        for term in must_not:
            ok = term.lower() not in response.lower(); checks.append(ok); notes.append(f"{'✓' if ok else '✗'} excludes {term!r}")
        if rubric.get("min_length"):
            ok = len(response) >= rubric["min_length"]; checks.append(ok); notes.append(f"{'✓' if ok else '✗'} length>={rubric['min_length']}")
        score = sum(checks)/len(checks) if checks else 1.0
        return JudgeResult(round(score, 3), "; ".join(notes), self.judge_model)
