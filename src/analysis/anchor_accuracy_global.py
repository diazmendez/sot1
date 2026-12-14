"""Global accuracy by architecture and anchor condition, with paired contrasts vs. no_anchor.

Complements ``accuracy_by_anchor.csv`` (per-benchmark) with the global,
benchmark-stratified view reported in the paper. Uses the same trial-weighted,
stratified clustered bootstrap (seed 12345, 1000 resamples) as
``study1_statistics``.
"""
import argparse
from pathlib import Path

import pandas as pd

from src.analysis.study1_statistics import (
    ARCH_ORDER,
    cluster_bootstrap_difference_ci,
    cluster_bootstrap_rate_ci,
)

WRONG_CONDITIONS = ["private_wrong_anchor", "public_wrong_anchor"]


def build_table(df: pd.DataFrame, n_bootstrap: int, seed: int) -> pd.DataFrame:
    rows = []
    for arch in ARCH_ORDER:
        a = df[df["architecture"] == arch]
        for cond in ["no_anchor"] + WRONG_CONDITIONS:
            sub = a[a["anchor_condition"] == cond]
            lo, hi = cluster_bootstrap_rate_ci(
                sub, "is_correct", n_bootstrap=n_bootstrap, seed=seed, stratify_col="benchmark"
            )
            row = {
                "architecture": arch,
                "anchor_condition": cond,
                "n_trials": len(sub),
                "accuracy": sub["is_correct"].astype(float).mean(),
                "ci_low": lo,
                "ci_high": hi,
                "diff_vs_no_anchor": None,
                "diff_ci_low": None,
                "diff_ci_high": None,
            }
            if cond != "no_anchor":
                pair = a[a["anchor_condition"].isin(["no_anchor", cond])].copy()
                pair["_correct"] = pair["is_correct"].astype(float)
                dlo, dhi = cluster_bootstrap_difference_ci(
                    pair, "anchor_condition", "_correct", cond, "no_anchor",
                    n_bootstrap=n_bootstrap, seed=seed, stratify_col="benchmark",
                )
                base = a[a["anchor_condition"] == "no_anchor"]["is_correct"].astype(float).mean()
                row.update(
                    diff_vs_no_anchor=row["accuracy"] - base,
                    diff_ci_low=dlo,
                    diff_ci_high=dhi,
                )
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master-table", type=Path, default=Path("results/post_rerun/_build/expanded/master_trials.csv"))
    p.add_argument("--out", type=Path, default=Path("results/post_rerun/expanded/tables/accuracy_by_anchor_global.csv"))
    p.add_argument("--n-bootstrap", type=int, default=1000)
    p.add_argument("--seed", type=int, default=12345)
    args = p.parse_args()

    df = pd.read_csv(args.master_table)
    out = build_table(df, args.n_bootstrap, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out.round(4).to_csv(args.out, index=False)
    print(out.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
