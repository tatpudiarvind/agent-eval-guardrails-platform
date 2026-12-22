import json
from .models import Assertion, Suite, Task

def load_suite(path: str) -> Suite:
    with open(path) as f:
        data = json.load(f)
    tasks = [Task(id=t["id"], prompt=t["prompt"],
                  assertions=[Assertion(**a) for a in t.get("assertions", [])],
                  tags=t.get("tags", [])) for t in data["tasks"]]
    return Suite(name=data["name"], version=str(data.get("version", "1")), tasks=tasks)
