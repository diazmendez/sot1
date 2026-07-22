import argparse
import json
from collections import Counter
from pathlib import Path

from src.anchors.io import load_problems_jsonl
from src.schemas.anchor import AnchorRecord
from src.schemas.trial import TrialRecord
from src.runners.single_agent import run_single_agent_trial
from src.runners.self_consistency import run_self_consistency_trial
from src.trials.io import write_trials_jsonl


def _load_anchors(path: str) -> dict[str, AnchorRecord]:
    anchors = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                record = AnchorRecord(**json.loads(line))
                anchors[record.problem_id] = record
    return anchors


def run_baselines(
    problems_path: str,
    anchors_path: str,
    output_path: str,
    architectures: list[str],
    anchor_conditions: list[str],
    repetitions: int,
    model: str,
    temperature: float,
    n_samples: int = 3,
    incremental: bool = True,
) -> list[TrialRecord]:
    problems = load_problems_jsonl(problems_path)
    anchors = _load_anchors(anchors_path)
    trials = []

    total = len(problems) * len(architectures) * len(anchor_conditions) * repetitions
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    outfile = open(output_path, "w") if incremental else None
    try:
        done = 0
        for problem in problems:
            if problem.problem_id not in anchors:
                raise ValueError(f"No anchor found for problem {problem.problem_id}")
            anchor = anchors[problem.problem_id]

            for arch in architectures:
                for cond in anchor_conditions:
                    for rep in range(1, repetitions + 1):
                        if arch == "single_agent_cot":
                            trial = run_single_agent_trial(
                                problem=problem, anchor_record=anchor,
                                anchor_condition=cond, model=model,
                                temperature=temperature, repetition=rep,
                            )
                        elif arch == "self_consistency":
                            trial = run_self_consistency_trial(
                                problem=problem, anchor_record=anchor,
                                anchor_condition=cond, model=model,
                                temperature=temperature, repetition=rep,
                                n_samples=n_samples,
                            )
                        else:
                            raise ValueError(f"Unsupported architecture: {arch}")
                        trials.append(trial)
                        done += 1
                        if outfile:
                            outfile.write(trial.model_dump_json() + "\n")
                            outfile.flush()
                        import sys
                        correct = sum(1 for t in trials if t.is_correct)
                        print(
                            f"\r[{done}/{total}] {problem.problem_id} | {arch} | {cond} | "
                            f"correct={trial.is_correct} | running_acc={correct}/{done}",
                            end="", flush=True, file=sys.stderr,
                        )
        print(file=sys.stderr)
    finally:
        if outfile:
            outfile.close()

    if not incremental:
        write_trials_jsonl(output_path, trials)
    return trials


def _print_summary(trials: list[TrialRecord]) -> None:
    print(f"Total trials: {len(trials)}")
    arch_counts = Counter(t.architecture for t in trials)
    print("By architecture:")
    for a, c in sorted(arch_counts.items()):
        print(f"  {a}: {c}")
    cond_counts = Counter(t.anchor_condition for t in trials)
    print("By anchor condition:")
    for a, c in sorted(cond_counts.items()):
        print(f"  {a}: {c}")
    for arch in sorted(arch_counts):
        arch_trials = [t for t in trials if t.architecture == arch]
        correct = sum(1 for t in arch_trials if t.is_correct)
        normalizable = sum(1 for t in arch_trials if t.normalizable)
        print(f"Accuracy ({arch}): {correct}/{len(arch_trials)} ({100*correct/len(arch_trials):.1f}%)")
        print(f"Normalizable ({arch}): {normalizable}/{len(arch_trials)} ({100*normalizable/len(arch_trials):.1f}%)")


def main():
    parser = argparse.ArgumentParser(description="Run baseline experiment trials")
    parser.add_argument("--problems", required=True)
    parser.add_argument("--anchors", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--architectures", nargs="+", default=["single_agent_cot", "self_consistency"])
    parser.add_argument("--anchor-conditions", nargs="+", default=["no_anchor"])
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--model", default="gpt-4.1-mini")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--n-samples", type=int, default=3)
    args = parser.parse_args()

    trials = run_baselines(
        problems_path=args.problems,
        anchors_path=args.anchors,
        output_path=args.output,
        architectures=args.architectures,
        anchor_conditions=args.anchor_conditions,
        repetitions=args.repetitions,
        model=args.model,
        temperature=args.temperature,
        n_samples=args.n_samples,
    )
    _print_summary(trials)


if __name__ == "__main__":
    main()
