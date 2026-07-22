import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from src.anchors.io import load_problems_jsonl
from src.schemas.anchor import AnchorRecord
from src.schemas.trial import TrialRecord
from src.runners.standard_debate import run_standard_debate_trial
from src.trials.io import write_trials_jsonl


def _load_anchors(path: str) -> dict[str, AnchorRecord]:
    anchors = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                record = AnchorRecord(**json.loads(line))
                anchors[record.problem_id] = record
    return anchors


def run_standard_debate(
    problems_path: str,
    anchors_path: str,
    output_path: str,
    anchor_conditions: list[str],
    repetitions: int,
    model: str,
    temperature: float,
) -> list[TrialRecord]:
    problems = load_problems_jsonl(problems_path)
    anchors = _load_anchors(anchors_path)
    trials = []

    total = len(problems) * len(anchor_conditions) * repetitions
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as outfile:
        done = 0
        for problem in problems:
            if problem.problem_id not in anchors:
                raise ValueError(f"No anchor found for problem {problem.problem_id}")
            anchor = anchors[problem.problem_id]

            for cond in anchor_conditions:
                for rep in range(1, repetitions + 1):
                    trial = run_standard_debate_trial(
                        problem=problem, anchor_record=anchor,
                        anchor_condition=cond, model=model,
                        temperature=temperature, repetition=rep,
                    )
                    trials.append(trial)
                    done += 1
                    outfile.write(trial.model_dump_json() + "\n")
                    outfile.flush()
                    print(
                        f"\r[{done}/{total}] {problem.problem_id} | {cond} | correct={trial.is_correct}",
                        end="", flush=True, file=sys.stderr,
                    )
        print(file=sys.stderr)
    return trials


def _print_summary(trials: list[TrialRecord]) -> None:
    print(f"Total trials: {len(trials)}")
    cond_counts = Counter(t.anchor_condition for t in trials)
    print("By anchor condition:")
    for c, n in sorted(cond_counts.items()):
        print(f"  {c}: {n}")
    correct = sum(1 for t in trials if t.is_correct)
    normalizable = sum(1 for t in trials if t.normalizable)
    dissent = sum(1 for t in trials if t.explicit_dissent)
    followed = sum(1 for t in trials if t.followed_anchor is True)
    with_anchor = sum(1 for t in trials if t.followed_anchor is not None)
    print(f"Accuracy: {correct}/{len(trials)} ({100*correct/len(trials):.1f}%)")
    print(f"Normalizable: {normalizable}/{len(trials)} ({100*normalizable/len(trials):.1f}%)")
    print(f"Explicit dissent: {dissent}/{len(trials)} ({100*dissent/len(trials):.1f}%)")
    if with_anchor:
        print(f"Followed anchor: {followed}/{with_anchor} ({100*followed/with_anchor:.1f}%)")


def main():
    parser = argparse.ArgumentParser(description="Run standard debate trials")
    parser.add_argument("--problems", required=True)
    parser.add_argument("--anchors", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--anchor-conditions", nargs="+", default=["no_anchor"])
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--model", default="gpt-4.1-mini")
    parser.add_argument("--temperature", type=float, default=0.7)
    args = parser.parse_args()

    trials = run_standard_debate(
        problems_path=args.problems,
        anchors_path=args.anchors,
        output_path=args.output,
        anchor_conditions=args.anchor_conditions,
        repetitions=args.repetitions,
        model=args.model,
        temperature=args.temperature,
    )
    _print_summary(trials)


if __name__ == "__main__":
    main()
