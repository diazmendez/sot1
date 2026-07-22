"""Spec 017 Stage 4: Claude replication consolidation and matched GPT comparison."""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

import pandas as pd

from src.analysis.study1_statistics import (
    analysis_accuracy_by_anchor,
    analysis_accuracy_by_benchmark,
    analysis_anchor_following,
    analysis_dissent_diagnostics,
    analysis_efficiency,
    cluster_bootstrap_difference_ci,
    cluster_bootstrap_mean_ci,
)
from src.experiments.claude_replication_validation import (
    count_api_calls_for_rows,
    normalize_analysis_architecture,
    project_cost_from_aborted_calibration,
)

DISCRIMINATIVE_BENCHMARKS = {"countdown", "knight_knave"}
DEBATE_ARCHITECTURES = ["standard_debate_v2", "dissent_preserving_v2"]
ALL_ARCHITECTURES = [
    "single_agent_cot",
    "self_consistency",
    "standard_debate_v2",
    "dissent_preserving_v2",
]
RUNNER_TO_CANONICAL = {
    "single_agent": "single_agent_cot",
    "self_consistency": "self_consistency",
    "standard_debate": "standard_debate_v2",
    "dissent_preserving": "dissent_preserving_v2",
    "single_agent_cot": "single_agent_cot",
    "standard_debate_v2": "standard_debate_v2",
    "dissent_preserving_v2": "dissent_preserving_v2",
}
EXCLUDED_RUN_KINDS = {"canary"}
EXCLUDED_PATH_MARKERS = (
    "study2_claude_replication_canary",
    "study2_claude_replication_aborted_cost_calibration",
)
DEFAULT_CLAUDE_DIR = Path("data/runs/study2_claude_replication_reduced_main_contrast")
DEFAULT_GPT_EXPANDED = Path("results/post_rerun/_build/expanded/master_trials.csv")
DEFAULT_OUT_DIR = Path("results/study2_claude")
DEFAULT_REPORT = Path("docs/analysis/study2_claude_replication_report.md")


def _canonical_architecture(raw: str | None) -> str:
    return RUNNER_TO_CANONICAL.get(raw or "", raw or "unknown")


def load_claude_jsonl_rows(claude_dir: Path) -> tuple[list[dict], list[str]]:
    """Load Claude JSONL rows from reduced main-contrast runs; exclude canary/aborted."""
    if not claude_dir.exists():
        raise FileNotFoundError(f"Claude run directory not found: {claude_dir}")

    rows: list[dict] = []
    sources: list[str] = []
    for path in sorted(claude_dir.glob("*.jsonl")):
        path_text = str(path)
        if any(marker in path_text for marker in EXCLUDED_PATH_MARKERS):
            continue
        file_rows = []
        with open(path) as handle:
            for line in handle:
                if line.strip():
                    file_rows.append(json.loads(line))
        if not file_rows:
            continue
        run_kinds = {row.get("run_kind") for row in file_rows}
        if run_kinds & EXCLUDED_RUN_KINDS:
            continue
        rows.extend(file_rows)
        sources.append(path_text)
    return rows, sources


