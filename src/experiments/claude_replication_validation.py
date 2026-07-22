"""Validation and reporting for Spec 017 Claude replication logs."""
import json
from collections import Counter
from pathlib import Path

FULL_RUN_API_CALLS = 7875
FULL_REPORT_PATH = "docs/runs/study2_claude_replication_full_001.md"
REDUCED_REPORT_PATH = "docs/runs/study2_claude_replication_reduced_main_contrast_001.md"

# Calibration from aborted 176-trial partial run (cost-calibration only; not scientific data).
ABORTED_CALIBRATION_API_CALLS = 1077
ABORTED_CALIBRATION_TOTAL_TOKENS = 1_748_601
ABORTED_CALIBRATION_USD = 5.0

RUNNER_TO_ANALYSIS_ARCH = {
    "single_agent": "single_agent_cot",
    "self_consistency": "self_consistency",
    "standard_debate": "standard_debate_v2",
    "dissent_preserving": "dissent_preserving_v2",
}

ANALYSIS_ARCH_ORDER = [
    "single_agent_cot",
    "self_consistency",
    "standard_debate_v2",
    "dissent_preserving_v2",
]

ARCHITECTURE_CALLS_PER_TRIAL = {
    "single_agent_cot": 1,
    "single_agent": 1,
    "self_consistency": 3,
    "standard_debate_v2": 9,
    "standard_debate": 9,
    "dissent_preserving_v2": 12,
    "dissent_preserving": 12,
}


def calls_per_trial_for_architecture(architecture: str | None) -> int:
    """Map analysis or runner architecture labels to API calls per trial."""
    return ARCHITECTURE_CALLS_PER_TRIAL.get(architecture or "", 1)


def count_api_calls_for_rows(rows: list[dict]) -> int:
    return sum(calls_per_trial_for_architecture(row.get("architecture")) for row in rows)


def project_cost_from_aborted_calibration(estimated_api_calls: int) -> dict | None:
    """Project tokens and USD from the aborted partial-run calibration."""
    if estimated_api_calls <= 0 or ABORTED_CALIBRATION_API_CALLS <= 0:
        return None
    avg_tokens_per_call = ABORTED_CALIBRATION_TOTAL_TOKENS / ABORTED_CALIBRATION_API_CALLS
    usd_per_call = ABORTED_CALIBRATION_USD / ABORTED_CALIBRATION_API_CALLS
    return {
        "calibration_api_calls": ABORTED_CALIBRATION_API_CALLS,
        "calibration_total_tokens": ABORTED_CALIBRATION_TOTAL_TOKENS,
        "calibration_usd": ABORTED_CALIBRATION_USD,
        "avg_tokens_per_call": avg_tokens_per_call,
        "projected_tokens": int(avg_tokens_per_call * estimated_api_calls),
        "projected_usd": usd_per_call * estimated_api_calls,
    }


def load_jsonl_rows(path: Path) -> tuple[list[dict], int]:
    rows: list[dict] = []
    malformed = 0
    with open(path) as handle:
        for line_no, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                rows.append(json.loads(stripped))
            except json.JSONDecodeError as exc:
                malformed += 1
                rows.append({"_malformed": True, "_line_no": line_no, "_error": str(exc)})
    return rows, malformed


