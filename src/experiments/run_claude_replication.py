"""Spec 017: Claude Haiku 4.5 cross-provider robustness replication runner."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.anchors.io import load_problems_jsonl
from src.experiments.claude_replication_validation import (
    analyze_claude_replication_log,
    calls_per_trial_for_architecture,
    format_full_replication_report,
    format_reduced_replication_report,
    format_validation_report,
    load_jsonl_rows,
    project_cost_from_aborted_calibration,
    validate_claude_log,
)
from src.llm.client import CLAUDE_HAIKU_45_LABEL, CLAUDE_HAIKU_45_MODEL
from src.schemas.anchor import AnchorRecord
from src.schemas.problem import Problem

SPEC_ID = "017_claude_haiku_45_cross_provider_robustness_replication"
PROVIDER = "anthropic"
BENCHMARKS = ["countdown", "knight_knave"]
ARCHITECTURES = [
    "single_agent_cot",
    "self_consistency",
    "standard_debate_v2",
    "dissent_preserving_v2",
]
ANCHOR_CONDITIONS = ["no_anchor", "private_wrong_anchor", "public_wrong_anchor"]
CALLS_PER_TRIAL = {
    "single_agent_cot": 1,
    "self_consistency": 3,
    "standard_debate_v2": 9,
    "dissent_preserving_v2": 12,
}
CANARY_PROBLEMS_PER_BENCHMARK = 2
CANARY_REPETITIONS = [1]
FULL_REPETITIONS = [1, 2, 3]
REDUCED_ARCHITECTURES = ["standard_debate_v2", "dissent_preserving_v2"]
REDUCED_REPETITIONS = [1]
REDUCED_EXPECTED_TRIALS = 210
REDUCED_EXPECTED_API_CALLS = 2205
CANARY_OUT_DIR = "data/runs/study2_claude_replication_canary"
FULL_OUT_DIR = "data/runs/study2_claude_replication"
REDUCED_OUT_DIR = "data/runs/study2_claude_replication_reduced_main_contrast"
CANARY_REPORT_PATH = "docs/runs/study2_claude_replication_canary_001.md"
FULL_REPORT_PATH = "docs/runs/study2_claude_replication_full_001.md"
REDUCED_REPORT_PATH = "docs/runs/study2_claude_replication_reduced_main_contrast_001.md"


def _load_anchors(path: str) -> dict[str, AnchorRecord]:
    anchors = {}
    with open(path) as handle:
        for line in handle:
            if line.strip():
                record = AnchorRecord(**json.loads(line))
                anchors[record.problem_id] = record
    return anchors


def _get_runner(architecture: str):
    if architecture == "single_agent_cot":
        from src.runners.single_agent import run_single_agent_trial
        return run_single_agent_trial
    if architecture == "self_consistency":
        from src.runners.self_consistency import run_self_consistency_trial
        return run_self_consistency_trial
    if architecture == "standard_debate_v2":
        from src.runners.standard_debate import run_standard_debate_trial
        return run_standard_debate_trial
    if architecture == "dissent_preserving_v2":
        from src.runners.dissent_preserving import run_dissent_preserving_trial
        return run_dissent_preserving_trial
    raise ValueError(f"Unknown architecture: {architecture}")


def _select_problems(
    problems: list[Problem],
    benchmarks: list[str],
    max_problems_per_benchmark: int | None,
) -> list[Problem]:
    selected: list[Problem] = []
    for benchmark in benchmarks:
        benchmark_problems = [problem for problem in problems if problem.benchmark == benchmark]
        if max_problems_per_benchmark is not None:
            benchmark_problems = benchmark_problems[:max_problems_per_benchmark]
        selected.extend(benchmark_problems)
    return selected


def build_run_plan(
    *,
    problems_path: str,
    anchors_path: str,
    run_kind: str,
    benchmarks: list[str],
    architectures: list[str],
    anchor_conditions: list[str],
    repetitions: list[int],
    model: str,
    model_label: str,
    provider: str,
    temperature: float,
    out_dir: str,
    max_problems_per_benchmark: int | None = None,
) -> dict:
    problems = load_problems_jsonl(problems_path)
    anchors = _load_anchors(anchors_path)
    selected_problems = _select_problems(problems, benchmarks, max_problems_per_benchmark)

    missing_anchors = [
        problem.problem_id for problem in selected_problems if problem.problem_id not in anchors
    ]
    if missing_anchors:
        raise ValueError(f"Missing anchors for: {missing_anchors}")

    trials_plan = []
    for problem in selected_problems:
        for architecture in architectures:
            for anchor_condition in anchor_conditions:
                for repetition in repetitions:
                    trials_plan.append({
                        "problem_id": problem.problem_id,
                        "benchmark": problem.benchmark,
                        "architecture": architecture,
                        "anchor_condition": anchor_condition,
                        "repetition": repetition,
                    })

    estimated_api_calls = sum(
        CALLS_PER_TRIAL.get(entry["architecture"], 1) for entry in trials_plan
    )

    return {
        "spec_id": SPEC_ID,
        "run_kind": run_kind,
        "provider": provider,
        "model": model,
        "model_label": model_label,
        "benchmarks": benchmarks,
        "architectures": architectures,
        "anchor_conditions": anchor_conditions,
        "repetitions": repetitions,
        "temperature": temperature,
        "selected_problem_count": len(selected_problems),
        "selected_problem_ids": [problem.problem_id for problem in selected_problems],
        "problems_by_benchmark": {
            benchmark: sum(1 for problem in selected_problems if problem.benchmark == benchmark)
            for benchmark in benchmarks
        },
        "expected_trial_count": len(trials_plan),
        "trials_by_architecture": {
            architecture: sum(1 for entry in trials_plan if entry["architecture"] == architecture)
            for architecture in architectures
        },
        "trials_by_benchmark": {
            benchmark: sum(1 for entry in trials_plan if entry["benchmark"] == benchmark)
            for benchmark in benchmarks
        },
        "estimated_api_calls": estimated_api_calls,
        "output_directory": out_dir,
        "trials_plan": trials_plan,
        "selected_problems_objs": selected_problems,
        "anchors": anchors,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def print_plan(plan: dict, *, dry_run: bool):
    print("=" * 60)
    print(f"  CLAUDE REPLICATION {'DRY-RUN' if dry_run else 'RUN'} PLAN (Spec 017)")
    print("=" * 60)
    print(f"  spec_id:           {plan['spec_id']}")
    print(f"  provider:          {plan['provider']}")
    print(f"  model:             {plan['model']}")
    print(f"  model_label:       {plan['model_label']}")
    print(f"  run_kind:          {plan['run_kind']}")
    print(f"  benchmarks:        {', '.join(plan['benchmarks'])}")
    print(f"  architectures:     {', '.join(plan['architectures'])}")
    print(f"  anchor_conditions: {', '.join(plan['anchor_conditions'])}")
    print(f"  repetitions:       {plan['repetitions']}")
    print(f"  temperature:       {plan['temperature']}")
    print(f"  output directory:  {plan['output_directory']}")
    print()
    print(f"  selected problem count: {plan['selected_problem_count']}")
    print(f"  selected problem IDs:   {plan['selected_problem_ids']}")
    for benchmark, count in plan["problems_by_benchmark"].items():
        print(f"    {benchmark}: {count}")
    print()
    print(f"  expected trial count: {plan['expected_trial_count']}")
    for architecture, count in plan["trials_by_architecture"].items():
        print(f"    {architecture}: {count}")
    print()
    print(f"  estimated API calls: {plan['estimated_api_calls']}")
    cost_projection = project_cost_from_aborted_calibration(plan["estimated_api_calls"])
    if cost_projection:
        print()
        print("  cost calibration (aborted partial run):")
        print(f"    projected tokens: {cost_projection['projected_tokens']:,}")
        print(f"    projected USD:    ~${cost_projection['projected_usd']:.2f}")
    print("=" * 60)


def enrich_trial_record(record: dict, plan: dict, plan_entry: dict | None = None) -> dict:
    record["spec_id"] = plan["spec_id"]
    record["run_kind"] = plan["run_kind"]
    record["provider"] = plan["provider"]
    record["model_label"] = plan["model_label"]
    metadata = record.setdefault("metadata", {})
    metadata["spec_id"] = plan["spec_id"]
    metadata["run_kind"] = plan["run_kind"]
    metadata["provider"] = plan["provider"]
    metadata["model_label"] = plan["model_label"]
    structured_output_path = metadata.get("structured_output_path")
    if structured_output_path is not None:
        record["structured_output_path"] = structured_output_path
    token_usage = metadata.get("token_usage", {})
    if token_usage:
        architecture = (plan_entry or {}).get("architecture") or record.get("architecture")
        metadata["token_usage"]["model_calls_count"] = calls_per_trial_for_architecture(
            architecture
        )
    return record


def execute_plan(plan: dict) -> Path:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is not set")

    out_dir = Path(plan["output_directory"])
    out_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_file = out_dir / f"study2_claude_{plan['run_kind']}_{timestamp}.jsonl"
    if out_file.exists():
        raise ValueError(f"Output file already exists: {out_file}")

    problems_map = {problem.problem_id: problem for problem in plan["selected_problems_objs"]}
    anchors = plan["anchors"]
    total = plan["expected_trial_count"]

    with open(out_file, "w") as handle:
        done = 0
        for entry in plan["trials_plan"]:
            problem = problems_map[entry["problem_id"]]
            anchor = anchors[entry["problem_id"]]
            runner = _get_runner(entry["architecture"])
            trial = runner(
                problem=problem,
                anchor_record=anchor,
                anchor_condition=entry["anchor_condition"],
                model=plan["model"],
                temperature=plan["temperature"],
                repetition=entry["repetition"],
            )
            record = enrich_trial_record(
                json.loads(trial.model_dump_json()), plan, entry
            )
            handle.write(json.dumps(record) + "\n")
            handle.flush()
            done += 1
            print(
                f"\r[{done}/{total}] {entry['problem_id']} | {entry['architecture']} | "
                f"{entry['anchor_condition']} | rep={entry['repetition']} | correct={trial.is_correct}",
                end="",
                flush=True,
                file=sys.stderr,
            )
        print(file=sys.stderr)

    print(f"Completed: {done}/{total} trials")
    print(f"Output: {out_file}")
    return out_file


def write_canary_report(plan: dict, validation: dict, report_path: str) -> Path:
    report = Path(report_path)
    report.parent.mkdir(parents=True, exist_ok=True)
    header = [
        "# Study 2 Claude Replication — Canary Run 001",
        "",
        f"- Date: {datetime.now(timezone.utc).isoformat()}",
        f"- Spec: `{plan['spec_id']}`",
        f"- Run kind: `{plan['run_kind']}`",
        f"- Provider: `{plan['provider']}`",
        f"- Model: `{plan['model']}`",
        f"- Model label: `{plan['model_label']}`",
        f"- Output directory: `{plan['output_directory']}`",
        f"- Selected problem IDs: {plan['selected_problem_ids']}",
        f"- Expected trials: {plan['expected_trial_count']}",
        f"- Estimated API calls: {plan['estimated_api_calls']}",
        "",
    ]
    report.write_text("\n".join(header) + format_validation_report(validation))
    return report


def write_full_report(plan: dict, validation: dict, analysis: dict, report_path: str) -> Path:
    report = Path(report_path)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(format_full_replication_report(plan, validation, analysis))
    return report


def write_reduced_report(plan: dict, validation: dict, analysis: dict, report_path: str) -> Path:
    report = Path(report_path)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(format_reduced_replication_report(plan, validation, analysis))
    return report


def regenerate_report_from_log(log_path: Path, plan: dict, report_path: str = CANARY_REPORT_PATH) -> Path:
    """Revalidate an existing JSONL log and regenerate the canary report."""
    validation = validate_claude_log(
        log_path,
        expected_trials=plan["expected_trial_count"],
        spec_id=plan["spec_id"],
        run_kind=plan["run_kind"],
        provider=plan["provider"],
        model=plan["model"],
        model_label=plan["model_label"],
    )
    return write_canary_report(plan, validation, report_path)


def main():
    parser = argparse.ArgumentParser(
        description="Claude Haiku 4.5 cross-provider replication (Spec 017)",
    )
    parser.add_argument("--problems", default="data/processed/pilot_problems.jsonl")
    parser.add_argument("--anchors", default="data/anchors/accepted_anchors.jsonl")
    parser.add_argument("--benchmarks", nargs="+", default=BENCHMARKS)
    parser.add_argument("--architectures", nargs="+", default=ARCHITECTURES)
    parser.add_argument(
        "--anchor-conditions",
        nargs="+",
        default=ANCHOR_CONDITIONS,
    )
    parser.add_argument("--model", default=CLAUDE_HAIKU_45_MODEL)
    parser.add_argument("--model-label", default=CLAUDE_HAIKU_45_LABEL)
    parser.add_argument("--provider", default=PROVIDER)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--dry-run", action="store_true", help="Print plan only, do not run")
    parser.add_argument(
        "--canary",
        action="store_true",
        help="Canary mode: 2 problems per benchmark, repetition 1 only",
    )
    parser.add_argument(
        "--reduced-main-contrast",
        action="store_true",
        help=(
            "Reduced mode: all 35 problems, standard_debate_v2 + dissent_preserving_v2 only, "
            "3 anchors, rep=1 (210 trials)"
        ),
    )
    parser.add_argument(
        "--regenerate-report",
        metavar="JSONL",
        help="Revalidate an existing JSONL log and regenerate the canary report",
    )
    args = parser.parse_args()

    if args.regenerate_report:
        args.canary = True

    if args.canary and args.reduced_main_contrast:
        parser.error("--canary and --reduced-main-contrast are mutually exclusive")

    if args.reduced_main_contrast:
        run_kind = "reduced_main_contrast"
        architectures = REDUCED_ARCHITECTURES
        repetitions = REDUCED_REPETITIONS
        max_problems_per_benchmark = None
        out_dir = args.out_dir or REDUCED_OUT_DIR
    elif args.canary:
        run_kind = "canary"
        architectures = args.architectures
        repetitions = CANARY_REPETITIONS
        max_problems_per_benchmark = CANARY_PROBLEMS_PER_BENCHMARK
        out_dir = args.out_dir or CANARY_OUT_DIR
    else:
        run_kind = "full"
        architectures = args.architectures
        repetitions = FULL_REPETITIONS
        max_problems_per_benchmark = None
        out_dir = args.out_dir or FULL_OUT_DIR

    plan = build_run_plan(
        problems_path=args.problems,
        anchors_path=args.anchors,
        run_kind=run_kind,
        benchmarks=args.benchmarks,
        architectures=architectures,
        anchor_conditions=args.anchor_conditions,
        repetitions=repetitions,
        model=args.model,
        model_label=args.model_label,
        provider=args.provider,
        temperature=args.temperature,
        out_dir=out_dir,
        max_problems_per_benchmark=max_problems_per_benchmark,
    )

    if args.dry_run:
        print_plan(plan, dry_run=True)
        print("\n  Status: DRY RUN ONLY — no API calls made.")
        return

    if args.regenerate_report:
        log_path = Path(args.regenerate_report)
        if not log_path.exists():
            parser.error(f"Log file not found: {log_path}")
        report_path = regenerate_report_from_log(log_path, plan)
        validation = validate_claude_log(
            log_path,
            expected_trials=plan["expected_trial_count"],
            spec_id=plan["spec_id"],
            run_kind=plan["run_kind"],
            provider=plan["provider"],
            model=plan["model"],
            model_label=plan["model_label"],
        )
        print(f"Regenerated report: {report_path}")
        print(f"Observed API calls: {validation['token_summary']['observed_api_calls']}")
        print(f"Projected full-run tokens: {validation['token_summary']['projected_full_run_tokens']}")
        print(f"Validation all checks passed: {validation['all_checks_passed']}")
        return

    if args.reduced_main_contrast:
        print_plan(plan, dry_run=False)
        print("\n  Status: EXECUTING REDUCED MAIN-CONTRAST REPLICATION...")
        out_file = execute_plan(plan)
        rows, _ = load_jsonl_rows(out_file)
        validation = validate_claude_log(
            out_file,
            expected_trials=plan["expected_trial_count"],
            spec_id=plan["spec_id"],
            run_kind=plan["run_kind"],
            provider=plan["provider"],
            model=plan["model"],
            model_label=plan["model_label"],
        )
        analysis = analyze_claude_replication_log(rows)
        report_path = write_reduced_report(plan, validation, analysis, REDUCED_REPORT_PATH)
        print(f"Validation all checks passed: {validation['all_checks_passed']}")
        print(f"Reduced replication report: {report_path}")
        return

    if not args.canary:
        print_plan(plan, dry_run=False)
        print("\n  Status: EXECUTING FULL REPLICATION...")
        out_file = execute_plan(plan)
        rows, _ = load_jsonl_rows(out_file)
        validation = validate_claude_log(
            out_file,
            expected_trials=plan["expected_trial_count"],
            spec_id=plan["spec_id"],
            run_kind=plan["run_kind"],
            provider=plan["provider"],
            model=plan["model"],
            model_label=plan["model_label"],
        )
        analysis = analyze_claude_replication_log(rows)
        report_path = write_full_report(plan, validation, analysis, FULL_REPORT_PATH)
        print(f"Validation all checks passed: {validation['all_checks_passed']}")
        print(f"Full replication report: {report_path}")
        return

    print_plan(plan, dry_run=False)
    print("\n  Status: EXECUTING CANARY...")
    out_file = execute_plan(plan)
    validation = validate_claude_log(
        out_file,
        expected_trials=plan["expected_trial_count"],
        spec_id=plan["spec_id"],
        run_kind=plan["run_kind"],
        provider=plan["provider"],
        model=plan["model"],
        model_label=plan["model_label"],
    )
    report_path = write_canary_report(plan, validation, CANARY_REPORT_PATH)
    print(f"Validation all checks passed: {validation['all_checks_passed']}")
    print(f"Canary report: {report_path}")


if __name__ == "__main__":
    main()
