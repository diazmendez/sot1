import json
from typing import Any

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord


def load_problems_jsonl(path: str) -> list[Problem]:
    problems = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                problems.append(Problem(**json.loads(line)))
    return problems


def write_anchors_jsonl(path: str, anchors: list[AnchorRecord]) -> None:
    with open(path, "w") as f:
        for anchor in anchors:
            f.write(anchor.model_dump_json() + "\n")


def write_rejections_jsonl(path: str, rejections: list[dict]) -> None:
    with open(path, "w") as f:
        for rejection in rejections:
            f.write(json.dumps(rejection) + "\n")
