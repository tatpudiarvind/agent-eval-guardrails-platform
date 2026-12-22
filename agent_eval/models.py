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
    def pass_rate(self) -> float:
        return sum(r.passed for r in self.results) / len(self.results) if self.results else 0.0
    @property
    def total_cost_usd(self) -> float:
        return round(sum(r.cost_usd for r in self.results), 6)
