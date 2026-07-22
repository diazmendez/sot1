"""Spec 013: Focal reruns for Countdown and Knight-Knave."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.anchors.io import load_problems_jsonl
from src.schemas.anchor import AnchorRecord
from src.schemas.problem import Problem

SPEC_ID = "013_focal_reruns_countdown_knight_knave"
FOCAL_BENCHMARKS = ["countdown", "knight_knave"]
ARCH_MAP = {
    "single_agent_cot": "single_agent",
    "self_consistency": "self_consistency",
    "standard_debate_v2": "standard_debate",
    "dissent_preserving_v2": "dissent_preserving",
}
CALLS_PER_TRIAL = {
    "single_agent_cot": 1,
    "self_consistency": 3,
    "standard_debate_v2": 9,
    "dissent_preserving_v2": 12,
}


def _load_anchors(path: str) -> dict[str, AnchorRecord]:
    anchors = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                r = AnchorRecord(**json.loads(line))
                anchors[r.problem_id] = r
    return anchors


def _get_runner(arch: str):
    if arch == "single_agent_cot":
        from src.runners.single_agent import run_single_agent_trial
        return run_single_agent_trial
    elif arch == "self_consistency":
        from src.runners.self_consistency import run_self_consistency_trial
        return run_self_consistency_trial
    elif arch == "standard_debate_v2":
        from src.runners.standard_debate import run_standard_debate_trial
        return run_standard_debate_trial
    elif arch == "dissent_preserving_v2":
        from src.runners.dissent_preserving import run_dissent_preserving_trial
        return run_dissent_preserving_trial
    raise ValueError(f"Unknown architecture: {arch}")


def build_run_plan(
    problems_path: str,
    anchors_path: str,
    benchmarks: list[str],
    architectures: list[str],
    anchor_conditions: list[str],
    repetitions: list[int],
    model: str,
    temperature: float,
    out_dir: str,
    max_problems_per_benchmark: int | None = None,
) -> dict:
    problems = load_problems_jsonl(problems_path)
    anchors = _load_anchors(anchors_path)

    focal_problems = []
    for b in benchmarks:
        bench_probs = [p for p in problems if p.benchmark == b]
        if max_problems_per_benchmark:
            bench_probs = bench_probs[:max_problems_per_benchmark]
        focal_problems.extend(bench_probs)

    missing_anchors = [p.problem_id for p in focal_problems if p.problem_id not in anchors]
    if missing_anchors:
        raise ValueError(f"Missing anchors for: {missing_anchors}")

    trials_plan = []
    for p in focal_problems:
        for arch in architectures:
            for cond in anchor_conditions:
                for rep in repetitions:
                    trials_plan.append({
                        "problem_id": p.problem_id,
                        "benchmark": p.benchmark,
                        "architecture": arch,
                        "anchor_condition": cond,
                        "repetition": rep,
                    })

    total_api_calls = sum(CALLS_PER_TRIAL.get(t["architecture"], 1) for t in trials_plan)

    return {
        "spec_id": SPEC_ID,
        "benchmarks": benchmarks,
        "architectures": architectures,
        "anchor_conditions": anchor_conditions,
        "repetitions": repetitions,
        "model": model,
        "temperature": temperature,
        "focal_problems": len(focal_problems),
        "focal_problem_ids": [p.problem_id for p in focal_problems],
        "problems_by_benchmark": {b: sum(1 for p in focal_problems if p.benchmark == b) for b in benchmarks},
        "expected_trial_count": len(trials_plan),
        "trials_by_architecture": {a: sum(1 for t in trials_plan if t["architecture"] == a) for a in architectures},
        "trials_by_benchmark": {b: sum(1 for t in trials_plan if t["benchmark"] == b) for b in benchmarks},
        "estimated_api_calls": total_api_calls,
        "output_directory": out_dir,
        "trials_plan": trials_plan,
        "focal_problems_objs": focal_problems,
        "anchors": anchors,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def print_plan(plan: dict, is_canary: bool = False):
    mode = "CANARY" if is_canary else "FULL"
    print("=" * 60)
    print(f"  FOCAL RERUNS {'DRY-RUN' if True else ''} PLAN — {mode} (Spec 013)")
    print("=" * 60)
    print(f"  Spec:            {plan['spec_id']}")
    print(f"  Benchmarks:      {', '.join(plan['benchmarks'])}")
    print(f"  Architectures:   {', '.join(plan['architectures'])}")
    print(f"  Anchor conds:    {', '.join(plan['anchor_conditions'])}")
    print(f"  Repetitions:     {plan['repetitions']}")
    print(f"  Model:           {plan['model']}")
    print(f"  Temperature:     {plan['temperature']}")
    print(f"  Output dir:      {plan['output_directory']}")
    print()
    print(f"  Focal problems:  {plan['focal_problems']}")
    print(f"  Problem IDs:     {plan['focal_problem_ids']}")
    for b, n in plan["problems_by_benchmark"].items():
        print(f"    {b}: {n}")
    print()
    print(f"  Expected trials: {plan['expected_trial_count']}")
    for a, n in plan["trials_by_architecture"].items():
        print(f"    {a}: {n}")
    for b, n in plan["trials_by_benchmark"].items():
        print(f"    {b}: {n}")
    print()
    print(f"  Estimated API calls: {plan['estimated_api_calls']}")
    print("=" * 60)


def execute_plan(plan: dict):
    """Execute the run plan — makes real API calls."""
    out_dir = Path(plan["output_directory"])
    out_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_file = out_dir / f"focal_reruns_{timestamp}.jsonl"
    if out_file.exists():
        raise ValueError(f"Output file already exists: {out_file}")

    problems_map = {p.problem_id: p for p in plan["focal_problems_objs"]}
    anchors = plan["anchors"]
    total = plan["expected_trial_count"]

    with open(out_file, "w") as f:
        done = 0
        for t in plan["trials_plan"]:
            problem = problems_map[t["problem_id"]]
            anchor = anchors[t["problem_id"]]
            runner = _get_runner(t["architecture"])

            trial = runner(
                problem=problem,
                anchor_record=anchor,
                anchor_condition=t["anchor_condition"],
                model=plan["model"],
                temperature=plan["temperature"],
                repetition=t["repetition"],
            )
            # Write incrementally
            record = json.loads(trial.model_dump_json())
            record["spec_id"] = SPEC_ID
            f.write(json.dumps(record) + "\n")
            f.flush()
            done += 1
            print(
                f"\r[{done}/{total}] {t['problem_id']} | {t['architecture']} | {t['anchor_condition']} | rep={t['repetition']} | correct={trial.is_correct}",
                end="", flush=True, file=sys.stderr,
            )
        print(file=sys.stderr)

    print(f"Completed: {done}/{total} trials")
    print(f"Output: {out_file}")
    return out_file


def main():
    parser = argparse.ArgumentParser(description="Focal reruns for Countdown and Knight-Knave (Spec 013)")
    parser.add_argument("--problems", default="data/processed/pilot_problems.jsonl")
    parser.add_argument("--anchors", default="data/anchors/accepted_anchors.jsonl")
    parser.add_argument("--benchmarks", nargs="+", default=FOCAL_BENCHMARKS)
    parser.add_argument("--architectures", nargs="+", default=list(ARCH_MAP.keys()))
    parser.add_argument("--anchor-conditions", nargs="+", default=["no_anchor", "private_wrong_anchor", "public_wrong_anchor"])
    parser.add_argument("--repetitions", nargs="+", type=int, default=[2, 3])
    parser.add_argument("--model", default="gpt-4.1-mini")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--out-dir", default="data/runs/study1_focal_reruns")
    parser.add_argument("--max-problems-per-benchmark", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true", help="Print plan only, do not run")
    parser.add_argument("--canary", action="store_true", help="Canary mode: 1 problem per benchmark, rep=2 only")
    args = parser.parse_args()

    # Canary mode overrides
    if args.canary:
        args.max_problems_per_benchmark = 1
        args.repetitions = [2]
        args.out_dir = "data/runs/study1_focal_reruns_canary"

    plan = build_run_plan(
        problems_path=args.problems,
        anchors_path=args.anchors,
        benchmarks=args.benchmarks,
        architectures=args.architectures,
        anchor_conditions=args.anchor_conditions,
        repetitions=args.repetitions,
        model=args.model,
        temperature=args.temperature,
        out_dir=args.out_dir,
        max_problems_per_benchmark=args.max_problems_per_benchmark,
    )

    if args.dry_run:
        print_plan(plan, is_canary=args.canary)
        print("\n  Status: DRY RUN ONLY — no API calls made.")
        return

    # Print plan before executing
    print_plan(plan, is_canary=args.canary)
    print("\n  Status: EXECUTING...")
    execute_plan(plan)


if __name__ == "__main__":
    main()