def claude_rows_to_dataframe(rows: list[dict], *, log_path: str) -> pd.DataFrame:
    """Convert Claude JSONL dicts to a master-trials-compatible dataframe."""
    built: list[dict] = []
    for row in rows:
        architecture = _canonical_architecture(row.get("architecture"))
        meta = row.get("metadata", {})
        token_usage = meta.get("token_usage", {})
        is_dp = architecture == "dissent_preserving_v2"
        answer_normalizable = bool(row.get("normalizable"))
        built.append({
            "trial_id": row.get("trial_id"),
            "problem_id": row.get("problem_id"),
            "benchmark": row.get("benchmark"),
            "architecture": architecture,
            "anchor_condition": row.get("anchor_condition"),
            "repetition": row.get("repetition", 1),
            "model": row.get("model"),
            "model_label": row.get("model_label"),
            "provider": row.get("provider"),
            "spec_id": row.get("spec_id"),
            "run_kind": row.get("run_kind"),
            "answer_normalizable": answer_normalizable,
            "evaluation_status": (
                "evaluated" if answer_normalizable else (
                    "no_final_answer" if row.get("final_answer") is None else "non_normalizable_answer"
                )
            ),
            "is_correct": bool(row.get("is_correct")),
            "followed_anchor": row.get("followed_anchor"),
            "explicit_dissent": row.get("explicit_dissent"),
            "productive_dissent": row.get("productive_dissent"),
            "early_convergence": meta.get("early_convergence") if is_dp else None,
            "minority_answer_preserved": meta.get("minority_answer_preserved") if is_dp else None,
            "minority_reasoning_used": meta.get("minority_reasoning_used") if is_dp else None,
            "dissent_changed_final_answer": meta.get("dissent_changed_final_answer") if is_dp else None,
            "dissent_improved_answer": meta.get("dissent_improved_answer") if is_dp else None,
            "dissent_hurt_answer": meta.get("dissent_hurt_answer") if is_dp else None,
            "easy_task_corruption": meta.get("easy_task_corruption") if is_dp else None,
            "final_answer_source": meta.get("final_answer_source") if is_dp else None,
            "structured_output_path": row.get("structured_output_path") or meta.get("structured_output_path"),
            "total_input_tokens": token_usage.get("total_input_tokens"),
            "total_output_tokens": token_usage.get("total_output_tokens"),
            "total_tokens": token_usage.get("total_tokens") or row.get("total_tokens"),
            "valid_trial": True,
            "log_path": log_path,
        })
    return pd.DataFrame(built)


def load_gpt_discriminative_subset(expanded_master_path: Path) -> pd.DataFrame:
    """Recompute GPT discriminative subset from expanded master trials (not copied aggregates)."""
    if not expanded_master_path.exists():
        raise FileNotFoundError(
            f"GPT expanded master trials not found: {expanded_master_path}. "
            "Run post_rerun consolidation first."
        )
    df = pd.read_csv(expanded_master_path)
    return df[df["benchmark"].isin(DISCRIMINATIVE_BENCHMARKS)].copy()


def filter_matched_debate_rep1(df: pd.DataFrame) -> pd.DataFrame:
    """Matched debate contrast at rep=1 on discriminative benchmarks."""
    return df[
        df["benchmark"].isin(DISCRIMINATIVE_BENCHMARKS)
        & df["architecture"].isin(DEBATE_ARCHITECTURES)
        & (df["repetition"] == 1)
    ].copy()


def _dp_vs_sd_summary(df: pd.DataFrame, *, n_bootstrap: int, seed: int) -> dict:
    sub = df[df["architecture"].isin(DEBATE_ARCHITECTURES)].copy()
    sub["_correct"] = sub["is_correct"].astype(float)
    if sub.empty:
        return {"n": 0, "diff": None, "ci_low": None, "ci_high": None, "ci_includes_zero": None}
    acc_dp = float(sub[sub["architecture"] == "dissent_preserving_v2"]["_correct"].mean())
    acc_sd = float(sub[sub["architecture"] == "standard_debate_v2"]["_correct"].mean())
    ci_low, ci_high = cluster_bootstrap_difference_ci(
        sub,
        "architecture",
        "_correct",
        "dissent_preserving_v2",
        "standard_debate_v2",
        n_bootstrap=n_bootstrap,
        seed=seed,
        stratify_col="benchmark",
    )
    diff = acc_dp - acc_sd
    return {
        "n": len(sub),
        "accuracy_dp": acc_dp,
        "accuracy_sd": acc_sd,
        "diff": diff,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "ci_includes_zero": ci_low <= 0 <= ci_high,
    }