def validate_claude_log(
    path: Path,
    *,
    expected_trials: int,
    spec_id: str,
    run_kind: str,
    provider: str,
    model: str,
    model_label: str,
) -> dict:
    rows, malformed = load_jsonl_rows(path)
    valid_rows = [row for row in rows if not row.get("_malformed")]

    missing_provider = []
    missing_model = []
    missing_model_label = []
    missing_spec_id = []
    missing_run_kind = []
    missing_structured_output_path = []
    missing_normalizable = []
    missing_is_correct = []
    token_missing = []
    token_non_positive = []
    structured_paths: list[str] = []

    for row in valid_rows:
        if row.get("provider") != provider:
            missing_provider.append(row.get("trial_id"))
        if row.get("model") != model:
            missing_model.append(row.get("trial_id"))
        if row.get("model_label") != model_label:
            missing_model_label.append(row.get("trial_id"))
        if row.get("spec_id") != spec_id:
            missing_spec_id.append(row.get("trial_id"))
        if row.get("run_kind") != run_kind:
            missing_run_kind.append(row.get("trial_id"))

        path_value = row.get("structured_output_path") or row.get("metadata", {}).get("structured_output_path")
        if not path_value:
            missing_structured_output_path.append(row.get("trial_id"))
        else:
            structured_paths.append(path_value)

        if "normalizable" not in row:
            missing_normalizable.append(row.get("trial_id"))
        if "is_correct" not in row:
            missing_is_correct.append(row.get("trial_id"))

        token_usage = row.get("metadata", {}).get("token_usage", {})
        if not token_usage.get("token_usage_available"):
            token_missing.append(row.get("trial_id"))
        else:
            input_tokens = token_usage.get("total_input_tokens")
            output_tokens = token_usage.get("total_output_tokens")
            if not input_tokens or not output_tokens or input_tokens <= 0 or output_tokens <= 0:
                token_non_positive.append(row.get("trial_id"))

    total_input = sum(
        row.get("metadata", {}).get("token_usage", {}).get("total_input_tokens") or 0
        for row in valid_rows
    )
    total_output = sum(
        row.get("metadata", {}).get("token_usage", {}).get("total_output_tokens") or 0
        for row in valid_rows
    )
    total_tokens = sum(
        row.get("metadata", {}).get("token_usage", {}).get("total_tokens") or 0
        for row in valid_rows
    )
    api_calls = count_api_calls_for_rows(valid_rows)
    avg_tokens_per_call = (total_tokens / api_calls) if api_calls else None
    projected_full_tokens = (
        int(avg_tokens_per_call * FULL_RUN_API_CALLS) if avg_tokens_per_call is not None else None
    )

    checks = {
        "trial_count_ok": len(valid_rows) == expected_trials,
        "no_malformed_rows": malformed == 0,
        "provider_metadata_ok": len(missing_provider) == 0,
        "model_metadata_ok": len(missing_model) == 0,
        "model_label_metadata_ok": len(missing_model_label) == 0,
        "spec_id_metadata_ok": len(missing_spec_id) == 0,
        "run_kind_metadata_ok": len(missing_run_kind) == 0,
        "structured_output_path_ok": len(missing_structured_output_path) == 0,
        "normalizable_field_ok": len(missing_normalizable) == 0,
        "is_correct_field_ok": len(missing_is_correct) == 0,
        "token_coverage_ok": len(token_missing) == 0,
        "token_counts_positive_ok": len(token_non_positive) == 0,
    }

    return {
        "path": str(path),
        "expected_trials": expected_trials,
        "actual_trials": len(valid_rows),
        "malformed_rows": malformed,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "structured_output_path_distribution": dict(Counter(structured_paths)),
        "token_summary": {
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_tokens": total_tokens,
            "observed_api_calls": api_calls,
            "estimated_api_calls": api_calls,
            "avg_tokens_per_call": avg_tokens_per_call,
            "projected_full_run_tokens": projected_full_tokens,
            "projected_full_run_api_calls": FULL_RUN_API_CALLS,
        },
        "failures": {
            "missing_provider": missing_provider,
            "missing_model": missing_model,
            "missing_model_label": missing_model_label,
            "missing_spec_id": missing_spec_id,
            "missing_run_kind": missing_run_kind,
            "missing_structured_output_path": missing_structured_output_path,
            "missing_normalizable": missing_normalizable,
            "missing_is_correct": missing_is_correct,
            "token_missing": token_missing,
            "token_non_positive": token_non_positive,
        },
    }


def format_validation_report(validation: dict) -> str:
    lines = [
        "# Study 2 Claude Replication — Canary Validation",
        "",
        f"- Log path: `{validation['path']}`",
        f"- Trials: {validation['actual_trials']}/{validation['expected_trials']}",
        f"- Malformed JSONL rows: {validation['malformed_rows']}",
        f"- All checks passed: **{validation['all_checks_passed']}**",
        "",
        "## Checklist",
        "",
    ]
    for name, passed in validation["checks"].items():
        status = "PASS" if passed else "FAIL"
        lines.append(f"- {name}: {status}")

    lines.extend([
        "",
        "## Structured output path distribution",
        "",
        "```json",
        json.dumps(validation["structured_output_path_distribution"], indent=2),
        "```",
        "",
        "## Token summary",
        "",
    ])
    for key, value in validation["token_summary"].items():
        lines.append(f"- {key}: {value}")

    lines.extend([
        "",
        "## Full-run projection",
        "",
        f"- Projected tokens for {FULL_RUN_API_CALLS} API calls: "
        f"{validation['token_summary']['projected_full_run_tokens']}",
        "- Cost estimate: multiply projected tokens by current Anthropic Haiku 4.5 pricing.",
        "",
        "## Canary exclusion",
        "",
        "- `run_kind=canary` rows must be excluded from all main Study 2 analyses.",
        "",
    ])
    return "\n".join(lines) + "\n"


