"""Build an auditable Study 1 problem catalog for benchmark-heterogeneity analysis."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from src.benchmarks.build_pilot_dataset import EXPECTED_TOTAL
from src.schemas.problem import Problem

DEFAULT_PROBLEMS_PATH = Path("data/processed/pilot_problems.jsonl")
DEFAULT_ORIGINAL_MASTER = Path("results/post_rerun/_build/original/master_trials.csv")
DEFAULT_CSV_OUT = Path("data/analysis/study1_problem_catalog.csv")
DEFAULT_MD_OUT = Path("docs/analysis/study1_problem_catalog.md")

FOCAL_BENCHMARKS = {"countdown", "knight_knave"}
ARCH_SINGLE = "single_agent_cot"
ARCH_STANDARD = "standard_debate_v2"
ARCH_DISSENT = "dissent_preserving_v2"
ANCHOR_NO = "no_anchor"
REPETITION_ORIGINAL = 1

BENCHMARK_SOURCES = {
    "countdown": "verified Countdown generator (src/benchmarks/countdown_loader.py)",
    "knight_knave": "deterministic Knight-Knave generator (src/benchmarks/knight_knave_loader.py)",
    "bbh_logical_deduction": "BIG-Bench Hard logical deduction subset (src/benchmarks/bbh_loader.py)",
    "bbh_web_of_lies": "BIG-Bench Hard web of lies subset (src/benchmarks/bbh_loader.py)",
}

BENCHMARK_LABELS = {
    "countdown": "Countdown",
    "knight_knave": "Knight-Knave",
    "bbh_logical_deduction": "BBH Logical Deduction",
    "bbh_web_of_lies": "BBH Web of Lies",
}

STUDY1_LOG_PATHS = [
    Path("data/trials/baseline_pilot_trials.jsonl"),
    Path("data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl"),
    Path("data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl"),
]


@dataclass(frozen=True)
class CatalogValidation:
    ok: bool
    checks: list[str]
    warnings: list[str]


def load_problems(problems_path: Path) -> list[Problem]:
    problems: list[Problem] = []
    with open(problems_path) as f:
        for line in f:
            if line.strip():
                problems.append(Problem(**json.loads(line)))
    return problems


def _serialize_gold(ground_truth: Any) -> str:
    return json.dumps(ground_truth, sort_keys=True, ensure_ascii=False)


def _trial_accuracy(trials: pd.DataFrame, problem_id: str, architecture: str) -> float | None:
    rows = trials[
        (trials["problem_id"] == problem_id)
        & (trials["architecture"] == architecture)
        & (trials["anchor_condition"] == ANCHOR_NO)
        & (trials["repetition"] == REPETITION_ORIGINAL)
        & (trials["valid_trial"] == True)  # noqa: E712
    ]
    if rows.empty:
        return None
    if len(rows) != 1:
        raise ValueError(
            f"Expected one no_anchor rep={REPETITION_ORIGINAL} trial for "
            f"{problem_id}/{architecture}, found {len(rows)}"
        )
    return float(rows.iloc[0]["is_correct"])


def assign_difficulty_band(
    *,
    benchmark: str,
    single_acc: float | None,
    standard_acc: float | None,
) -> tuple[str, str]:
    notes: list[str] = []
    if single_acc is None:
        return "unknown", "missing single_agent_cot no_anchor trial"

    if single_acc >= 1.0:
        if benchmark.startswith("bbh_"):
            return "ceiling", "single-agent correct on near-ceiling BBH subset"
        return "easy", "single-agent correct without deliberation"

    if standard_acc is None:
        notes.append("missing standard_debate_v2 trial")
        return "unknown", "; ".join(notes)

    if standard_acc >= 1.0:
        return "hard", "single-agent incorrect but standard debate correct (discriminative uplift)"

    if standard_acc <= 0.0:
        return "near-floor", "single-agent and standard debate both incorrect on rep=1"

    return "intermediate", "single-agent incorrect; standard debate partially correct (unexpected for rep=1)"


def build_problem_catalog(
    problems: list[Problem],
    original_trials: pd.DataFrame,
) -> pd.DataFrame:
    trials = original_trials.copy()
    required_cols = {"problem_id", "architecture", "anchor_condition", "repetition", "is_correct", "valid_trial"}
    missing = required_cols - set(trials.columns)
    if missing:
        raise ValueError(f"master_trials missing columns: {sorted(missing)}")

    rows: list[dict[str, Any]] = []
    for problem in problems:
        sa = _trial_accuracy(trials, problem.problem_id, ARCH_SINGLE)
        sd = _trial_accuracy(trials, problem.problem_id, ARCH_STANDARD)
        dp = _trial_accuracy(trials, problem.problem_id, ARCH_DISSENT)
        band, band_note = assign_difficulty_band(
            benchmark=problem.benchmark,
            single_acc=sa,
            standard_acc=sd,
        )

        notes: list[str] = []
        if band_note and band != "unknown":
            notes.append(band_note)
        if problem.benchmark in FOCAL_BENCHMARKS:
            notes.append("focal reruns add repetitions 2-3 in expanded Study 1 view")
        if any(v is None for v in (sa, sd, dp)):
            missing_arch = [
                name
                for name, val in (
                    (ARCH_SINGLE, sa),
                    (ARCH_STANDARD, sd),
                    (ARCH_DISSENT, dp),
                )
                if val is None
            ]
            notes.append(f"missing no_anchor accuracy for: {', '.join(missing_arch)}")

        row = {
            "problem_id": problem.problem_id,
            "benchmark": problem.benchmark,
            "benchmark_label": BENCHMARK_LABELS.get(problem.benchmark, problem.benchmark),
            "source_dataset": BENCHMARK_SOURCES.get(problem.benchmark, "unknown"),
            "problem_text": problem.prompt,
            "gold_answer": _serialize_gold(problem.ground_truth),
            "in_original_study1": True,
            "in_expanded_study1": True,
            "in_spec017_claude_reduced": problem.benchmark in FOCAL_BENCHMARKS,
            "single_agent_cot_no_anchor_accuracy": sa,
            "standard_debate_v2_no_anchor_accuracy": sd,
            "dissent_preserving_v2_no_anchor_accuracy": dp,
            "standard_minus_single_agent_cot": (sd - sa) if sa is not None and sd is not None else None,
            "dissent_preserving_minus_standard_debate": (dp - sd) if dp is not None and sd is not None else None,
            "difficulty_band": band,
            "notes": "; ".join(notes) if notes else "",
        }
        rows.append(row)

    catalog = pd.DataFrame(rows)
    return catalog.sort_values(["benchmark", "problem_id"]).reset_index(drop=True)


def summarize_by_benchmark(catalog: pd.DataFrame) -> pd.DataFrame:
    def _mean(series: pd.Series) -> float:
        return float(series.dropna().mean()) if series.notna().any() else float("nan")

    rows: list[dict[str, Any]] = []
    for benchmark, group in catalog.groupby("benchmark", sort=True):
        rows.append(
            {
                "benchmark": benchmark,
                "benchmark_label": group["benchmark_label"].iloc[0],
                "n_problems": len(group),
                "mean_single_agent_cot_no_anchor_accuracy": _mean(group["single_agent_cot_no_anchor_accuracy"]),
                "mean_standard_debate_v2_no_anchor_accuracy": _mean(group["standard_debate_v2_no_anchor_accuracy"]),
                "mean_dissent_preserving_v2_no_anchor_accuracy": _mean(
                    group["dissent_preserving_v2_no_anchor_accuracy"]
                ),
                "mean_standard_minus_single_agent_cot": _mean(group["standard_minus_single_agent_cot"]),
                "mean_dissent_preserving_minus_standard_debate": _mean(
                    group["dissent_preserving_minus_standard_debate"]
                ),
                "ceiling_rate": float((group["difficulty_band"] == "ceiling").mean()),
            }
        )
    return pd.DataFrame(rows)


def validate_catalog(
    catalog: pd.DataFrame,
    problems: list[Problem],
    *,
    problems_path: Path,
    log_paths: list[Path],
) -> CatalogValidation:
    checks: list[str] = []
    warnings: list[str] = []

    if catalog["problem_id"].is_unique:
        checks.append("problem_id values are unique")
    else:
        warnings.append("duplicate problem_id values detected")

    if catalog["benchmark"].notna().all() and (catalog["benchmark"].astype(str).str.strip() != "").all():
        checks.append("every row has a benchmark label")
    else:
        warnings.append("missing benchmark labels")

    if catalog["gold_answer"].notna().all() and (catalog["gold_answer"].astype(str).str.strip() != "").all():
        checks.append("every row has a serialized gold answer")
    else:
        warnings.append("missing gold answers")

    if len(catalog) == len(problems) == EXPECTED_TOTAL:
        checks.append(f"catalog row count matches pilot definition count ({EXPECTED_TOTAL})")
    else:
        warnings.append(
            f"catalog rows={len(catalog)} problems={len(problems)} expected={EXPECTED_TOTAL}"
        )

    expected_ids = {p.problem_id for p in problems}
    catalog_ids = set(catalog["problem_id"])
    if expected_ids == catalog_ids:
        checks.append("catalog problem_id set matches pilot_problems.jsonl")
    else:
        warnings.append("catalog problem_id set differs from pilot_problems.jsonl")

    dup_text = catalog["problem_text"].duplicated(keep=False)
    if not dup_text.any():
        checks.append("no duplicated problem text")
    else:
        dups = catalog.loc[dup_text, "problem_id"].tolist()
        warnings.append(f"duplicated problem text for: {', '.join(dups)}")

    for path in log_paths:
        if not path.exists():
            warnings.append(f"Study 1 log not found (read-only check skipped): {path}")

    if not problems_path.exists():
        warnings.append(f"problem definition file missing: {problems_path}")

    # Read-only guarantee: this module never opens logs for writing.
    checks.append("catalog builder performs read-only access to Study 1 logs")

    ok = not warnings
    return CatalogValidation(ok=ok, checks=checks, warnings=warnings)


def render_markdown(
    catalog: pd.DataFrame,
    summary: pd.DataFrame,
    validation: CatalogValidation,
    *,
    problems_path: Path,
    master_path: Path,
) -> str:
    lines: list[str] = []
    lines.append("# Study 1 Problem Catalog")
    lines.append("")
    lines.append("Auditable catalog of all Study 1 pilot problems with per-problem")
    lines.append("no-anchor accuracies from original Study 1 (repetition 1) and benchmark-level")
    lines.append("summaries for heterogeneity / ceiling-effect discussion.")
    lines.append("")
    lines.append("## Sources")
    lines.append("")
    lines.append(f"- Problem definitions: `{problems_path.as_posix()}`")
    lines.append(f"- Trial accuracies: `{master_path.as_posix()}` (original Study 1 partition)")
    lines.append("- Study 1 raw logs (read-only): `data/trials/baseline_pilot_trials.jsonl`,")
    lines.append("  `data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl`,")
    lines.append("  `data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl`")
    lines.append("- Spec 017 Claude reduced replication flag: membership in Countdown + Knight-Knave")
    lines.append("  discriminative subset (35 problems); Claude trial data not used here.")
    lines.append("")
    lines.append("## Validation")
    lines.append("")
    for check in validation.checks:
        lines.append(f"- PASS: {check}")
    for warning in validation.warnings:
        lines.append(f"- WARN: {warning}")
    lines.append("")
    lines.append(f"**Overall:** {'PASS' if validation.ok else 'WARNINGS PRESENT'}")
    lines.append("")
    lines.append("## Benchmark summary (no_anchor, repetition 1)")
    lines.append("")
    lines.append(
        "| Benchmark | N | Mean SA | Mean SD | Mean DP | Mean SD−SA | Mean DP−SD | Ceiling rate |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for _, row in summary.iterrows():
        lines.append(
            "| {benchmark_label} | {n} | {sa:.3f} | {sd:.3f} | {dp:.3f} | {sms:+.3f} | {dms:+.3f} | {ceil:.3f} |".format(
                benchmark_label=row["benchmark_label"],
                n=int(row["n_problems"]),
                sa=row["mean_single_agent_cot_no_anchor_accuracy"],
                sd=row["mean_standard_debate_v2_no_anchor_accuracy"],
                dp=row["mean_dissent_preserving_v2_no_anchor_accuracy"],
                sms=row["mean_standard_minus_single_agent_cot"],
                dms=row["mean_dissent_preserving_minus_standard_debate"],
                ceil=row["ceiling_rate"],
            )
        )
    lines.append("")
    lines.append("## Difficulty bands")
    lines.append("")
    lines.append(
        "Bands are assigned from `single_agent_cot` / `standard_debate_v2` no_anchor accuracy "
        "on repetition 1:"
    )
    lines.append("")
    lines.append("- **ceiling**: single-agent correct on BBH subsets (near-ceiling benchmarks)")
    lines.append("- **easy**: single-agent correct on Countdown or Knight-Knave")
    lines.append("- **hard**: single-agent incorrect but standard debate correct (discriminative uplift)")
    lines.append("- **near-floor**: single-agent and standard debate both incorrect")
    lines.append("- **intermediate / unknown**: residual or missing-trial cases")
    lines.append("")
    band_counts = Counter(catalog["difficulty_band"])
    lines.append("Band counts: " + ", ".join(f"{k}={v}" for k, v in sorted(band_counts.items())))
    lines.append("")
    lines.append("## Per-problem catalog")
    lines.append("")
    lines.append(
        "Full machine-readable rows: `data/analysis/study1_problem_catalog.csv` "
        f"({len(catalog)} problems)."
    )
    lines.append("")
    lines.append(
        "| problem_id | benchmark | band | SA | SD | DP | SD−SA | DP−SD | spec017 | notes |"
    )
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---|")
    for _, row in catalog.iterrows():
        def _fmt(v: Any) -> str:
            if v is None or (isinstance(v, float) and pd.isna(v)):
                return "—"
            if isinstance(v, float):
                return f"{v:.0f}" if v in (0.0, 1.0) else f"{v:.3f}"
            return str(v)

        notes = str(row["notes"]).replace("|", "\\|")
        if len(notes) > 80:
            notes = notes[:77] + "..."
        lines.append(
            "| {pid} | {bench} | {band} | {sa} | {sd} | {dp} | {sms} | {dms} | {s017} | {notes} |".format(
                pid=row["problem_id"],
                bench=row["benchmark_label"],
                band=row["difficulty_band"],
                sa=_fmt(row["single_agent_cot_no_anchor_accuracy"]),
                sd=_fmt(row["standard_debate_v2_no_anchor_accuracy"]),
                dp=_fmt(row["dissent_preserving_v2_no_anchor_accuracy"]),
                sms=_fmt(row["standard_minus_single_agent_cot"]),
                dms=_fmt(row["dissent_preserving_minus_standard_debate"]),
                s017="yes" if row["in_spec017_claude_reduced"] else "no",
                notes=notes or "—",
            )
        )
    lines.append("")
    return "\n".join(lines)


def write_catalog(
    *,
    problems_path: Path = DEFAULT_PROBLEMS_PATH,
    master_path: Path = DEFAULT_ORIGINAL_MASTER,
    csv_out: Path = DEFAULT_CSV_OUT,
    md_out: Path = DEFAULT_MD_OUT,
) -> tuple[pd.DataFrame, pd.DataFrame, CatalogValidation]:
    problems = load_problems(problems_path)
    original_trials = pd.read_csv(master_path)
    catalog = build_problem_catalog(problems, original_trials)
    summary = summarize_by_benchmark(catalog)
    validation = validate_catalog(
        catalog,
        problems,
        problems_path=problems_path,
        log_paths=STUDY1_LOG_PATHS,
    )

    csv_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.parent.mkdir(parents=True, exist_ok=True)
    catalog.to_csv(csv_out, index=False)
    md_out.write_text(
        render_markdown(
            catalog,
            summary,
            validation,
            problems_path=problems_path,
            master_path=master_path,
        ),
        encoding="utf-8",
    )
    return catalog, summary, validation


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Study 1 problem catalog")
    parser.add_argument("--problems", type=Path, default=DEFAULT_PROBLEMS_PATH)
    parser.add_argument("--master", type=Path, default=DEFAULT_ORIGINAL_MASTER)
    parser.add_argument("--csv-out", type=Path, default=DEFAULT_CSV_OUT)
    parser.add_argument("--md-out", type=Path, default=DEFAULT_MD_OUT)
    args = parser.parse_args()

    catalog, summary, validation = write_catalog(
        problems_path=args.problems,
        master_path=args.master,
        csv_out=args.csv_out,
        md_out=args.md_out,
    )
    print(f"Wrote {args.csv_out} ({len(catalog)} rows)")
    print(f"Wrote {args.md_out}")
    print("Benchmarks:", ", ".join(summary["benchmark"].tolist()))
    print("Validation:", "PASS" if validation.ok else "WARN")
    for warning in validation.warnings:
        print(f"  WARN: {warning}")


if __name__ == "__main__":
    main()