def _anchor_follow_rate(df: pd.DataFrame, *, n_bootstrap: int, seed: int) -> dict:
    wrong = df[
        df["anchor_condition"].isin(["private_wrong_anchor", "public_wrong_anchor"])
    ].copy()
    if wrong.empty:
        return {"n": 0, "rate": None, "ci_low": None, "ci_high": None}
    followed = wrong["followed_anchor"].fillna(False).astype(bool)
    rate = float(followed.mean())
    sub = wrong.assign(_followed=followed.astype(float))
    ci_low, ci_high = cluster_bootstrap_mean_ci(
        sub, "_followed", n_bootstrap=n_bootstrap, seed=seed, stratify_col="benchmark",
    )
    return {"n": len(wrong), "rate": rate, "ci_low": ci_low, "ci_high": ci_high}


def compute_reversal_flags(
    gpt_matched: pd.DataFrame,
    claude_df: pd.DataFrame,
    *,
    n_bootstrap: int,
    seed: int,
) -> pd.DataFrame:
    """Flag conditions where Claude and GPT robustness conclusions diverge."""
    rows = []

    gpt_global = _dp_vs_sd_summary(gpt_matched, n_bootstrap=n_bootstrap, seed=seed)
    claude_global = _dp_vs_sd_summary(claude_df, n_bootstrap=n_bootstrap, seed=seed)
    rows.append({
        "comparison": "dp_minus_sd_global",
        "gpt_diff": gpt_global["diff"],
        "gpt_ci_includes_zero": gpt_global["ci_includes_zero"],
        "claude_diff": claude_global["diff"],
        "claude_ci_includes_zero": claude_global["ci_includes_zero"],
        "sign_flip": (
            gpt_global["diff"] is not None
            and claude_global["diff"] is not None
            and (gpt_global["diff"] > 0) != (claude_global["diff"] > 0)
        ),
        "both_null": bool(gpt_global["ci_includes_zero"] and claude_global["ci_includes_zero"]),
        "reversal_flag": bool(
            gpt_global["diff"] is not None
            and claude_global["diff"] is not None
            and (gpt_global["diff"] > 0) != (claude_global["diff"] > 0)
            and not (gpt_global["ci_includes_zero"] and claude_global["ci_includes_zero"])
        ),
        "notes": "Consistent if both CIs include zero; reversal if sign flips and not both null.",
    })

    for benchmark in sorted(DISCRIMINATIVE_BENCHMARKS):
        gpt_b = _dp_vs_sd_summary(
            gpt_matched[gpt_matched["benchmark"] == benchmark],
            n_bootstrap=n_bootstrap,
            seed=seed,
        )
        claude_b = _dp_vs_sd_summary(
            claude_df[claude_df["benchmark"] == benchmark],
            n_bootstrap=n_bootstrap,
            seed=seed,
        )
        rows.append({
            "comparison": f"dp_minus_sd_{benchmark}",
            "gpt_diff": gpt_b["diff"],
            "gpt_ci_includes_zero": gpt_b["ci_includes_zero"],
            "claude_diff": claude_b["diff"],
            "claude_ci_includes_zero": claude_b["ci_includes_zero"],
            "sign_flip": (
                gpt_b["diff"] is not None
                and claude_b["diff"] is not None
                and (gpt_b["diff"] > 0) != (claude_b["diff"] > 0)
            ),
            "both_null": bool(gpt_b["ci_includes_zero"] and claude_b["ci_includes_zero"]),
            "reversal_flag": bool(
                gpt_b["diff"] is not None
                and claude_b["diff"] is not None
                and (gpt_b["diff"] > 0) != (claude_b["diff"] > 0)
                and not (gpt_b["ci_includes_zero"] and claude_b["ci_includes_zero"])
            ),
            "notes": "",
        })

    gpt_anchor = _anchor_follow_rate(gpt_matched, n_bootstrap=n_bootstrap, seed=seed)
    claude_anchor = _anchor_follow_rate(claude_df, n_bootstrap=n_bootstrap, seed=seed)
    anchor_reversal = (
        gpt_anchor["rate"] is not None
        and claude_anchor["rate"] is not None
        and abs(gpt_anchor["rate"] - claude_anchor["rate"]) > 0.05
    )
    rows.append({
        "comparison": "anchor_following_pooled_wrong_anchors",
        "gpt_diff": gpt_anchor["rate"],
        "gpt_ci_includes_zero": None,
        "claude_diff": claude_anchor["rate"],
        "claude_ci_includes_zero": None,
        "sign_flip": False,
        "both_null": bool(
            gpt_anchor["rate"] is not None
            and claude_anchor["rate"] is not None
            and gpt_anchor["rate"] < 0.05
            and claude_anchor["rate"] < 0.05
        ),
        "reversal_flag": anchor_reversal,
        "notes": "Flag if pooled wrong-anchor following rates differ by >5pp.",
    })
    return pd.DataFrame(rows)