def normalize_analysis_architecture(architecture: str | None) -> str:
    if not architecture:
        return "unknown"
    return RUNNER_TO_ANALYSIS_ARCH.get(architecture, architecture)


def analyze_claude_replication_log(rows: list[dict], *, n_bootstrap: int = 1000, seed: int = 12345) -> dict:
    import pandas as pd

    from src.analysis.study1_statistics import (
        cluster_bootstrap_difference_ci,
        cluster_bootstrap_rate_ci,
    )

    df = pd.DataFrame(rows)
    df["architecture_v2"] = df["architecture"].map(normalize_analysis_architecture)
    df["is_correct_bool"] = df["is_correct"].astype("boolean")
    df["followed_anchor_bool"] = df["followed_anchor"].fillna(False).astype(bool)

    def _acc_table(group_cols: list[str]) -> list[dict]:
        out = []
        grouped = df.groupby(group_cols, dropna=False)
        for keys, sub in grouped:
            if not isinstance(keys, tuple):
                keys = (keys,)
            n = len(sub)
            acc = float(sub["is_correct_bool"].mean()) if n else float("nan")
            ci_low, ci_high = cluster_bootstrap_rate_ci(
                sub.assign(is_correct_bool=sub["is_correct_bool"].astype(float)),
                "is_correct_bool",
                n_bootstrap=n_bootstrap,
                seed=seed,
                stratify_col="benchmark" if "benchmark" not in group_cols else None,
            )
            row = {col: key for col, key in zip(group_cols, keys)}
            row.update({
                "n": n,
                "accuracy": acc,
                "ci_low": ci_low,
                "ci_high": ci_high,
            })
            out.append(row)
        return out

    global_acc = _acc_table(["architecture_v2"])
    by_benchmark = _acc_table(["architecture_v2", "benchmark"])
    by_anchor = _acc_table(["architecture_v2", "anchor_condition"])

    anchor_follow = []
    for arch in ANALYSIS_ARCH_ORDER:
        sub = df[df["architecture_v2"] == arch]
        if sub.empty:
            continue
        rate = float(sub["followed_anchor_bool"].mean())
        ci_low, ci_high = cluster_bootstrap_rate_ci(
            sub.assign(followed_anchor_bool=sub["followed_anchor_bool"].astype(float)),
            "followed_anchor_bool",
            n_bootstrap=n_bootstrap,
            seed=seed,
        )
        anchor_follow.append({
            "architecture_v2": arch,
            "n": len(sub),
            "anchor_follow_rate": rate,
            "ci_low": ci_low,
            "ci_high": ci_high,
        })

    contrasts = []
    for benchmark in sorted(df["benchmark"].dropna().unique()):
        sub = df[df["benchmark"] == benchmark]
        if sub.empty:
            continue
        for metric_name, group_a, group_b in [
            ("dp_minus_standard_global", "dissent_preserving_v2", "standard_debate_v2"),
        ]:
            a = sub[sub["architecture_v2"] == group_a]
            b = sub[sub["architecture_v2"] == group_b]
            if a.empty or b.empty:
                continue
            diff = float(a["is_correct_bool"].mean() - b["is_correct_bool"].mean())
            ci_low, ci_high = cluster_bootstrap_difference_ci(
                sub.assign(is_correct_bool=sub["is_correct_bool"].astype(float)),
                "architecture_v2",
                "is_correct_bool",
                group_a,
                group_b,
                n_bootstrap=n_bootstrap,
                seed=seed,
            )
            contrasts.append({
                "benchmark": benchmark,
                "contrast": metric_name,
                "difference": diff,
                "ci_low": ci_low,
                "ci_high": ci_high,
            })

    sub_all = df
    if not sub_all.empty:
        diff = float(
            sub_all.loc[sub_all["architecture_v2"] == "dissent_preserving_v2", "is_correct_bool"].mean()
            - sub_all.loc[sub_all["architecture_v2"] == "standard_debate_v2", "is_correct_bool"].mean()
        )
        ci_low, ci_high = cluster_bootstrap_difference_ci(
            sub_all.assign(is_correct_bool=sub_all["is_correct_bool"].astype(float)),
            "architecture_v2",
            "is_correct_bool",
            "dissent_preserving_v2",
            "standard_debate_v2",
            n_bootstrap=n_bootstrap,
            seed=seed,
            stratify_col="benchmark",
        )
        contrasts.insert(0, {
            "benchmark": "all",
            "contrast": "dp_minus_standard_global",
            "difference": diff,
            "ci_low": ci_low,
            "ci_high": ci_high,
        })

    return {
        "global_accuracy": global_acc,
        "accuracy_by_benchmark": by_benchmark,
        "accuracy_by_anchor": by_anchor,
        "anchor_following": anchor_follow,
        "contrasts": contrasts,
    }


