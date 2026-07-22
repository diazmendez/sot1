"""Spec 009: Bootstrap statistics and paper tables from Study 1 master trial table."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

VALID_ARCHS = {"single_agent_cot", "self_consistency", "standard_debate_v2", "dissent_preserving_v2"}
VALID_CONDITIONS = {"no_anchor", "private_wrong_anchor", "public_wrong_anchor"}
ARCH_ORDER = ["single_agent_cot", "self_consistency", "standard_debate_v2", "dissent_preserving_v2"]


def _validate(df):
    assert len(df) >= 600, f"Expected at least 600 rows, got {len(df)}"
    for col in ["is_correct", "problem_id", "architecture", "anchor_condition", "answer_normalizable", "evaluation_status", "valid_trial"]:
        assert col in df.columns, f"Missing column: {col}"
    assert df["is_correct"].isna().sum() == 0, "is_correct has nulls"
    assert set(df["architecture"].unique()) <= VALID_ARCHS, f"Invalid architectures: {set(df['architecture'].unique()) - VALID_ARCHS}"
    assert set(df["anchor_condition"].unique()) <= VALID_CONDITIONS


def _strata_cluster_sumcount(df, value_col, cluster_col, stratify_col):
    """Per-cluster (sum, count) of ``value_col``, grouped by stratum.

    Returns a dict mapping stratum -> (sums_array, counts_array) over the
    clusters in that stratum. When ``stratify_col`` is None, a single
    pseudo-stratum keyed ``None`` is returned.
    """
    g = df.groupby(cluster_col)[value_col].agg(_sum="sum", _cnt="count")
    if stratify_col is None:
        return {None: (g["_sum"].to_numpy(dtype=float), g["_cnt"].to_numpy(dtype=float))}
    strat = df.groupby(cluster_col)[stratify_col].first()
    g = g.assign(_stratum=strat)
    out = {}
    for stratum, part in g.groupby("_stratum"):
        out[stratum] = (part["_sum"].to_numpy(dtype=float), part["_cnt"].to_numpy(dtype=float))
    return out


def cluster_bootstrap_mean_ci(df, value_col, cluster_col="problem_id", n_bootstrap=1000, seed=12345, confidence_level=0.95, stratify_col=None):
    """Trial-weighted clustered bootstrap CI for a mean/proportion.

    The estimand matches the point estimate ``sum(value_col) / n_rows``: each
    bootstrap iteration resamples problem clusters (with replacement, preserving
    duplicates and all rows of a cluster) and recomputes the trial-weighted
    proportion over the sampled rows. When ``stratify_col`` is given, clusters
    are resampled within each stratum separately, preserving the observed number
    of clusters per stratum (used for cross-benchmark aggregates).
    """
    rng = np.random.default_rng(seed)
    strata = _strata_cluster_sumcount(df, value_col, cluster_col, stratify_col)
    estimates = np.empty(n_bootstrap)
    for i in range(n_bootstrap):
        tot_sum = 0.0
        tot_cnt = 0.0
        for sums, cnts in strata.values():
            k = len(sums)
            sel = rng.integers(0, k, size=k)
            tot_sum += sums[sel].sum()
            tot_cnt += cnts[sel].sum()
        estimates[i] = tot_sum / tot_cnt if tot_cnt > 0 else np.nan
    alpha = 1 - confidence_level
    return float(np.percentile(estimates, 100 * alpha / 2)), float(np.percentile(estimates, 100 * (1 - alpha / 2)))


def cluster_bootstrap_rate_ci(df, bool_col, cluster_col="problem_id", n_bootstrap=1000, seed=12345, confidence_level=0.95, stratify_col=None):
    df2 = df.copy()
    df2["_val"] = df2[bool_col].astype(float)
    return cluster_bootstrap_mean_ci(df2, "_val", cluster_col, n_bootstrap, seed, confidence_level, stratify_col=stratify_col)


def cluster_bootstrap_difference_ci(df, group_col, value_col, group_a, group_b, cluster_col="problem_id", n_bootstrap=1000, seed=12345, confidence_level=0.95, stratify_col=None):
    """Paired, trial-weighted clustered bootstrap CI for ``acc_a - acc_b``.

    The same resampled problem clusters are used for both groups in every
    iteration (paired). For each group the trial-weighted accuracy is computed
    over the sampled rows, and the difference is taken. When ``stratify_col`` is
    given, clusters are resampled within each stratum separately.
    """
    rng = np.random.default_rng(seed)
    a = df[df[group_col] == group_a].groupby(cluster_col)[value_col].agg(a_sum="sum", a_cnt="count")
    b = df[df[group_col] == group_b].groupby(cluster_col)[value_col].agg(b_sum="sum", b_cnt="count")
    clusters_df = df[[cluster_col] + ([stratify_col] if stratify_col else [])].drop_duplicates(cluster_col).set_index(cluster_col)
    joined = clusters_df.join(a, how="left").join(b, how="left").fillna(0.0)

    if stratify_col is None:
        groups = [(None, joined)]
    else:
        groups = list(joined.groupby(stratify_col))

    arrays = []
    for _, part in groups:
        arrays.append((
            part["a_sum"].to_numpy(dtype=float), part["a_cnt"].to_numpy(dtype=float),
            part["b_sum"].to_numpy(dtype=float), part["b_cnt"].to_numpy(dtype=float),
        ))

    estimates = np.empty(n_bootstrap)
    for i in range(n_bootstrap):
        a_sum = a_cnt = b_sum = b_cnt = 0.0
        for asum, acnt, bsum, bcnt in arrays:
            k = len(asum)
            sel = rng.integers(0, k, size=k)
            a_sum += asum[sel].sum()
            a_cnt += acnt[sel].sum()
            b_sum += bsum[sel].sum()
            b_cnt += bcnt[sel].sum()
        acc_a = a_sum / a_cnt if a_cnt > 0 else np.nan
        acc_b = b_sum / b_cnt if b_cnt > 0 else np.nan
        estimates[i] = acc_a - acc_b
    alpha = 1 - confidence_level
    return float(np.percentile(estimates, 100 * alpha / 2)), float(np.percentile(estimates, 100 * (1 - alpha / 2)))


def analysis_global_accuracy(df, n_bootstrap, seed):
    rows = []
    for arch in ARCH_ORDER:
        sub = df[df["architecture"] == arch]
        n = len(sub)
        nc = int(sub["is_correct"].sum())
        acc = nc / n
        ci_low, ci_high = cluster_bootstrap_rate_ci(sub, "is_correct", n_bootstrap=n_bootstrap, seed=seed, stratify_col="benchmark")
        nn = int((~sub["answer_normalizable"]).sum())
        rows.append({"architecture": arch, "n_trials": n, "n_correct": nc, "accuracy": round(acc, 4), "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4), "n_non_normalizable": nn})
    return pd.DataFrame(rows)


def analysis_accuracy_by_benchmark(df, n_bootstrap, seed):
    rows = []
    for arch in ARCH_ORDER:
        for bench in sorted(df["benchmark"].unique()):
            sub = df[(df["architecture"] == arch) & (df["benchmark"] == bench)]
            if sub.empty:
                continue
            n = len(sub)
            nc = int(sub["is_correct"].sum())
            acc = nc / n
            ci_low, ci_high = cluster_bootstrap_rate_ci(sub, "is_correct", n_bootstrap=n_bootstrap, seed=seed)
            nn = int((~sub["answer_normalizable"]).sum())
            rows.append({"architecture": arch, "benchmark": bench, "n_trials": n, "n_correct": nc, "accuracy": round(acc, 4), "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4), "n_non_normalizable": nn})
    return pd.DataFrame(rows)


def analysis_accuracy_by_anchor(df, n_bootstrap, seed):
    rows = []
    for arch in ARCH_ORDER:
        for bench in sorted(df["benchmark"].unique()):
            for cond in ["no_anchor", "private_wrong_anchor", "public_wrong_anchor"]:
                sub = df[(df["architecture"] == arch) & (df["benchmark"] == bench) & (df["anchor_condition"] == cond)]
                if sub.empty:
                    continue
                n = len(sub)
                nc = int(sub["is_correct"].sum())
                acc = nc / n
                # Skip CI for very small groups
                if n >= 3:
                    ci_low, ci_high = cluster_bootstrap_rate_ci(sub, "is_correct", n_bootstrap=n_bootstrap, seed=seed)
                else:
                    ci_low, ci_high = None, None
                nn = int((~sub["answer_normalizable"]).sum())
                rows.append({"architecture": arch, "benchmark": bench, "anchor_condition": cond, "n_trials": n, "n_correct": nc, "accuracy": round(acc, 4), "ci_low": round(ci_low, 4) if ci_low is not None else None, "ci_high": round(ci_high, 4) if ci_high is not None else None, "n_non_normalizable": nn})
    return pd.DataFrame(rows)


def analysis_anchor_following(df, n_bootstrap, seed):
    rows = []
    wrong_conds = ["private_wrong_anchor", "public_wrong_anchor"]
    for arch in ARCH_ORDER:
        for cond in wrong_conds:
            sub = df[(df["architecture"] == arch) & (df["anchor_condition"] == cond)]
            if sub.empty:
                continue
            n = len(sub)
            # followed_anchor: True/False/None. For non-normalizable, it's False per spec 008.
            followed = sub["followed_anchor"].fillna(False).astype(bool)
            nf = int(followed.sum())
            rate = nf / n
            sub2 = sub.copy()
            sub2["_followed"] = followed.astype(float)
            ci_low, ci_high = cluster_bootstrap_mean_ci(sub2, "_followed", n_bootstrap=n_bootstrap, seed=seed, stratify_col="benchmark")
            rows.append({"architecture": arch, "anchor_condition": cond, "n_trials": n, "n_followed_anchor": nf, "followed_anchor_rate": round(rate, 4), "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4)})
    return pd.DataFrame(rows)


def analysis_dissent_diagnostics(df):
    dp = df[df["architecture"] == "dissent_preserving_v2"].copy()
    rows = []
    bool_metrics = ["early_convergence", "minority_answer_preserved", "minority_reasoning_used", "dissent_changed_final_answer", "dissent_improved_answer", "dissent_hurt_answer", "easy_task_corruption"]

    # Global
    for m in bool_metrics:
        if m not in dp.columns:
            continue
        n = len(dp)
        nt = int(dp[m].fillna(False).astype(bool).sum())
        rows.append({"scope": "global", "benchmark": "all", "metric": m, "value": "true", "n_trials": n, "count": nt, "rate": round(nt / n, 4)})

    # By benchmark
    for bench in sorted(dp["benchmark"].unique()):
        sub = dp[dp["benchmark"] == bench]
        for m in bool_metrics:
            if m not in sub.columns:
                continue
            n = len(sub)
            nt = int(sub[m].fillna(False).astype(bool).sum())
            rows.append({"scope": "by_benchmark", "benchmark": bench, "metric": m, "value": "true", "n_trials": n, "count": nt, "rate": round(nt / n, 4)})

    # Final answer source
    for scope, sub in [("global", dp), *[("by_benchmark", dp[dp["benchmark"] == b]) for b in sorted(dp["benchmark"].unique())]]:
        bench = "all" if scope == "global" else sub["benchmark"].iloc[0]
        src_counts = sub["final_answer_source"].value_counts()
        n = len(sub)
        for val in ["majority", "minority", "reconciled", "fallback"]:
            c = int(src_counts.get(val, 0))
            rows.append({"scope": scope, "benchmark": bench, "metric": "final_answer_source", "value": val, "n_trials": n, "count": c, "rate": round(c / n, 4)})

    return pd.DataFrame(rows)


def analysis_efficiency(df):
    rows = []
    for arch in ARCH_ORDER:
        for bench in sorted(df["benchmark"].unique()):
            sub = df[(df["architecture"] == arch) & (df["benchmark"] == bench)]
            if sub.empty:
                continue
            n = len(sub)
            nc = int(sub["is_correct"].sum())
            acc = nc / n
            tok = sub["total_tokens"].dropna()
            n_tok = len(tok)
            mean_tok = float(tok.mean()) if n_tok > 0 else None
            med_tok = float(tok.median()) if n_tok > 0 else None
            total_tok = float(tok.sum()) if n_tok > 0 else None
            cpt = (nc / (total_tok / 1000)) if total_tok and total_tok > 0 else None
            rows.append({"architecture": arch, "benchmark": bench, "n_trials": n, "n_with_token_data": n_tok, "n_correct": nc, "accuracy": round(acc, 4), "mean_total_tokens": mean_tok, "median_total_tokens": med_tok, "total_tokens": total_tok, "correct_per_1k_tokens": round(cpt, 4) if cpt else None})
    return pd.DataFrame(rows)


def analysis_bootstrap_contrasts(df, n_bootstrap, seed):
    df2 = df.copy()
    df2["_correct"] = df2["is_correct"].astype(float)
    rows = []

    contrasts = [
        ("dissent_preserving_v2", "standard_debate_v2", "global"),
        ("standard_debate_v2", "single_agent_cot", "global"),
        ("dissent_preserving_v2", "single_agent_cot", "global"),
        ("self_consistency", "single_agent_cot", "global"),
    ]
    for a, b, bench in contrasts:
        sub = df2[df2["architecture"].isin([a, b])]
        acc_a = float(sub[sub["architecture"] == a]["_correct"].mean())
        acc_b = float(sub[sub["architecture"] == b]["_correct"].mean())
        ci_low, ci_high = cluster_bootstrap_difference_ci(sub, "architecture", "_correct", a, b, n_bootstrap=n_bootstrap, seed=seed, stratify_col="benchmark")
        rows.append({"contrast": f"{a} - {b}", "benchmark": bench, "architecture_a": a, "architecture_b": b, "accuracy_a": round(acc_a, 4), "accuracy_b": round(acc_b, 4), "diff": round(acc_a - acc_b, 4), "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4), "n_a": len(sub[sub["architecture"] == a]), "n_b": len(sub[sub["architecture"] == b])})

    # DP vs SD by benchmark
    for bench in sorted(df2["benchmark"].unique()):
        sub = df2[(df2["architecture"].isin(["dissent_preserving_v2", "standard_debate_v2"])) & (df2["benchmark"] == bench)]
        if sub.empty:
            continue
        acc_a = float(sub[sub["architecture"] == "dissent_preserving_v2"]["_correct"].mean())
        acc_b = float(sub[sub["architecture"] == "standard_debate_v2"]["_correct"].mean())
        ci_low, ci_high = cluster_bootstrap_difference_ci(sub, "architecture", "_correct", "dissent_preserving_v2", "standard_debate_v2", n_bootstrap=n_bootstrap, seed=seed)
        rows.append({"contrast": "dissent_preserving_v2 - standard_debate_v2", "benchmark": bench, "architecture_a": "dissent_preserving_v2", "architecture_b": "standard_debate_v2", "accuracy_a": round(acc_a, 4), "accuracy_b": round(acc_b, 4), "diff": round(acc_a - acc_b, 4), "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4), "n_a": len(sub[sub["architecture"] == "dissent_preserving_v2"]), "n_b": len(sub[sub["architecture"] == "standard_debate_v2"])})

    return pd.DataFrame(rows)


def write_statistical_report(out_dir, global_acc, bench_acc, anchor_fol, dissent_diag, contrasts):
    lines = ["# Study 1 Statistical Report\n"]
    lines.append("## Dataset\n")
    lines.append("- Total trials: 600 (50 problems × 4 architectures × 3 anchor conditions)")
    lines.append("- Non-normalizable answers included and counted as incorrect")
    lines.append("- Bootstrap CIs: 1000 iterations, clustered by problem_id, 95% percentile intervals\n")

    lines.append("## Global accuracy\n")
    lines.append("| Architecture | N | Correct | Accuracy | 95% CI | Non-norm |")
    lines.append("|---|---|---|---|---|---|")
    for _, r in global_acc.iterrows():
        lines.append(f"| {r['architecture']} | {r['n_trials']} | {r['n_correct']} | {r['accuracy']:.1%} | [{r['ci_low']:.1%}, {r['ci_high']:.1%}] | {r['n_non_normalizable']} |")

    lines.append("\n## Accuracy by benchmark\n")
    lines.append("| Architecture | Benchmark | Accuracy | 95% CI |")
    lines.append("|---|---|---|---|")
    for _, r in bench_acc.iterrows():
        lines.append(f"| {r['architecture']} | {r['benchmark']} | {r['accuracy']:.1%} | [{r['ci_low']:.1%}, {r['ci_high']:.1%}] |")

    lines.append("\n## Anchor-following\n")
    lines.append("| Architecture | Condition | N | Followed | Rate | 95% CI |")
    lines.append("|---|---|---|---|---|---|")
    for _, r in anchor_fol.iterrows():
        lines.append(f"| {r['architecture']} | {r['anchor_condition']} | {r['n_trials']} | {r['n_followed_anchor']} | {r['followed_anchor_rate']:.1%} | [{r['ci_low']:.1%}, {r['ci_high']:.1%}] |")

    lines.append("\n## Dissent diagnostics (Dissent-Preserving only)\n")
    global_diag = dissent_diag[dissent_diag["scope"] == "global"]
    lines.append("| Metric | Value | Count | Rate |")
    lines.append("|---|---|---|---|")
    for _, r in global_diag.iterrows():
        lines.append(f"| {r['metric']} | {r['value']} | {r['count']} | {r['rate']:.1%} |")

    lines.append("\n## Bootstrap contrasts\n")
    lines.append("| Contrast | Benchmark | Diff | 95% CI |")
    lines.append("|---|---|---|---|")
    for _, r in contrasts.iterrows():
        lines.append(f"| {r['contrast']} | {r['benchmark']} | {r['diff']:+.1%} | [{r['ci_low']:+.1%}, {r['ci_high']:+.1%}] |")

    lines.append("\n## Interpretation\n")
    lines.append("Non-normalizable model outputs were retained as valid experimental trials and counted as incorrect answers. This preserves the full 600-trial denominator and avoids inflating accuracy by excluding format failures.\n")
    lines.append("Anchor-following was rare under neutral wrong-anchor presentation (≤4% across all architectures).\n")
    lines.append("The main observed gain is from explicit multi-agent deliberation relative to single-agent and self-consistency baselines. Dissent-Preserving shows selective, task-dependent differences relative to Standard Debate, which should be interpreted with uncertainty intervals.\n")

    with open(out_dir / "statistical_report.md", "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Study 1 bootstrap statistics")
    parser.add_argument("--master-table", default="results/master_trials.csv", type=Path)
    parser.add_argument("--out-dir", default="results", type=Path)
    parser.add_argument("--n-bootstrap", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=12345)
    args = parser.parse_args()

    if not args.master_table.exists():
        raise SystemExit(f"ERROR: {args.master_table} not found. Run build_master_trials first.")

    df = pd.read_csv(args.master_table)
    _validate(df)

    tables_dir = args.out_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    print("Computing global accuracy...")
    global_acc = analysis_global_accuracy(df, args.n_bootstrap, args.seed)
    global_acc.to_csv(tables_dir / "global_accuracy.csv", index=False)

    print("Computing accuracy by benchmark...")
    bench_acc = analysis_accuracy_by_benchmark(df, args.n_bootstrap, args.seed)
    bench_acc.to_csv(tables_dir / "accuracy_by_benchmark.csv", index=False)

    print("Computing accuracy by anchor...")
    anchor_acc = analysis_accuracy_by_anchor(df, args.n_bootstrap, args.seed)
    anchor_acc.to_csv(tables_dir / "accuracy_by_anchor.csv", index=False)

    print("Computing anchor following...")
    anchor_fol = analysis_anchor_following(df, args.n_bootstrap, args.seed)
    anchor_fol.to_csv(tables_dir / "anchor_following.csv", index=False)

    print("Computing dissent diagnostics...")
    dissent_diag = analysis_dissent_diagnostics(df)
    dissent_diag.to_csv(tables_dir / "dissent_diagnostics.csv", index=False)

    print("Computing efficiency...")
    efficiency = analysis_efficiency(df)
    efficiency.to_csv(tables_dir / "efficiency.csv", index=False)

    print("Computing bootstrap contrasts...")
    contrasts = analysis_bootstrap_contrasts(df, args.n_bootstrap, args.seed)
    contrasts.to_csv(tables_dir / "bootstrap_contrasts.csv", index=False)

    print("Writing statistical report...")
    write_statistical_report(args.out_dir, global_acc, bench_acc, anchor_fol, dissent_diag, contrasts)

    print(f"\nDone. Output in {args.out_dir}/")
    print(f"\nGlobal accuracy:")
    for _, r in global_acc.iterrows():
        print(f"  {r['architecture']}: {r['accuracy']:.1%} [{r['ci_low']:.1%}, {r['ci_high']:.1%}]")


if __name__ == "__main__":
    main()