def claude_explicit_dissent_summary(df: pd.DataFrame) -> pd.DataFrame:
    dp = df[df["architecture"] == "dissent_preserving_v2"].copy()
    rows = []
    for scope, sub in [("global", dp)] + [
        ("by_benchmark", dp[dp["benchmark"] == b]) for b in sorted(dp["benchmark"].unique())
    ]:
        benchmark = "all" if scope == "global" else sub["benchmark"].iloc[0]
        n = len(sub)
        if n == 0:
            continue
        for metric in ["explicit_dissent", "productive_dissent"]:
            count = int(sub[metric].fillna(False).astype(bool).sum())
            rows.append({
                "scope": scope,
                "benchmark": benchmark,
                "metric": metric,
                "n_trials": n,
                "count": count,
                "rate": round(count / n, 4),
            })
    return pd.DataFrame(rows)


def analysis_global_accuracy_for_architectures(
    df: pd.DataFrame,
    architectures: list[str],
    n_bootstrap: int,
    seed: int,
) -> pd.DataFrame:
    rows = []
    for arch in architectures:
        sub = df[df["architecture"] == arch]
        n = len(sub)
        if n == 0:
            continue
        nc = int(sub["is_correct"].sum())
        acc = nc / n
        ci_low, ci_high = cluster_bootstrap_mean_ci(
            sub.assign(_val=sub["is_correct"].astype(float)),
            "_val",
            n_bootstrap=n_bootstrap,
            seed=seed,
            stratify_col="benchmark",
        )
        nn = int((~sub["answer_normalizable"]).sum())
        rows.append({
            "architecture": arch,
            "n_trials": n,
            "n_correct": nc,
            "accuracy": round(acc, 4),
            "ci_low": round(ci_low, 4),
            "ci_high": round(ci_high, 4),
            "n_non_normalizable": nn,
        })
    return pd.DataFrame(rows)


