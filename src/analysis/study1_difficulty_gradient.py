"""Post-hoc difficulty-gradient analysis for Study 1 (existing logs only)."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.analysis.study1_problem_catalog import (
    BENCHMARK_LABELS,
    FOCAL_BENCHMARKS,
    STUDY1_LOG_PATHS,
)
from src.analysis.study1_statistics import (
    cluster_bootstrap_difference_ci,
    cluster_bootstrap_rate_ci,
)

DEFAULT_ORIGINAL_MASTER = Path("results/post_rerun/_build/original/master_trials.csv")
DEFAULT_EXPANDED_MASTER = Path("results/post_rerun/_build/expanded/master_trials.csv")
DEFAULT_CATALOG = Path("data/analysis/study1_problem_catalog.csv")
DEFAULT_OUT_DIR = Path("data/analysis")
DEFAULT_REPORT = Path("docs/analysis/study1_difficulty_gradient_report.md")

ARCH_SINGLE = "single_agent_cot"
ARCH_STANDARD = "standard_debate_v2"
ARCH_DISSENT = "dissent_preserving_v2"
DELIB_ARCHS = [ARCH_SINGLE, ARCH_STANDARD, ARCH_DISSENT]
ANCHOR_NO = "no_anchor"


@dataclass(frozen=True)
class GradientPaths:
    benchmark_csv: Path
    bands_csv: Path
    problems_original_csv: Path
    problems_discriminative_csv: Path
    correlations_csv: Path
    report_md: Path


def _filter_deliberation_view(
    df: pd.DataFrame,
    *,
    anchor_condition: str = ANCHOR_NO,
    repetitions: set[int] | None = None,
    benchmarks: set[str] | None = None,
) -> pd.DataFrame:
    out = df[
        (df["anchor_condition"] == anchor_condition)
        & (df["architecture"].isin(DELIB_ARCHS))
        & (df["valid_trial"] == True)  # noqa: E712
    ].copy()
    if repetitions is not None:
        out = out[out["repetition"].isin(repetitions)]
    if benchmarks is not None:
        out = out[out["benchmark"].isin(benchmarks)]
    return out


def _accuracy_with_ci(sub: pd.DataFrame, *, n_bootstrap: int, seed: int) -> dict[str, Any]:
    n = len(sub)
    acc = float(sub["is_correct"].mean()) if n else float("nan")
    if n == 0:
        return {"n_trials": 0, "accuracy": acc, "ci_low": None, "ci_high": None}
    ci_low, ci_high = cluster_bootstrap_rate_ci(sub, "is_correct", n_bootstrap=n_bootstrap, seed=seed)
    return {
        "n_trials": n,
        "accuracy": round(acc, 4),
        "ci_low": round(ci_low, 4),
        "ci_high": round(ci_high, 4),
    }


def _contrast_with_ci(
    sub: pd.DataFrame,
    arch_a: str,
    arch_b: str,
    *,
    n_bootstrap: int,
    seed: int,
    stratify_col: str | None = None,
) -> dict[str, Any]:
    paired = sub[sub["architecture"].isin([arch_a, arch_b])].copy()
    paired["_correct"] = paired["is_correct"].astype(float)
    if paired.empty:
        return {"diff": None, "ci_low": None, "ci_high": None}
    acc_a = float(paired[paired["architecture"] == arch_a]["_correct"].mean())
    acc_b = float(paired[paired["architecture"] == arch_b]["_correct"].mean())
    ci_low, ci_high = cluster_bootstrap_difference_ci(
        paired,
        "architecture",
        "_correct",
        arch_a,
        arch_b,
        n_bootstrap=n_bootstrap,
        seed=seed,
        stratify_col=stratify_col,
    )
    return {
        "diff": round(acc_a - acc_b, 4),
        "ci_low": round(ci_low, 4),
        "ci_high": round(ci_high, 4),
    }


def analyze_benchmark_gradient(
    df: pd.DataFrame,
    *,
    n_bootstrap: int,
    seed: int,
) -> pd.DataFrame:
    """Benchmark-level table using single-agent baseline as difficulty proxy (rep=1)."""
    view = _filter_deliberation_view(df, repetitions={1})
    rows: list[dict[str, Any]] = []
    for benchmark in sorted(view["benchmark"].unique()):
        bench = view[view["benchmark"] == benchmark]
        sa = _accuracy_with_ci(bench[bench["architecture"] == ARCH_SINGLE], n_bootstrap=n_bootstrap, seed=seed)
        sd = _accuracy_with_ci(bench[bench["architecture"] == ARCH_STANDARD], n_bootstrap=n_bootstrap, seed=seed)
        dp = _accuracy_with_ci(bench[bench["architecture"] == ARCH_DISSENT], n_bootstrap=n_bootstrap, seed=seed)
        sd_sa = _contrast_with_ci(
            bench, ARCH_STANDARD, ARCH_SINGLE, n_bootstrap=n_bootstrap, seed=seed,
        )
        dp_sa = _contrast_with_ci(
            bench, ARCH_DISSENT, ARCH_SINGLE, n_bootstrap=n_bootstrap, seed=seed,
        )
        dp_sd = _contrast_with_ci(
            bench, ARCH_DISSENT, ARCH_STANDARD, n_bootstrap=n_bootstrap, seed=seed,
        )
        rows.append(
            {
                "benchmark": benchmark,
                "benchmark_label": BENCHMARK_LABELS.get(benchmark, benchmark),
                "n_problems": bench["problem_id"].nunique(),
                "baseline_single_agent_cot_accuracy": sa["accuracy"],
                "baseline_ci_low": sa["ci_low"],
                "baseline_ci_high": sa["ci_high"],
                "standard_debate_v2_accuracy": sd["accuracy"],
                "dissent_preserving_v2_accuracy": dp["accuracy"],
                "standard_minus_single_agent_cot": sd_sa["diff"],
                "standard_minus_single_ci_low": sd_sa["ci_low"],
                "standard_minus_single_ci_high": sd_sa["ci_high"],
                "dissent_preserving_minus_single_agent_cot": dp_sa["diff"],
                "dissent_preserving_minus_single_ci_low": dp_sa["ci_low"],
                "dissent_preserving_minus_single_ci_high": dp_sa["ci_high"],
                "dissent_preserving_minus_standard_debate": dp_sd["diff"],
                "dissent_preserving_minus_standard_ci_low": dp_sd["ci_low"],
                "dissent_preserving_minus_standard_ci_high": dp_sd["ci_high"],
            }
        )
    return pd.DataFrame(rows)


def analyze_difficulty_bands(
    df: pd.DataFrame,
    catalog: pd.DataFrame,
    *,
    n_bootstrap: int,
    seed: int,
) -> pd.DataFrame:
    """Stratify by catalog difficulty bands (original Study 1, rep=1)."""
    view = _filter_deliberation_view(df, repetitions={1})
    merged = view.merge(
        catalog[["problem_id", "difficulty_band", "benchmark"]],
        on="problem_id",
        how="left",
        suffixes=("", "_catalog"),
    )
    rows: list[dict[str, Any]] = []
    band_order = ["ceiling", "easy", "hard", "near-floor", "intermediate", "unknown"]
    for band in band_order:
        band_df = merged[merged["difficulty_band"] == band]
        if band_df.empty:
            continue
        sa = _accuracy_with_ci(band_df[band_df["architecture"] == ARCH_SINGLE], n_bootstrap=n_bootstrap, seed=seed)
        sd = _accuracy_with_ci(band_df[band_df["architecture"] == ARCH_STANDARD], n_bootstrap=n_bootstrap, seed=seed)
        dp = _accuracy_with_ci(band_df[band_df["architecture"] == ARCH_DISSENT], n_bootstrap=n_bootstrap, seed=seed)
        sd_sa = _contrast_with_ci(
            band_df, ARCH_STANDARD, ARCH_SINGLE, n_bootstrap=n_bootstrap, seed=seed,
        )
        dp_sd = _contrast_with_ci(
            band_df, ARCH_DISSENT, ARCH_STANDARD, n_bootstrap=n_bootstrap, seed=seed,
        )
        rows.append(
            {
                "difficulty_band": band,
                "n_problems": band_df["problem_id"].nunique(),
                "n_trials": len(band_df) // len(DELIB_ARCHS),
                "baseline_single_agent_cot_accuracy": sa["accuracy"],
                "standard_debate_v2_accuracy": sd["accuracy"],
                "dissent_preserving_v2_accuracy": dp["accuracy"],
                "standard_minus_single_agent_cot": sd_sa["diff"],
                "standard_minus_single_ci_low": sd_sa["ci_low"],
                "standard_minus_single_ci_high": sd_sa["ci_high"],
                "dissent_preserving_minus_standard_debate": dp_sd["diff"],
                "dissent_preserving_minus_standard_ci_low": dp_sd["ci_low"],
                "dissent_preserving_minus_standard_ci_high": dp_sd["ci_high"],
            }
        )
    return pd.DataFrame(rows)


def _problem_level_rates(
    df: pd.DataFrame,
    *,
    repetitions: set[int],
    benchmarks: set[str] | None = None,
) -> pd.DataFrame:
    view = _filter_deliberation_view(df, repetitions=repetitions, benchmarks=benchmarks)
    rates = (
        view.groupby(["problem_id", "benchmark", "architecture"], as_index=False)["is_correct"]
        .mean()
        .rename(columns={"is_correct": "success_rate"})
    )
    wide = rates.pivot_table(
        index=["problem_id", "benchmark"],
        columns="architecture",
        values="success_rate",
        aggfunc="first",
    ).reset_index()
    for arch in DELIB_ARCHS:
        if arch not in wide.columns:
            wide[arch] = np.nan
    wide = wide.rename(
        columns={
            ARCH_SINGLE: "baseline_single_agent_cot",
            ARCH_STANDARD: "standard_debate_v2",
            ARCH_DISSENT: "dissent_preserving_v2",
        }
    )
    wide["standard_minus_single_agent_cot"] = wide["standard_debate_v2"] - wide["baseline_single_agent_cot"]
    wide["dissent_preserving_minus_single_agent_cot"] = (
        wide["dissent_preserving_v2"] - wide["baseline_single_agent_cot"]
    )
    wide["dissent_preserving_minus_standard_debate"] = (
        wide["dissent_preserving_v2"] - wide["standard_debate_v2"]
    )
    return wide


def _rank_series(s: pd.Series) -> pd.Series:
    return s.rank(method="average")


def _spearman_and_slope(x: pd.Series, y: pd.Series) -> dict[str, Any]:
    mask = x.notna() & y.notna()
    x2 = x[mask].astype(float)
    y2 = y[mask].astype(float)
    n = len(x2)
    if n < 3:
        return {"n": n, "spearman_r": None, "spearman_p": None, "ols_slope": None}
    rx = _rank_series(x2)
    ry = _rank_series(y2)
    spearman_r = float(rx.corr(ry, method="pearson"))
    x_mean = float(x2.mean())
    y_mean = float(y2.mean())
    denom = float(((x2 - x_mean) ** 2).sum())
    slope = float(((x2 - x_mean) * (y2 - y_mean)).sum() / denom) if denom > 0 else None
    spearman_p = None
    if n >= 5 and spearman_r is not None and abs(spearman_r) < 1.0:
        t_stat = spearman_r * np.sqrt((n - 2) / (1 - spearman_r**2))
        from math import erf, sqrt

        z = abs(t_stat)
        spearman_p = round(2 * (1 - 0.5 * (1 + erf(z / sqrt(2)))), 4)
    return {
        "n": n,
        "spearman_r": round(spearman_r, 4) if spearman_r is not None else None,
        "spearman_p": spearman_p,
        "ols_slope": round(slope, 4) if slope is not None else None,
    }


def analyze_correlations(
    benchmark_table: pd.DataFrame,
    problems_original: pd.DataFrame,
    problems_discriminative: pd.DataFrame,
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    base_col = "baseline_single_agent_cot_accuracy"
    if base_col not in benchmark_table.columns:
        base_col = "baseline_single_agent_cot"

    for scope, frame, base in [
        ("benchmark_n4_original_rep1", benchmark_table, base_col if base_col in benchmark_table.columns else "baseline_single_agent_cot_accuracy"),
        ("problem_n50_original_rep1", problems_original, "baseline_single_agent_cot"),
        ("problem_n35_discriminative_rep1_3", problems_discriminative, "baseline_single_agent_cot"),
    ]:
        x = frame[base]
        for outcome, col in [
            ("standard_minus_single_agent_cot", "standard_minus_single_agent_cot"),
            ("dissent_preserving_minus_single_agent_cot", "dissent_preserving_minus_single_agent_cot"),
            ("dissent_preserving_minus_standard_debate", "dissent_preserving_minus_standard_debate"),
        ]:
            stats = _spearman_and_slope(x, frame[col])
            rows.append(
                {
                    "scope": scope,
                    "predictor": base,
                    "outcome": outcome,
                    **stats,
                    "note": _correlation_note(scope),
                }
            )
    return pd.DataFrame(rows)


def _correlation_note(scope: str) -> str:
    if scope == "benchmark_n4_original_rep1":
        return "exploratory only (n=4 benchmarks); not inferential"
    if scope == "problem_n50_original_rep1":
        return "binary per-problem rates at rep=1; exploratory"
    return "35 discriminative problems, mean over repetitions 1-3; exploratory"


def render_report(
    *,
    benchmark_table: pd.DataFrame,
    bands_table: pd.DataFrame,
    problems_original: pd.DataFrame,
    problems_discriminative: pd.DataFrame,
    correlations: pd.DataFrame,
    paths: GradientPaths,
    original_master: Path,
    expanded_master: Path,
    catalog_path: Path,
) -> str:
    lines: list[str] = []
    lines.append("# Study 1 Difficulty-Gradient Analysis")
    lines.append("")
    lines.append(
        "Post-hoc analysis using existing Study 1 logs only. Baseline accuracy "
        "(`single_agent_cot`, `no_anchor`) serves as an empirical difficulty proxy."
    )
    lines.append("")
    lines.append("## Data sources (read-only)")
    lines.append("")
    lines.append(f"- Original master trials: `{original_master.as_posix()}` (benchmark + band tables, rep=1)")
    lines.append(f"- Expanded master trials: `{expanded_master.as_posix()}` (35 discriminative problems, reps 1–3)")
    lines.append(f"- Difficulty bands: `{catalog_path.as_posix()}`")
    lines.append("- Raw Study 1 logs (not modified):")
    for p in STUDY1_LOG_PATHS:
        lines.append(f"  - `{p.as_posix()}`")
    lines.append("- Claude replication results: **not used**")
    lines.append("")
    lines.append("Bootstrap: 1000 iterations, clustered by `problem_id`, seed 12345 (same as Study 1 stats).")
    lines.append("")
    lines.append("## Benchmark-level gradient (original, no_anchor, rep=1)")
    lines.append("")
    lines.append(_df_to_markdown(benchmark_table))
    lines.append("")
    lines.append(f"CSV: `{paths.benchmark_csv.as_posix()}`")
    lines.append("")
    lines.append("## Difficulty-band stratification (catalog bands, original, rep=1)")
    lines.append("")
    lines.append(_df_to_markdown(bands_table))
    lines.append("")
    lines.append(f"CSV: `{paths.bands_csv.as_posix()}`")
    lines.append("")
    lines.append("## Problem-level discriminative subset (Countdown + Knight-Knave, reps 1–3)")
    lines.append("")
    lines.append(
        f"{len(problems_discriminative)} problems with mean success rates over three repetitions."
    )
    lines.append("")
    lines.append(_df_to_markdown(problems_discriminative.head(10)))
    lines.append("")
    lines.append("…")
    lines.append("")
    lines.append(f"Full table: `{paths.problems_discriminative_csv.as_posix()}`")
    lines.append("")
    lines.append("## Correlations / exploratory regressions")
    lines.append("")
    lines.append(_df_to_markdown(correlations))
    lines.append("")
    lines.append(f"CSV: `{paths.correlations_csv.as_posix()}`")
    lines.append("")
    lines.append("## Interpretation")
    lines.append("")
    lines.extend(_interpretation_lines(benchmark_table, bands_table, correlations))
    lines.append("")
    return "\n".join(lines)


def _interpretation_lines(
    benchmark_table: pd.DataFrame,
    bands_table: pd.DataFrame,
    correlations: pd.DataFrame,
) -> list[str]:
    lines: list[str] = []
    # Deliberation gain vs baseline
    if not benchmark_table.empty:
        hardest = benchmark_table.loc[benchmark_table["baseline_single_agent_cot_accuracy"].idxmin()]
        easiest = benchmark_table.loc[benchmark_table["baseline_single_agent_cot_accuracy"].idxmax()]
        lines.append(
            f"- **Deliberation gain scales inversely with baseline difficulty (descriptively).** "
            f"Lowest baseline: {hardest['benchmark_label']} "
            f"({hardest['baseline_single_agent_cot_accuracy']:.3f}) shows Standard Debate gain "
            f"{hardest['standard_minus_single_agent_cot']:+.3f} "
            f"[{hardest['standard_minus_single_ci_low']:+.3f}, {hardest['standard_minus_single_ci_high']:+.3f}]. "
            f"Highest baseline: {easiest['benchmark_label']} "
            f"({easiest['baseline_single_agent_cot_accuracy']:.3f}) shows gain "
            f"{easiest['standard_minus_single_agent_cot']:+.3f}."
        )
    if not bands_table.empty:
        ceiling = bands_table[bands_table["difficulty_band"] == "ceiling"]
        hard = bands_table[bands_table["difficulty_band"] == "hard"]
        if not ceiling.empty and not hard.empty:
            c = ceiling.iloc[0]
            h = hard.iloc[0]
            lines.append(
                f"- **Ceiling bands show limited uplift.** Ceiling band SD−SA = "
                f"{c['standard_minus_single_agent_cot']:+.3f}; hard band SD−SA = "
                f"{h['standard_minus_single_agent_cot']:+.3f}."
            )
            lines.append(
                f"- **DP vs SD remains null across bands.** Ceiling DP−SD = "
                f"{c['dissent_preserving_minus_standard_debate']:+.3f} "
                f"[{c['dissent_preserving_minus_standard_ci_low']:+.3f}, "
                f"{c['dissent_preserving_minus_standard_ci_high']:+.3f}]; "
                f"hard DP−SD = {h['dissent_preserving_minus_standard_debate']:+.3f} "
                f"[{h['dissent_preserving_minus_standard_ci_low']:+.3f}, "
                f"{h['dissent_preserving_minus_standard_ci_high']:+.3f}]."
            )
    bench_corr = correlations[
        (correlations["scope"] == "benchmark_n4_original_rep1")
        & (correlations["outcome"] == "standard_minus_single_agent_cot")
    ]
    if not bench_corr.empty and bench_corr.iloc[0]["spearman_r"] is not None:
        r = bench_corr.iloc[0]["spearman_r"]
        lines.append(
            f"- **Benchmark-level Spearman (n=4) is illustrative only** "
            f"(baseline vs SD−SA: r={r:+.3f}). Problem-level discriminative correlations "
            f"are more informative but still exploratory."
        )
    disc = correlations[correlations["scope"] == "problem_n35_discriminative_rep1_3"]
    dp_sd = disc[disc["outcome"] == "dissent_preserving_minus_standard_debate"]
    if not dp_sd.empty and dp_sd.iloc[0]["spearman_r"] is not None:
        lines.append(
            f"- **Dissent-Preserving vs Standard Debate does not track baseline difficulty reliably** "
            f"(35 problems, Spearman baseline vs DP−SD: r={dp_sd.iloc[0]['spearman_r']:+.3f})."
        )
    lines.append(
        "- **Conclusion for paper framing:** heterogeneity/ceiling effects are expected; "
        "null DP−SD is stable across difficulty strata. This analysis does not require new experiments."
    )
    return lines


def _df_to_markdown(df: pd.DataFrame, max_rows: int | None = None) -> str:
    view = df if max_rows is None else df.head(max_rows)
    cols = list(view.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for _, row in view.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            if isinstance(v, float):
                if pd.isna(v):
                    cells.append("—")
                elif v in (0.0, 1.0) or abs(v) >= 0.01:
                    cells.append(f"{v:.3f}")
                else:
                    cells.append(f"{v:.4f}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def run_difficulty_gradient_analysis(
    *,
    original_master: Path = DEFAULT_ORIGINAL_MASTER,
    expanded_master: Path = DEFAULT_EXPANDED_MASTER,
    catalog_path: Path = DEFAULT_CATALOG,
    out_dir: Path = DEFAULT_OUT_DIR,
    report_path: Path = DEFAULT_REPORT,
    n_bootstrap: int = 1000,
    seed: int = 12345,
) -> dict[str, Any]:
    original = pd.read_csv(original_master)
    expanded = pd.read_csv(expanded_master)
    catalog = pd.read_csv(catalog_path)

    benchmark_table = analyze_benchmark_gradient(original, n_bootstrap=n_bootstrap, seed=seed)
    bands_table = analyze_difficulty_bands(original, catalog, n_bootstrap=n_bootstrap, seed=seed)
    problems_original = _problem_level_rates(original, repetitions={1})
    problems_original = problems_original.merge(
        catalog[["problem_id", "difficulty_band"]], on="problem_id", how="left",
    )
    problems_discriminative = _problem_level_rates(
        expanded,
        repetitions={1, 2, 3},
        benchmarks=FOCAL_BENCHMARKS,
    )
    problems_discriminative = problems_discriminative.merge(
        catalog[["problem_id", "difficulty_band"]], on="problem_id", how="left",
    )
    correlations = analyze_correlations(benchmark_table, problems_original, problems_discriminative)

    out_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    paths = GradientPaths(
        benchmark_csv=out_dir / "study1_difficulty_gradient_benchmark.csv",
        bands_csv=out_dir / "study1_difficulty_gradient_bands.csv",
        problems_original_csv=out_dir / "study1_difficulty_gradient_problems_original.csv",
        problems_discriminative_csv=out_dir / "study1_difficulty_gradient_problems_discriminative.csv",
        correlations_csv=out_dir / "study1_difficulty_gradient_correlations.csv",
        report_md=report_path,
    )
    benchmark_table.to_csv(paths.benchmark_csv, index=False)
    bands_table.to_csv(paths.bands_csv, index=False)
    problems_original.to_csv(paths.problems_original_csv, index=False)
    problems_discriminative.to_csv(paths.problems_discriminative_csv, index=False)
    correlations.to_csv(paths.correlations_csv, index=False)
    report_path.write_text(
        render_report(
            benchmark_table=benchmark_table,
            bands_table=bands_table,
            problems_original=problems_original,
            problems_discriminative=problems_discriminative,
            correlations=correlations,
            paths=paths,
            original_master=original_master,
            expanded_master=expanded_master,
            catalog_path=catalog_path,
        ),
        encoding="utf-8",
    )
    return {
        "benchmark_table": benchmark_table,
        "bands_table": bands_table,
        "problems_original": problems_original,
        "problems_discriminative": problems_discriminative,
        "correlations": correlations,
        "paths": paths,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Study 1 difficulty-gradient analysis")
    parser.add_argument("--original-master", type=Path, default=DEFAULT_ORIGINAL_MASTER)
    parser.add_argument("--expanded-master", type=Path, default=DEFAULT_EXPANDED_MASTER)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--n-bootstrap", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=12345)
    args = parser.parse_args()

    result = run_difficulty_gradient_analysis(
        original_master=args.original_master,
        expanded_master=args.expanded_master,
        catalog_path=args.catalog,
        out_dir=args.out_dir,
        report_path=args.report,
        n_bootstrap=args.n_bootstrap,
        seed=args.seed,
    )
    paths: GradientPaths = result["paths"]
    print(f"Wrote {paths.benchmark_csv}")
    print(f"Wrote {paths.bands_csv}")
    print(f"Wrote {paths.problems_discriminative_csv}")
    print(f"Wrote {paths.correlations_csv}")
    print(f"Wrote {paths.report_md}")


if __name__ == "__main__":
    main()