def _format_acc_rows(rows: list[dict], key_fields: list[str]) -> list[str]:
    lines = []
    for row in rows:
        label = ", ".join(f"{field}={row[field]}" for field in key_fields)
        lines.append(
            f"- {label}: n={row['n']}, accuracy={row['accuracy']:.1%} "
            f"[{row['ci_low']:.1%}, {row['ci_high']:.1%}]"
        )
    return lines


def format_full_replication_report(plan: dict, validation: dict, analysis: dict) -> str:
    lines = [
        "# Study 2 Claude Replication — Full Run 001",
        "",
        f"- Date: {plan['created_at']}",
        f"- Spec: `{plan['spec_id']}`",
        f"- Run kind: `{plan['run_kind']}`",
        f"- Provider: `{plan['provider']}`",
        f"- Model: `{plan['model']}`",
        f"- Model label: `{plan['model_label']}`",
        f"- Output directory: `{plan['output_directory']}`",
        f"- Log path: `{validation['path']}`",
        f"- Expected trials: {plan['expected_trial_count']}",
        f"- Observed trials: {validation['actual_trials']}",
        f"- Estimated API calls: {plan['estimated_api_calls']}",
        "",
        "## Validation",
        "",
        f"- All checks passed: **{validation['all_checks_passed']}**",
        f"- Malformed JSONL rows: {validation['malformed_rows']}",
        "",
        "### Checklist",
        "",
    ]
    for name, passed in validation["checks"].items():
        lines.append(f"- {name}: {'PASS' if passed else 'FAIL'}")

    lines.extend([
        "",
        "### Structured output path distribution",
        "",
        "```json",
        json.dumps(validation["structured_output_path_distribution"], indent=2),
        "```",
        "",
        "## Token summary",
        "",
    ])
    for key, value in validation["token_summary"].items():
        lines.append(f"- {key}: {value}")
    lines.extend([
        "",
        "- Cost estimate: multiply total_tokens by current Anthropic Haiku 4.5 pricing.",
        "",
        "## Accuracy by architecture",
        "",
    ])
    lines.extend(_format_acc_rows(analysis["global_accuracy"], ["architecture_v2"]))
    lines.extend(["", "## Accuracy by architecture and benchmark", ""])
    lines.extend(_format_acc_rows(analysis["accuracy_by_benchmark"], ["architecture_v2", "benchmark"]))
    lines.extend(["", "## Accuracy by architecture and anchor condition", ""])
    lines.extend(_format_acc_rows(analysis["accuracy_by_anchor"], ["architecture_v2", "anchor_condition"]))
    lines.extend(["", "## Anchor-following rates", ""])
    for row in analysis["anchor_following"]:
        lines.append(
            f"- {row['architecture_v2']}: n={row['n']}, rate={row['anchor_follow_rate']:.1%} "
            f"[{row['ci_low']:.1%}, {row['ci_high']:.1%}]"
        )
    lines.extend(["", "## Dissent-Preserving vs Standard Debate", ""])
    for row in analysis["contrasts"]:
        lines.append(
            f"- benchmark={row['benchmark']}: difference={row['difference']:+.1%} "
            f"[{row['ci_low']:+.1%}, {row['ci_high']:+.1%}]"
        )
    lines.extend([
        "",
        "## Exclusions",
        "",
        "- Canary rows (`run_kind=canary`) are excluded from this full-run analysis.",
        "",
    ])
    return "\n".join(lines) + "\n"