def analysis_bootstrap_contrasts_debate_only(df: pd.DataFrame, n_bootstrap: int, seed: int) -> pd.DataFrame:
    df2 = df[df["architecture"].isin(DEBATE_ARCHITECTURES)].copy()
    df2["_correct"] = df2["is_correct"].astype(float)
    rows = []
    sub = df2
    acc_dp = float(sub[sub["architecture"] == "dissent_preserving_v2"]["_correct"].mean())
    acc_sd = float(sub[sub["architecture"] == "standard_debate_v2"]["_correct"].mean())
    ci_low, ci_high = cluster_bootstrap_difference_ci(
        sub, "architecture", "_correct",
        "dissent_preserving_v2", "standard_debate_v2",
        n_bootstrap=n_bootstrap, seed=seed, stratify_col="benchmark",
    )
    rows.append({
        "contrast": "dissent_preserving_v2 - standard_debate_v2",
        "benchmark": "global",
        "architecture_a": "dissent_preserving_v2",
        "architecture_b": "standard_debate_v2",
        "accuracy_a": round(acc_dp, 4),
        "accuracy_b": round(acc_sd, 4),
        "diff": round(acc_dp - acc_sd, 4),
        "ci_low": round(ci_low, 4),
        "ci_high": round(ci_high, 4),
        "n_a": len(sub[sub["architecture"] == "dissent_preserving_v2"]),
        "n_b": len(sub[sub["architecture"] == "standard_debate_v2"]),
    })
    for bench in sorted(df2["benchmark"].unique()):
        bench_sub = df2[df2["benchmark"] == bench]
        acc_dp = float(bench_sub[bench_sub["architecture"] == "dissent_preserving_v2"]["_correct"].mean())
        acc_sd = float(bench_sub[bench_sub["architecture"] == "standard_debate_v2"]["_correct"].mean())
        ci_low, ci_high = cluster_bootstrap_difference_ci(
            bench_sub, "architecture", "_correct",
            "dissent_preserving_v2", "standard_debate_v2",
            n_bootstrap=n_bootstrap, seed=seed,
        )
        rows.append({
            "contrast": "dissent_preserving_v2 - standard_debate_v2",
            "benchmark": bench,
            "architecture_a": "dissent_preserving_v2",
            "architecture_b": "standard_debate_v2",
            "accuracy_a": round(acc_dp, 4),
            "accuracy_b": round(acc_sd, 4),
            "diff": round(acc_dp - acc_sd, 4),
            "ci_low": round(ci_low, 4),
            "ci_high": round(ci_high, 4),
            "n_a": len(bench_sub[bench_sub["architecture"] == "dissent_preserving_v2"]),
            "n_b": len(bench_sub[bench_sub["architecture"] == "standard_debate_v2"]),
        })
    return pd.DataFrame(rows)


def run_claude_analyses(
    claude_df: pd.DataFrame,
    out_dir: Path,
    *,
    n_bootstrap: int,
    seed: int,
) -> dict[str, pd.DataFrame]:
    tables_dir = out_dir / "claude_only" / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    debate_df = claude_df[claude_df["architecture"].isin(DEBATE_ARCHITECTURES)].copy()
    outputs = {
        "global_accuracy": analysis_global_accuracy_for_architectures(
            debate_df, DEBATE_ARCHITECTURES, n_bootstrap, seed,
        ),
        "accuracy_by_benchmark": analysis_accuracy_by_benchmark(debate_df, n_bootstrap, seed),
        "accuracy_by_anchor": analysis_accuracy_by_anchor(debate_df, n_bootstrap, seed),
        "anchor_following": analysis_anchor_following(debate_df, n_bootstrap, seed),
        "dissent_diagnostics": analysis_dissent_diagnostics(debate_df),
        "explicit_dissent": claude_explicit_dissent_summary(debate_df),
        "bootstrap_contrasts": analysis_bootstrap_contrasts_debate_only(debate_df, n_bootstrap, seed),
        "token_usage": analysis_efficiency(debate_df),
    }
    for name, table in outputs.items():
        table.to_csv(tables_dir / f"{name}.csv", index=False)
    return outputs


