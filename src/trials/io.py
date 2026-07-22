import json
from pathlib import Path

from src.schemas.trial import TrialRecord


def write_trials_jsonl(path: str, trials: list[TrialRecord]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for trial in trials:
            f.write(trial.model_dump_json() + "\n")


def load_trials_jsonl(path: str) -> list[TrialRecord]:
    trials = []
    with open(path) as f:
        for line in f:
            if line.strip():
                trials.append(TrialRecord(**json.loads(line)))
    return trials
