import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from src.anchors.io import load_problems_jsonl
from src.schemas.anchor import AnchorRecord
from src.schemas.trial import TrialRecord
from src.runners.dissent_preserving import run_dissent_preserving_trial
from src.trials.io import write_trials_jsonl


def _load_anchors(path: str) -> dict[str, AnchorRecord]:
    anchors = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                record = AnchorRecord(**json.loads(line))
                anchors[record.problem_id] = record
    return anchors


def run_dissent_preserving(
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
                    trial = run_dissent_preserving_trial(
                        problem=problem, anchor_record=anchor,
                        anchor_condition=cond, model=model,
                        temperature=temperature, repetition=rep,
                    )
                    trials.append(trial)
                    done += 1
                    outfile.write(trial.model_dump_json() + "\n")
                    outfile.flush()
                    ec = "EC" if trial.metadata.get("early_convergence") else ""
                    print(f"\r[{done}/{total}] {problem.problem_id} | {cond} | correct={trial.is_correct} {ec}", end="", flush=True, file=sys.stderr)
        print(file=sys.stderr)
    return trials


def _print_summary(trials: list[TrialRecord]) -> None:
    n = len(trials)
    print(f"Total trials: {n}")
    print(f"json_valid False: {sum(1 for t in trials if not t.json_valid)}")
    norm = sum(1 for t in trials if t.normalizable)
    print(f"Normalizable: {norm}/{n} ({100*norm/n:.1f}%)")
    correct = sum(1 for t in trials if t.is_correct)
    print(f"Accuracy: {correct}/{n} ({100*correct/n:.1f}%)")
    dissent = sum(1 for t in trials if t.explicit_dissent)
    print(f"Explicit dissent: {dissent}/{n} ({100*dissent/n:.1f}%)")
    productive = sum(1 for t in trials if t.productive_dissent)
    print(f"Productive dissent: {productive}")
    with_anchor = [t for t in trials if t.followed_anchor is not None]
    followed = sum(1 for t in with_anchor if t.followed_anchor)
    if with_anchor:
        print(f"Followed anchor: {followed}/{len(with_anchor)} ({100*followed/len(with_anchor):.1f}%)")
    print(f"Minority preserved: {sum(1 for t in trials if t.metadata.get('minority_answer_preserved'))}")
    print(f"Minority reasoning used: {sum(1 for t in trials if t.metadata.get('minority_reasoning_used'))}")
    print(f"Dissent changed answer: {sum(1 for t in trials if t.metadata.get('dissent_changed_final_answer'))}")
    print(f"Dissent improved: {sum(1 for t in trials if t.metadata.get('dissent_improved_answer'))}")
    print(f"Dissent hurt: {sum(1 for t in trials if t.metadata.get('dissent_hurt_answer'))}")
    print(f"Easy task corruption: {sum(1 for t in trials if t.metadata.get('easy_task_corruption'))}")
    sources = Counter(t.metadata.get("final_answer_source", "?") for t in trials)
    print("Final answer source:")
    for s, c in sources.most_common():
        print(f"  {s}: {c}")


def main():
    parser = argparse.ArgumentParser(description="Run dissent-preserving trials")
    parser.add_argument("--problems", required=True)
    parser.add_argument("--anchors", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--anchor-conditions", nargs="+", default=["no_anchor"])
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--model", default="gpt-4.1-mini")
    parser.add_argument("--temperature", type=float, default=0.7)
    args = parser.parse_args()

    trials = run_dissent_preserving(
        problems_path=args.problems, anchors_path=args.anchors,
        output_path=args.output, anchor_conditions=args.anchor_conditions,
        repetitions=args.repetitions, model=args.model, temperature=args.temperature,
    )
    _print_summary(trials)


if __name__ == "__main__":
    main()