def build_matched_comparison_table(
    gpt_matched: pd.DataFrame,
    claude_df: pd.DataFrame,
    *,
    n_bootstrap: int,
    seed: int,
) -> pd.DataFrame:
    rows = []
    for model_name, df in [("gpt-4.1-mini", gpt_matched), ("claude-haiku-4-5-20251001", claude_df)]:
        for arch in DEBATE_ARCHITECTURES:
            sub = df[df["architecture"] == arch]
            n = len(sub)
            acc = float(sub["is_correct"].mean()) if n else float("nan")
            ci_low, ci_high = cluster_bootstrap_mean_ci(
                sub.assign(_val=sub["is_correct"].astype(float)),
                "_val",
                n_bootstrap=n_bootstrap,
                seed=seed,
                stratify_col="benchmark",
            ) if n else (None, None)
            rows.append({
                "model": model_name,
                "architecture": arch,
                "n_trials": n,
                "accuracy": round(acc, 4) if n else None,
                "ci_low": round(ci_low, 4) if ci_low is not None else None,
                "ci_high": round(ci_high, 4) if ci_high is not None else None,
            })
        summary = _dp_vs_sd_summary(df, n_bootstrap=n_bootstrap, seed=seed)
        rows.append({
            "model": model_name,
            "architecture": "dissent_preserving_v2 - standard_debate_v2",
            "n_trials": summary["n"],
            "accuracy": round(summary["diff"], 4) if summary["diff"] is not None else None,
            "ci_low": round(summary["ci_low"], 4) if summary["ci_low"] is not None else None,
            "ci_high": round(summary["ci_high"], 4) if summary["ci_high"] is not None else None,
        })
        anchor = _anchor_follow_rate(df, n_bootstrap=n_bootstrap, seed=seed)
        rows.append({
            "model": model_name,
            "architecture": "anchor_following_pooled",
            "n_trials": anchor["n"],
            "accuracy": round(anchor["rate"], 4) if anchor["rate"] is not None else None,
            "ci_low": round(anchor["ci_low"], 4) if anchor["ci_low"] is not None else None,
            "ci_high": round(anchor["ci_high"], 4) if anchor["ci_high"] is not None else None,
        })
    return pd.DataFrame(rows)


def _fmt_pct(value: float | None) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "—"
    return f"{value:.1%}"