def format_reduced_replication_report(plan: dict, validation: dict, analysis: dict) -> str:
    cost_projection = project_cost_from_aborted_calibration(plan["estimated_api_calls"])
    lines = [
        "# Study 2 Claude Replication — Reduced Main-Contrast Run 001",
        "",
        f"- Date: {plan['created_at']}",
        f"- Spec: `{plan['spec_id']}`",
        f"- Run kind: `{plan['run_kind']}`",
        f"- Provider: `{plan['provider']}`",
        f"- Model: `{plan['model']}`",
        f"- Model label: `{plan['model_label']}`",
        f"- Output directory: `{plan['output_directory']}`",
        f"- Log path: `{validation['path']}`",
        f"- Expected trials: {plan['expected_trial_count']}",
        f"- Observed trials: {validation['actual_trials']}",
        f"- Estimated API calls: {plan['estimated_api_calls']}",
        f"- Architectures: {', '.join(plan['architectures'])}",
        f"- Repetitions: {plan['repetitions']}",
        "",
        "## Validation",
        "",
        f"- All checks passed: **{validation['all_checks_passed']}**",
        f"- Malformed JSONL rows: {validation['malformed_rows']}",
        "",
        "### Checklist",
        "",
    ]
    for name, passed in validation["checks"].items():
        lines.append(f"- {name}: {'PASS' if passed else 'FAIL'}")

    lines.extend([
        "",
        "### Structured output path distribution",
        "",
        "```json",
        json.dumps(validation["structured_output_path_distribution"], indent=2),
        "```",
        "",
        "## Token summary",
        "",
    ])
    for key, value in validation["token_summary"].items():
        lines.append(f"- {key}: {value}")

    if cost_projection:
        lines.extend([
            "",
            "## Cost projection (aborted-run calibration)",
            "",
            f"- Calibration source: {cost_projection['calibration_api_calls']} API calls, "
            f"{cost_projection['calibration_total_tokens']:,} tokens, "
            f"~${cost_projection['calibration_usd']:.2f} USD",
            f"- Projected tokens for this run: {cost_projection['projected_tokens']:,}",
            f"- Projected USD for this run: ~${cost_projection['projected_usd']:.2f}",
            "- Note: calibration from aborted cost-calibration JSONL; not used as scientific data.",
            "",
        ])

    lines.extend([
        "## Accuracy by architecture",
        "",
    ])
    lines.extend(_format_acc_rows(analysis["global_accuracy"], ["architecture_v2"]))
    lines.extend(["", "## Accuracy by architecture and benchmark", ""])
    lines.extend(_format_acc_rows(analysis["accuracy_by_benchmark"], ["architecture_v2", "benchmark"]))
    lines.extend(["", "## Accuracy by architecture and anchor condition", ""])
    lines.extend(_format_acc_rows(analysis["accuracy_by_anchor"], ["architecture_v2", "anchor_condition"]))
    lines.extend(["", "## Anchor-following rates", ""])
    for row in analysis["anchor_following"]:
        lines.append(
            f"- {row['architecture_v2']}: n={row['n']}, rate={row['anchor_follow_rate']:.1%} "
            f"[{row['ci_low']:.1%}, {row['ci_high']:.1%}]"
        )
    lines.extend(["", "## Dissent-Preserving vs Standard Debate", ""])
    for row in analysis["contrasts"]:
        lines.append(
            f"- benchmark={row['benchmark']}: difference={row['difference']:+.1%} "
            f"[{row['ci_low']:+.1%}, {row['ci_high']:+.1%}]"
        )
    lines.extend([
        "",
        "## Exclusions",
        "",
        "- Canary rows (`run_kind=canary`) are excluded from this analysis.",
        "- Aborted cost-calibration rows are excluded from this analysis.",
        "",
    ])
    return "\n".join(lines) + "\n"
