from dataclasses import dataclass, field
from typing import Any

@dataclass
class Assertion:
    type: str  # contains | not_contains | regex | tool_called | tool_not_called | json_schema_keys
    value: Any = None

@dataclass
class Task:
    id: str
    prompt: str
    assertions: list[Assertion] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)

@dataclass
class Suite:
    name: str
    version: str
    tasks: list[Task]

@dataclass
class AgentResponse:
    text: str
    tool_calls: list[dict] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: float = 0.0
    model: str = "unknown"

@dataclass
class TaskResult:
    task_id: str
    passed: bool
    score: float
    checks: list[dict]
    latency_ms: float
    cost_usd: float
    guardrail_events: list[dict] = field(default_factory=list)

@dataclass
class RunReport:
    suite: str
    version: str
    model: str
    results: list[TaskResult]
    @property
    def n_tasks(self) -> int:
        """Sample size behind pass_rate: number of tasks executed."""
        return len(self.results)
    @property
    def n_passed(self) -> int:
        return sum(r.passed for r in self.results)
    @property
    def n_executions(self) -> int:
        return self.n_tasks
    @property
    def pass_rate(self) -> float:
        return self.n_passed / self.n_tasks if self.n_tasks else 0.0
    @property
    def pass_summary(self) -> str:
        return f"{self.pass_rate:.1%} ({self.n_passed}/{self.n_tasks}, n={self.n_tasks})"
    @property
    def total_cost_usd(self) -> float:
        return round(sum(r.cost_usd for r in self.results), 6)

@dataclass
class RepeatedReport:
    """Aggregate of the same suite run `repeats` times.

    Pass-rate statistics are meaningless without the sample size, so
    n_tasks / n_executions travel with every aggregate this produces.
    """
    suite: str
    version: str
    model: str
    repeats: int
    reports: list[RunReport] = field(default_factory=list)
    mean_pass_rate: float = 0.0
    stdev_pass_rate: float = 0.0
    min_pass_rate: float = 0.0
    max_pass_rate: float = 0.0
    mean_cost_usd: float = 0.0
    total_cost_usd: float = 0.0
    @property
    def n_tasks(self) -> int:
        return self.reports[0].n_tasks if self.reports else 0
    @property
    def n_executions(self) -> int:
        return sum(r.n_executions for r in self.reports)
    @property
    def n_passed(self) -> int:
        return sum(r.n_passed for r in self.reports)
    @property
    def pass_rate(self) -> float:
        return self.mean_pass_rate
    def to_dict(self) -> dict:
        return {"suite": self.suite, "version": self.version, "model": self.model,
                "repeats": self.repeats, "n_tasks": self.n_tasks,
                "n_executions": self.n_executions, "n_passed": self.n_passed,
                "mean_pass_rate": self.mean_pass_rate,
                "stdev_pass_rate": self.stdev_pass_rate,
                "min_pass_rate": self.min_pass_rate, "max_pass_rate": self.max_pass_rate,
                "mean_cost_usd": self.mean_cost_usd, "total_cost_usd": self.total_cost_usd,
                "pass_rates": [r.pass_rate for r in self.reports]}