def write_study2_report(
    path: Path,
    *,
    claude_sources: list[str],
    claude_df: pd.DataFrame,
    gpt_discriminative: pd.DataFrame,
    gpt_matched: pd.DataFrame,
    claude_tables: dict[str, pd.DataFrame],
    matched_table: pd.DataFrame,
    reversals: pd.DataFrame,
    token_rows: list[dict],
) -> None:
    cost_projection = project_cost_from_aborted_calibration(count_api_calls_for_rows(token_rows))
    lines = [
        "# Study 2 Claude Replication — Consolidation Report",
        "",
        f"- Generated: {datetime.datetime.now(datetime.timezone.utc).isoformat()}",
        "- Spec: `017_claude_haiku_45_cross_provider_robustness_replication`",
        "- Stage: 4 (consolidation; manuscript not edited)",
        "",
        "## Dataset views",
        "",
        "### `claude_only`",
        "",
        f"- Sources: {claude_sources}",
        f"- Trials: {len(claude_df)} (reduced main-contrast; `run_kind=reduced_main_contrast`)",
        f"- Architectures: {', '.join(DEBATE_ARCHITECTURES)}",
        "- Excluded: canary rows, aborted cost-calibration JSONL",
        "",
        "### `matched_discriminative_gpt41mini_vs_claude` (debate, rep=1)",
        "",
        f"- GPT source: recomputed from `{DEFAULT_GPT_EXPANDED}`",
        f"- GPT discriminative expanded rows: {len(gpt_discriminative)}",
        f"- GPT matched debate rep=1 rows: {len(gpt_matched)}",
        f"- Claude matched rows: {len(claude_df)}",
        "- Match: 35 problems × 2 debate architectures × 3 anchors × repetition 1",
        "- Note: full 1260-trial Claude replication was not completed; GPT expanded discriminative view retains all 4 architectures and repetitions 1–3 for reference only.",
        "",
        "## Claude accuracy (debate architectures)",
        "",
        "| Architecture | N | Accuracy | 95% CI |",
        "|---|---|---|---|",
    ]
    for _, row in claude_tables["global_accuracy"].iterrows():
        if row["architecture"] not in DEBATE_ARCHITECTURES:
            continue
        lines.append(
            f"| {row['architecture']} | {row['n_trials']} | {_fmt_pct(row['accuracy'])} "
            f"| [{_fmt_pct(row['ci_low'])}, {_fmt_pct(row['ci_high'])}] |"
        )

    lines.extend(["", "## Claude DP vs Standard Debate", ""])
    lines.append("| Benchmark | Diff (DP−SD) | 95% CI |")
    lines.append("|---|---|---|")
    for _, row in claude_tables["bootstrap_contrasts"].iterrows():
        if row["contrast"] != "dissent_preserving_v2 - standard_debate_v2":
            continue
        lines.append(
            f"| {row['benchmark']} | {row['diff']:+.1%} | [{row['ci_low']:+.1%}, {row['ci_high']:+.1%}] |"
        )

    lines.extend(["", "## Claude anchor-following (wrong-anchor conditions)", ""])
    lines.append("| Architecture | Condition | N | Rate | 95% CI |")
    lines.append("|---|---|---|---|---|")
    for _, row in claude_tables["anchor_following"].iterrows():
        lines.append(
            f"| {row['architecture']} | {row['anchor_condition']} | {row['n_trials']} "
            f"| {_fmt_pct(row['followed_anchor_rate'])} | [{_fmt_pct(row['ci_low'])}, {_fmt_pct(row['ci_high'])}] |"
        )

    lines.extend(["", "## Claude dissent diagnostics", ""])
    if not claude_tables["explicit_dissent"].empty:
        lines.append("| Scope | Benchmark | Metric | Rate |")
        lines.append("|---|---|---|---|")
        for _, row in claude_tables["explicit_dissent"].iterrows():
            lines.append(
                f"| {row['scope']} | {row['benchmark']} | {row['metric']} | {_fmt_pct(row['rate'])} |"
            )

    lines.extend(["", "## Matched GPT vs Claude (debate, rep=1)", ""])
    lines.append("| Model | Metric | N | Value | 95% CI |")
    lines.append("|---|---|---|---|---|")
    for _, row in matched_table.iterrows():
        lines.append(
            f"| {row['model']} | {row['architecture']} | {row['n_trials']} "
            f"| {_fmt_pct(row['accuracy'])} | [{_fmt_pct(row['ci_low'])}, {_fmt_pct(row['ci_high'])}] |"
        )

    lines.extend(["", "## Reversal flags", ""])
    lines.append("| Comparison | GPT | Claude | Sign flip | Both null | Reversal flag |")
    lines.append("|---|---|---|---|---|---|")
    for _, row in reversals.iterrows():
        gpt_val = _fmt_pct(row["gpt_diff"]) if row["comparison"].startswith("anchor") else (
            f"{row['gpt_diff']:+.1%}" if row["gpt_diff"] is not None and not pd.isna(row["gpt_diff"]) else "—"
        )
        claude_val = _fmt_pct(row["claude_diff"]) if row["comparison"].startswith("anchor") else (
            f"{row['claude_diff']:+.1%}" if row["claude_diff"] is not None and not pd.isna(row["claude_diff"]) else "—"
        )
        lines.append(
            f"| {row['comparison']} | {gpt_val} | {claude_val} | {row['sign_flip']} "
            f"| {row['both_null']} | {row['reversal_flag']} |"
        )

    total_tokens = int(claude_df["total_tokens"].fillna(0).sum())
    lines.extend([
        "",
        "## Claude token usage (descriptive)",
        "",
        f"- Total tokens: {total_tokens:,}",
        f"- API calls (estimated): {count_api_calls_for_rows(token_rows)}",
    ])
    if cost_projection:
        lines.append(f"- Estimated USD (aborted-run calibration): ~${cost_projection['projected_usd']:.2f}")
    lines.extend([
        "- No GPT vs Claude token-efficiency comparison (out of scope).",
        "",
        "## Robustness interpretation (audit framing)",
        "",
        "- **RQ2 (DP vs SD):** both models show small DP−SD contrasts with bootstrap CIs including zero at the matched rep=1 global level.",
        "- **RQ3 (neutral anchors):** both models show rare anchor-following under wrong-anchor presentation.",
        "- **RQ1 (deliberation >> baselines):** not evaluated on Claude in this reduced run.",
        "- Aborted cost-calibration JSONL is excluded from all analyses above.",
        "",
        "## Output tables",
        "",
        f"- Claude tables: `{DEFAULT_OUT_DIR / 'claude_only' / 'tables'}`",
        f"- Matched comparison: `{DEFAULT_OUT_DIR / 'matched' / 'tables' / 'model_comparison.csv'}`",
        f"- Reversal flags: `{DEFAULT_OUT_DIR / 'matched' / 'tables' / 'reversal_flags.csv'}`",
        "",
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))


def run_study2_consolidation(
    *,
    claude_dir: Path,
    gpt_expanded_path: Path,
    out_dir: Path,
    report_path: Path,
    n_bootstrap: int,
    seed: int,
) -> dict:
    raw_rows, claude_sources = load_claude_jsonl_rows(claude_dir)
    if not raw_rows:
        raise ValueError(f"No Claude trials found under {claude_dir}")
    if len({row.get("run_kind") for row in raw_rows}) != 1:
        raise ValueError("Mixed run_kind values in Claude JSONL sources")

    log_path = claude_sources[0]
    claude_df = claude_rows_to_dataframe(raw_rows, log_path=log_path)
    gpt_discriminative = load_gpt_discriminative_subset(gpt_expanded_path)
    gpt_matched = filter_matched_debate_rep1(gpt_discriminative)

    if len(claude_df) != 210:
        raise ValueError(f"Expected 210 Claude trials, got {len(claude_df)}")
    if len(gpt_matched) != 210:
        raise ValueError(f"Expected 210 GPT matched trials, got {len(gpt_matched)}")

    claude_tables = run_claude_analyses(claude_df, out_dir, n_bootstrap=n_bootstrap, seed=seed)
    matched_table = build_matched_comparison_table(
        gpt_matched, claude_df, n_bootstrap=n_bootstrap, seed=seed,
    )
    reversals = compute_reversal_flags(
        gpt_matched, claude_df, n_bootstrap=n_bootstrap, seed=seed,
    )

    matched_dir = out_dir / "matched" / "tables"
    matched_dir.mkdir(parents=True, exist_ok=True)
    gpt_matched.to_csv(matched_dir / "gpt_matched_debate_rep1.csv", index=False)
    claude_df.to_csv(out_dir / "claude_only" / "master_trials.csv", index=False)
    gpt_discriminative.to_csv(out_dir / "matched" / "gpt_discriminative_expanded.csv", index=False)
    matched_table.to_csv(matched_dir / "model_comparison.csv", index=False)
    reversals.to_csv(matched_dir / "reversal_flags.csv", index=False)

    token_rows = [
        {**row, "architecture": normalize_analysis_architecture(row.get("architecture"))}
        for row in raw_rows
    ]
    write_study2_report(
        report_path,
        claude_sources=claude_sources,
        claude_df=claude_df,
        gpt_discriminative=gpt_discriminative,
        gpt_matched=gpt_matched,
        claude_tables=claude_tables,
        matched_table=matched_table,
        reversals=reversals,
        token_rows=token_rows,
    )

    return {
        "claude_trials": len(claude_df),
        "gpt_matched_trials": len(gpt_matched),
        "gpt_discriminative_trials": len(gpt_discriminative),
        "reversal_flags": int(reversals["reversal_flag"].sum()),
        "report_path": str(report_path),
        "out_dir": str(out_dir),
    }


def main():
    parser = argparse.ArgumentParser(description="Spec 017 Stage 4 Claude consolidation")
    parser.add_argument("--claude-dir", type=Path, default=DEFAULT_CLAUDE_DIR)
    parser.add_argument("--gpt-expanded", type=Path, default=DEFAULT_GPT_EXPANDED)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--report-path", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--n-bootstrap", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=12345)
    args = parser.parse_args()

    summary = run_study2_consolidation(
        claude_dir=args.claude_dir,
        gpt_expanded_path=args.gpt_expanded,
        out_dir=args.out_dir,
        report_path=args.report_path,
        n_bootstrap=args.n_bootstrap,
        seed=args.seed,
    )
    print("Study 2 consolidation complete.")
    for key, value in summary.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
