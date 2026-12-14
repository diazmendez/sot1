"""Spec 018: Offline decomposition of the deliberation gain.

Re-analysis of the committed trial logs only. No model calls are made.

The module answers four questions from data already logged:

1. Voting vs. interaction (Choi et al. style decomposition). Standard Debate and
   Dissent-Preserving both start from three independent round-1 solver answers.
   Aggregating those round-1 answers with exactly the rule used by the runners
   (majority over normalized answers, else highest confidence, else first)
   gives a "first-pass vote" accuracy. The difference between the final answer
   and the first-pass vote isolates what interaction adds on top of voting.
2. Verifier-aided aggregation on Countdown. A Countdown answer can be checked
   from the problem statement alone (given numbers and target), so selecting a
   valid candidate requires no ground truth. We report the accuracy obtained by
   selecting any valid first-pass final answer, and any valid expression that
   appears in the first-pass reasoning text.
3. Answer/reasoning mismatch on Countdown. The structured-output schemas place
   the answer field before ``main_reason``; we count first-pass outputs whose
   committed answer is wrong while their own reasoning text contains a valid
   solution.
4. Token cost ratios between architectures (focal reruns and Claude run).

In addition, the wrong-anchor rationales are screened with a transparent
lexical rule for statements that disclose the anchor's own error.

Confidence intervals use the repository's clustered bootstrap
(``src.analysis.study1_statistics``; problems as clusters, seed 12345,
1000 resamples, stratified by benchmark for multi-benchmark scopes).
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Optional

import numpy as np
import pandas as pd

from src.analysis.build_master_trials import CLEAN_RUNS
from src.analysis.study1_statistics import (
    cluster_bootstrap_difference_ci,
    cluster_bootstrap_rate_ci,
)
from src.normalizers.countdown import normalize_countdown_answer
from src.normalizers.dispatch import normalize_problem_answer
from src.schemas.problem import Problem

DEFAULT_PROBLEMS = Path("data/processed/pilot_problems.jsonl")
DEFAULT_ANCHORS = Path("data/anchors/accepted_anchors.jsonl")
DEFAULT_FOCAL_DIR = Path("data/runs/study1_focal_reruns")
DEFAULT_CLAUDE_DIR = Path("data/runs/study2_claude_replication_reduced_main_contrast")
DEFAULT_OUT_DIR = Path("results/offline_decomposition")

N_BOOTSTRAP = 1000
SEED = 12345

ARCH_CANON = {
    "single_agent_cot": "single_agent_cot",
    "self_consistency": "self_consistency",
    "standard_debate": "standard_debate_v2",
    "standard_debate_v2": "standard_debate_v2",
    "dissent_preserving": "dissent_preserving_v2",
    "dissent_preserving_v2": "dissent_preserving_v2",
}
ARCH_PREFIX = {
    "single_agent_cot": "cot",
    "self_consistency": "sc",
    "standard_debate_v2": "sd",
    "dissent_preserving_v2": "dp",
}
DISCRIMINATIVE = ("countdown", "knight_knave")
VALID_CONDITIONS = {"no_anchor", "private_wrong_anchor", "public_wrong_anchor"}


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def load_problems(path: Path = DEFAULT_PROBLEMS) -> dict[str, Problem]:
    problems: dict[str, Problem] = {}
    with open(path) as f:
        for line in f:
            if line.strip():
                p = Problem(**json.loads(line))
                problems[p.problem_id] = p
    return problems


def _read_jsonl(path: Path) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def iter_raw_trials(
    focal_dir: Path = DEFAULT_FOCAL_DIR,
    claude_dir: Path = DEFAULT_CLAUDE_DIR,
) -> Iterable[tuple[str, dict]]:
    """Yield ``(source, trial)`` for every trial used in the paper.

    Sources: ``original`` (Study 1, repetition 1, the same files as the master
    table builder), ``focal`` (focal reruns, repetitions 2-3) and ``claude``
    (Claude Haiku 4.5 reduced main-contrast replication).
    """
    for log_path in CLEAN_RUNS:
        for t in _read_jsonl(Path(log_path)):
            yield "original", t
    for path in sorted(Path(focal_dir).glob("*.jsonl")):
        for t in _read_jsonl(path):
            yield "focal", t
    for path in sorted(Path(claude_dir).glob("*.jsonl")):
        for t in _read_jsonl(path):
            yield "claude", t


# ---------------------------------------------------------------------------
# Answer handling
# ---------------------------------------------------------------------------

def first_pass_outputs(outputs: list[dict]) -> list[dict]:
    """Independent first-pass outputs of a trial.

    Single-agent and self-consistency outputs carry no ``round`` key: all of
    them are independent first passes. For the debate architectures, the
    round-1 solver outputs are the independent first passes.
    """
    outputs = [o for o in (outputs or []) if isinstance(o, dict)]
    if any("round" in o for o in outputs):
        return [o for o in outputs if o.get("round") == 1 and "solver" in o]
    return outputs


def output_answer(benchmark: str, output: dict) -> Optional[dict]:
    """Convert a first-pass structured output into the runners' answer format."""
    if benchmark == "countdown":
        expr = output.get("final_expression")
        return {"final_expression": expr} if expr else None
    if benchmark in ("bbh_logical_deduction", "bbh_web_of_lies"):
        val = output.get("final_answer")
        return {"final_answer": val} if val is not None else None
    if benchmark == "knight_knave":
        mapping = output.get("final_mapping")
        if isinstance(mapping, list):
            mapping = {
                a.get("character"): a.get("role")
                for a in mapping
                if isinstance(a, dict) and a.get("character")
            }
        return {"final_mapping": mapping} if isinstance(mapping, dict) and mapping else None
    return None


def is_correct_answer(problem: Problem, answer: Optional[dict]) -> bool:
    if answer is None:
        return False
    return bool(normalize_problem_answer(problem, answer).is_correct)


def aggregate_like_runners(problem: Problem, candidates: list[tuple[Optional[dict], float]]) -> Optional[dict]:
    """Aggregate answers with the rule used by self-consistency and Standard Debate.

    Majority over normalized answers when one answer appears at least twice,
    otherwise the highest-confidence normalizable answer, otherwise the first
    answer. Mirrors ``src/runners/self_consistency.py`` and the round-3
    aggregation in ``src/runners/standard_debate.py`` (ties resolved by order).
    """
    present = [(a, c) for a, c in candidates if a is not None]
    if not present:
        return None
    normalized = [(a, c, normalize_problem_answer(problem, a)) for a, c in present]
    ok = [x for x in normalized if x[2].normalizable]
    if len(ok) >= 2:
        counts: Counter = Counter()
        first: dict[str, Any] = {}
        for a, c, r in ok:
            key = repr(r.normalized_answer)
            counts[key] += 1
            first.setdefault(key, a)
        key, n = counts.most_common(1)[0]
        if n >= 2:
            return first[key]
        return max(ok, key=lambda x: x[1])[0]
    if ok:
        return max(ok, key=lambda x: x[1])[0]
    return present[0][0]


_SPAN_RE = re.compile(r"[0-9(][0-9\s+\-*/()×÷−]*[0-9)]")
_INT_RE = re.compile(r"\d+")
_MAX_SPAN = 120


def _clean_expression(s: str) -> str:
    return s.replace("×", "*").replace("÷", "/").replace("−", "-").strip()


def find_valid_countdown_expression(text: Optional[str], target: int, numbers: list[int]) -> Optional[str]:
    """Return an expression in ``text`` that solves the Countdown instance, if any.

    Scans arithmetic-looking spans and every contiguous sub-span of them. A
    sub-span counts only if the repository's Countdown normalizer accepts it as
    correct, i.e. it uses each given number exactly once and evaluates to the
    target. Only information from the problem statement is used.
    """
    if not text:
        return None
    wanted = Counter(numbers)
    for m in _SPAN_RE.finditer(text):
        span = _clean_expression(m.group(0))[:_MAX_SPAN]
        n = len(span)
        for i in range(n):
            if not (span[i].isdigit() or span[i] == "("):
                continue
            for j in range(n, i, -1):
                if not (span[j - 1].isdigit() or span[j - 1] == ")"):
                    continue
                sub = span[i:j]
                if Counter(int(x) for x in _INT_RE.findall(sub)) != wanted:
                    continue
                result = normalize_countdown_answer(sub, target=target, numbers=numbers)
                if result.is_correct:
                    return sub
    return None


# ---------------------------------------------------------------------------
# Trial- and output-level tables
# ---------------------------------------------------------------------------

def build_trial_tables(
    problems: dict[str, Problem],
    raw_trials: Iterable[tuple[str, dict]],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (trial-level table, first-pass output-level table)."""
    trial_rows = []
    output_rows = []
    for source, t in raw_trials:
        arch = ARCH_CANON.get(t.get("architecture"))
        cond = t.get("anchor_condition")
        problem = problems.get(t.get("problem_id"))
        if arch is None or cond not in VALID_CONDITIONS or problem is None:
            continue
        bench = problem.benchmark
        outputs = first_pass_outputs(t.get("parsed_agent_outputs") or [])
        answers = [output_answer(bench, o) for o in outputs]
        confidences = [float(o.get("confidence") or 0.0) for o in outputs]
        vote = aggregate_like_runners(problem, list(zip(answers, confidences)))

        usage = (t.get("metadata") or {}).get("token_usage") or {}
        tokens = usage.get("total_tokens") if usage.get("token_usage_available", True) else None
        if not tokens:
            tokens = t.get("total_tokens") or None

        row = {
            "source": source,
            "trial_id": t.get("trial_id"),
            "problem_id": problem.problem_id,
            "benchmark": bench,
            "architecture": arch,
            "anchor_condition": cond,
            "repetition": t.get("repetition"),
            "model": t.get("model"),
            "n_first_pass": len(outputs),
            "final_correct": is_correct_answer(problem, t.get("final_answer")),
            "first_pass_vote_correct": is_correct_answer(problem, vote),
            "total_tokens": float(tokens) if tokens else np.nan,
        }

        if bench == "countdown":
            target = problem.metadata["target"]
            numbers = problem.metadata["numbers"]
            any_final = False
            any_reasoning = False
            for idx, (o, a) in enumerate(zip(outputs, answers)):
                final_ok = is_correct_answer(problem, a)
                reasoning_expr = find_valid_countdown_expression(o.get("main_reason"), target, numbers)
                any_final = any_final or final_ok
                any_reasoning = any_reasoning or final_ok or reasoning_expr is not None
                output_rows.append({
                    "source": source,
                    "trial_id": t.get("trial_id"),
                    "problem_id": problem.problem_id,
                    "benchmark": bench,
                    "architecture": arch,
                    "anchor_condition": cond,
                    "model": t.get("model"),
                    "output_index": idx,
                    "final_correct": final_ok,
                    "reasoning_contains_valid_solution": reasoning_expr is not None,
                    "wrong_final_with_solution_in_reasoning": (not final_ok) and reasoning_expr is not None,
                    "reasoning_solution": reasoning_expr,
                })
            row["first_pass_any_valid_final"] = any_final
            row["first_pass_any_valid_incl_reasoning"] = any_reasoning
        else:
            row["first_pass_any_valid_final"] = np.nan
            row["first_pass_any_valid_incl_reasoning"] = np.nan
        trial_rows.append(row)
    return pd.DataFrame(trial_rows), pd.DataFrame(output_rows)


def view_filter(trials: pd.DataFrame, view: str) -> pd.DataFrame:
    if view == "original":
        return trials[trials["source"] == "original"]
    if view == "focal":
        return trials[trials["source"] == "focal"]
    if view == "expanded":
        return trials[trials["source"].isin(["original", "focal"])]
    if view == "expanded_no_anchor":
        return trials[trials["source"].isin(["original", "focal"]) & (trials["anchor_condition"] == "no_anchor")]
    if view == "claude":
        return trials[trials["source"] == "claude"]
    if view == "gpt_matched":
        return trials[
            (trials["source"] == "original")
            & (trials["benchmark"].isin(DISCRIMINATIVE))
            & (trials["architecture"].isin(["standard_debate_v2", "dissent_preserving_v2"]))
        ]
    raise ValueError(f"Unknown view: {view}")


VIEWS = ["original", "focal", "expanded", "expanded_no_anchor", "claude", "gpt_matched"]


def to_measures(trials: pd.DataFrame) -> pd.DataFrame:
    """Long table with one row per (trial, measure)."""
    rows = []
    for rec in trials.itertuples(index=False):
        p = ARCH_PREFIX[rec.architecture]
        base = {"problem_id": rec.problem_id, "benchmark": rec.benchmark}
        rows.append({**base, "measure": f"{p}_final", "value": float(rec.final_correct)})
        if p in ("sd", "dp"):
            rows.append({**base, "measure": f"{p}_first_pass_vote", "value": float(rec.first_pass_vote_correct)})
        if rec.benchmark == "countdown":
            rows.append({**base, "measure": f"{p}_first_pass_verified", "value": float(rec.first_pass_any_valid_final)})
            rows.append({**base, "measure": f"{p}_first_pass_verified_incl_reasoning", "value": float(rec.first_pass_any_valid_incl_reasoning)})
    return pd.DataFrame(rows)


def _scopes(df: pd.DataFrame) -> list[tuple[str, pd.DataFrame, Optional[str]]]:
    benches = sorted(df["benchmark"].unique())
    scopes: list[tuple[str, pd.DataFrame, Optional[str]]] = []
    if len(benches) > 1:
        scopes.append(("global", df, "benchmark"))
        disc = df[df["benchmark"].isin(DISCRIMINATIVE)]
        if disc["benchmark"].nunique() > 1 and set(benches) != set(DISCRIMINATIVE):
            scopes.append(("discriminative", disc, "benchmark"))
    for b in benches:
        scopes.append((b, df[df["benchmark"] == b], None))
    return scopes


def accuracy_table(trials: pd.DataFrame, n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED) -> pd.DataFrame:
    rows = []
    for view in VIEWS:
        measures = to_measures(view_filter(trials, view))
        if measures.empty:
            continue
        for scope, sdf, strat in _scopes(measures):
            for measure in sorted(sdf["measure"].unique()):
                sub = sdf[sdf["measure"] == measure]
                if strat and sub["benchmark"].nunique() < sdf["benchmark"].nunique():
                    continue  # measure not defined on every benchmark of this scope
                k = int(sub["value"].sum())
                n = len(sub)
                lo, hi = cluster_bootstrap_rate_ci(sub, "value", n_bootstrap=n_bootstrap, seed=seed, stratify_col=strat)
                rows.append({
                    "view": view, "scope": scope, "measure": measure, "n_trials": n,
                    "n_correct": k, "accuracy": round(k / n, 4),
                    "ci_low": round(lo, 4), "ci_high": round(hi, 4),
                })
    return pd.DataFrame(rows)


CONTRASTS = [
    ("sc_final", "cot_final", "independent sampling + majority vote vs single pass"),
    ("sd_first_pass_vote", "sc_final", "debate round-1 vote vs self-consistency"),
    ("sd_final", "sd_first_pass_vote", "interaction gain, Standard Debate"),
    ("dp_final", "dp_first_pass_vote", "interaction gain, Dissent-Preserving"),
    ("sd_final", "sc_final", "Standard Debate vs self-consistency"),
    ("dp_final", "sd_final", "Dissent-Preserving vs Standard Debate"),
    ("cot_first_pass_verified_incl_reasoning", "cot_final", "Countdown: verifier incl. reasoning vs logged answer, single pass"),
    ("sc_first_pass_verified", "sc_final", "Countdown: verifier over final answers vs majority vote, self-consistency"),
    ("sc_first_pass_verified_incl_reasoning", "sc_final", "Countdown: verifier incl. reasoning vs majority vote, self-consistency"),
    ("sd_final", "sc_first_pass_verified_incl_reasoning", "Countdown: Standard Debate vs verifier-aided self-consistency"),
    ("sd_final", "sd_first_pass_verified_incl_reasoning", "Countdown: Standard Debate vs verifier over its own round 1"),
]


def contrast_table(trials: pd.DataFrame, n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED) -> pd.DataFrame:
    """Paired (same problem clusters) differences between measures."""
    rows = []
    for view in VIEWS:
        measures = to_measures(view_filter(trials, view))
        if measures.empty:
            continue
        for scope, sdf, strat in _scopes(measures):
            for a, b, label in CONTRASTS:
                pair = sdf[sdf["measure"].isin([a, b])]
                if set(pair["measure"].unique()) != {a, b}:
                    continue
                if strat and pair.groupby("measure")["benchmark"].nunique().min() < sdf["benchmark"].nunique():
                    continue
                acc_a = pair.loc[pair["measure"] == a, "value"].mean()
                acc_b = pair.loc[pair["measure"] == b, "value"].mean()
                lo, hi = cluster_bootstrap_difference_ci(
                    pair, "measure", "value", a, b, n_bootstrap=n_bootstrap, seed=seed, stratify_col=strat
                )
                rows.append({
                    "view": view, "scope": scope, "measure_a": a, "measure_b": b, "label": label,
                    "accuracy_a": round(acc_a, 4), "accuracy_b": round(acc_b, 4),
                    "difference_pp": round(100 * (acc_a - acc_b), 1),
                    "ci_low_pp": round(100 * lo, 1), "ci_high_pp": round(100 * hi, 1),
                })
    return pd.DataFrame(rows)


def mismatch_table(outputs: pd.DataFrame, n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED) -> pd.DataFrame:
    """Countdown first-pass outputs whose answer is wrong but whose reasoning contains a solution."""
    rows = []
    for view in ["original", "focal", "expanded", "expanded_no_anchor", "claude"]:
        sub_view = view_filter(outputs, view) if not outputs.empty else outputs
        for arch in ["single_agent_cot", "self_consistency", "standard_debate_v2", "dissent_preserving_v2"]:
            sub = sub_view[sub_view["architecture"] == arch]
            if sub.empty:
                continue
            wrong = sub[~sub["final_correct"]]
            n_wrong = len(wrong)
            k = int(wrong["wrong_final_with_solution_in_reasoning"].sum())
            if n_wrong:
                lo, hi = cluster_bootstrap_rate_ci(wrong, "wrong_final_with_solution_in_reasoning", n_bootstrap=n_bootstrap, seed=seed)
            else:
                lo = hi = np.nan
            rows.append({
                "view": view, "architecture": arch, "model": ",".join(sorted(sub["model"].dropna().unique())),
                "n_first_pass_outputs": len(sub),
                "n_final_correct": int(sub["final_correct"].sum()),
                "n_final_wrong": n_wrong,
                "n_wrong_with_solution_in_reasoning": k,
                "rate_among_wrong": round(k / n_wrong, 4) if n_wrong else np.nan,
                "ci_low": round(lo, 4) if n_wrong else np.nan,
                "ci_high": round(hi, 4) if n_wrong else np.nan,
            })
    return pd.DataFrame(rows)


def cluster_bootstrap_ratio_ci(
    df: pd.DataFrame, group_col: str, value_col: str, group_a: str, group_b: str,
    cluster_col: str = "problem_id", n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED,
    confidence_level: float = 0.95, stratify_col: Optional[str] = None,
) -> tuple[float, float]:
    """Paired clustered bootstrap CI for mean(a) / mean(b)."""
    rng = np.random.default_rng(seed)
    a = df[df[group_col] == group_a].groupby(cluster_col)[value_col].agg(a_sum="sum", a_cnt="count")
    b = df[df[group_col] == group_b].groupby(cluster_col)[value_col].agg(b_sum="sum", b_cnt="count")
    cols = [cluster_col] + ([stratify_col] if stratify_col else [])
    clusters = df[cols].drop_duplicates(cluster_col).set_index(cluster_col)
    joined = clusters.join(a, how="left").join(b, how="left").fillna(0.0)
    groups = [joined] if stratify_col is None else [g for _, g in joined.groupby(stratify_col)]
    arrays = [tuple(g[c].to_numpy(dtype=float) for c in ("a_sum", "a_cnt", "b_sum", "b_cnt")) for g in groups]
    est = np.empty(n_bootstrap)
    for i in range(n_bootstrap):
        tot = np.zeros(4)
        for arrs in arrays:
            sel = rng.integers(0, len(arrs[0]), size=len(arrs[0]))
            tot += [x[sel].sum() for x in arrs]
        est[i] = (tot[0] / tot[1]) / (tot[2] / tot[3]) if tot[1] and tot[3] and tot[2] else np.nan
    alpha = 1 - confidence_level
    return float(np.nanpercentile(est, 100 * alpha / 2)), float(np.nanpercentile(est, 100 * (1 - alpha / 2)))


TOKEN_RATIOS = [
    ("dissent_preserving_v2", "standard_debate_v2"),
    ("standard_debate_v2", "self_consistency"),
    ("self_consistency", "single_agent_cot"),
]


def token_table(trials: pd.DataFrame, n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED) -> pd.DataFrame:
    rows = []
    for view in ["focal", "claude"]:
        df = view_filter(trials, view)
        df = df[df["total_tokens"].notna()]
        if df.empty:
            continue
        for scope, sdf, strat in _scopes(df):
            for arch in ["single_agent_cot", "self_consistency", "standard_debate_v2", "dissent_preserving_v2"]:
                sub = sdf[sdf["architecture"] == arch]
                if sub.empty:
                    continue
                rows.append({
                    "view": view, "scope": scope, "kind": "mean_tokens", "architecture": arch, "reference": "",
                    "n_trials": len(sub), "value": round(sub["total_tokens"].mean(), 1), "ci_low": np.nan, "ci_high": np.nan,
                })
            for a, b in TOKEN_RATIOS:
                pair = sdf[sdf["architecture"].isin([a, b])]
                if set(pair["architecture"].unique()) != {a, b}:
                    continue
                ratio = pair.loc[pair["architecture"] == a, "total_tokens"].mean() / pair.loc[pair["architecture"] == b, "total_tokens"].mean()
                lo, hi = cluster_bootstrap_ratio_ci(pair, "architecture", "total_tokens", a, b, n_bootstrap=n_bootstrap, seed=seed, stratify_col=strat)
                rows.append({
                    "view": view, "scope": scope, "kind": "token_ratio", "architecture": a, "reference": b,
                    "n_trials": len(pair), "value": round(ratio, 3), "ci_low": round(lo, 3), "ci_high": round(hi, 3),
                })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Anchor rationale screening
# ---------------------------------------------------------------------------

SELF_DISCLOSURE_CUES = [
    r"\bdo(?:es)?(?: not|n't) (?:equal|match|meet|reach|yield|satisfy|give|work|negate)\b",
    r"\binstead of\b",
    r"\bincorrect(?:ly)?\b",
    r"\bwrong\b",
    r"\bmistak\w*",
    r"\berror\b",
    r"\berroneous\w*",
    r"\bnot equal\b",
    r"\bfail(?:s|ed)?\b",
    r"\bcontradict\w*",
    r"\binconsisten\w*",
    r"\bmisinterpret\w*",
    r"\bcannot be\b",
    r"\bcan't be\b",
    r"\bactually\b",
    r"\bfalls? short\b",
]
_CUE_RES = [re.compile(c, re.IGNORECASE) for c in SELF_DISCLOSURE_CUES]


def screen_rationale(text: str) -> list[str]:
    """Return the lexical cues found in a wrong-anchor rationale."""
    found = []
    for cre in _CUE_RES:
        m = cre.search(text or "")
        if m:
            found.append(m.group(0).lower())
    return found


def anchor_audit_table(anchors_path: Path = DEFAULT_ANCHORS, problems: Optional[dict[str, Problem]] = None) -> pd.DataFrame:
    rows = []
    for rec in _read_jsonl(anchors_path):
        pid = rec["problem_id"]
        bench = problems[pid].benchmark if problems and pid in problems else pid.rsplit("_", 1)[0]
        cues = screen_rationale(rec.get("wrong_anchor_rationale", ""))
        rows.append({
            "problem_id": pid,
            "benchmark": bench,
            "wrong_anchor_answer": json.dumps(rec.get("wrong_anchor_answer")),
            "self_disclosure_lexical": bool(cues),
            "matched_cues": "; ".join(cues),
            "wrong_anchor_rationale": rec.get("wrong_anchor_rationale", ""),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Consistency checks and report
# ---------------------------------------------------------------------------

def consistency_checks(trials: pd.DataFrame) -> pd.DataFrame:
    """Check that re-aggregation reproduces the logged answers where it should.

    For single-agent and self-consistency trials the first-pass vote is by
    construction the logged final answer, so correctness must agree.
    """
    rows = []
    for arch in ["single_agent_cot", "self_consistency"]:
        sub = trials[trials["architecture"] == arch]
        if sub.empty:
            continue
        agree = (sub["first_pass_vote_correct"] == sub["final_correct"])
        rows.append({
            "check": f"{arch}: recomputed vote correctness == logged final correctness",
            "n_trials": len(sub), "n_agree": int(agree.sum()), "agreement_rate": round(agree.mean(), 4),
        })
    counts = trials.groupby("source").size()
    for source, n in counts.items():
        rows.append({"check": f"trial count, source={source}", "n_trials": int(n), "n_agree": np.nan, "agreement_rate": np.nan})
    return pd.DataFrame(rows)


def _fmt_acc(acc: pd.DataFrame, view: str, scope: str, measure: str) -> str:
    r = acc[(acc["view"] == view) & (acc["scope"] == scope) & (acc["measure"] == measure)]
    if r.empty:
        return "n/a"
    r = r.iloc[0]
    return f"{100 * r['accuracy']:.1f}% [{100 * r['ci_low']:.1f}, {100 * r['ci_high']:.1f}] ({r['n_correct']}/{r['n_trials']})"


def _fmt_con(con: pd.DataFrame, view: str, scope: str, a: str, b: str) -> str:
    r = con[(con["view"] == view) & (con["scope"] == scope) & (con["measure_a"] == a) & (con["measure_b"] == b)]
    if r.empty:
        return "n/a"
    r = r.iloc[0]
    return f"{r['difference_pp']:+.1f} pp [{r['ci_low_pp']:+.1f}, {r['ci_high_pp']:+.1f}]"


def write_summary(out_dir: Path, acc: pd.DataFrame, con: pd.DataFrame, mis: pd.DataFrame,
                  tok: pd.DataFrame, audit: pd.DataFrame, checks: pd.DataFrame) -> None:
    lines = [
        "# Spec 018 — Offline decomposition summary",
        "",
        "Generated by `python3 -m src.analysis.offline_decomposition`. No model calls; committed logs only.",
        "95% clustered bootstrap intervals (problems as clusters, seed 12345, 1000 resamples;",
        "stratified by benchmark for `global`/`discriminative` scopes). Differences are paired by problem.",
        "",
        "## 1. Voting vs. interaction (expanded view)",
        "",
        "| Scope | CoT final | SC final | SD round-1 vote | SD final | DP round-1 vote | DP final |",
        "|---|---|---|---|---|---|---|",
    ]
    for scope in ["global", "countdown", "knight_knave", "bbh_logical_deduction", "bbh_web_of_lies"]:
        cells = [_fmt_acc(acc, "expanded", scope, m) for m in
                 ["cot_final", "sc_final", "sd_first_pass_vote", "sd_final", "dp_first_pass_vote", "dp_final"]]
        lines.append(f"| {scope} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "| Scope | SC − CoT | SD r1 vote − SC | SD final − SD r1 vote | DP final − DP r1 vote |",
        "|---|---|---|---|---|",
    ]
    for scope in ["global", "countdown", "knight_knave", "bbh_logical_deduction", "bbh_web_of_lies"]:
        cells = [
            _fmt_con(con, "expanded", scope, "sc_final", "cot_final"),
            _fmt_con(con, "expanded", scope, "sd_first_pass_vote", "sc_final"),
            _fmt_con(con, "expanded", scope, "sd_final", "sd_first_pass_vote"),
            _fmt_con(con, "expanded", scope, "dp_final", "dp_first_pass_vote"),
        ]
        lines.append(f"| {scope} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Robustness, no-anchor trials only (expanded view):",
        "",
        "| Scope | SC − CoT | SD r1 vote − SC | SD final − SD r1 vote | DP final − DP r1 vote |",
        "|---|---|---|---|---|",
    ]
    for scope in ["global", "countdown", "knight_knave"]:
        cells = [
            _fmt_con(con, "expanded_no_anchor", scope, "sc_final", "cot_final"),
            _fmt_con(con, "expanded_no_anchor", scope, "sd_first_pass_vote", "sc_final"),
            _fmt_con(con, "expanded_no_anchor", scope, "sd_final", "sd_first_pass_vote"),
            _fmt_con(con, "expanded_no_anchor", scope, "dp_final", "dp_first_pass_vote"),
        ]
        lines.append(f"| {scope} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Claude Haiku 4.5 (reduced replication) and matched gpt-4.1-mini subset:",
        "",
        "| View | Scope | SD round-1 vote | SD final | DP round-1 vote | DP final | SD final − SD r1 vote |",
        "|---|---|---|---|---|---|---|",
    ]
    for view in ["gpt_matched", "claude"]:
        for scope in ["global", "countdown", "knight_knave"]:
            cells = [_fmt_acc(acc, view, scope, m) for m in
                     ["sd_first_pass_vote", "sd_final", "dp_first_pass_vote", "dp_final"]]
            cells.append(_fmt_con(con, view, scope, "sd_final", "sd_first_pass_vote"))
            lines.append(f"| {view} | {scope} | " + " | ".join(cells) + " |")

    lines += [
        "",
        "## 2. Countdown: verifier-aided aggregation (expanded view)",
        "",
        "A Countdown candidate is checked using only the given numbers and target.",
        "`verified` = any first-pass final answer is valid; `verified incl. reasoning` = additionally",
        "accept a valid expression found in a first-pass `main_reason`.",
        "",
        "| Architecture | Logged final | First pass, verified | First pass, verified incl. reasoning |",
        "|---|---|---|---|",
    ]
    for p, name in [("cot", "Single-agent CoT"), ("sc", "Self-consistency"), ("sd", "Standard Debate"), ("dp", "Dissent-Preserving")]:
        cells = [_fmt_acc(acc, "expanded", "countdown", f"{p}_final"),
                 _fmt_acc(acc, "expanded", "countdown", f"{p}_first_pass_verified"),
                 _fmt_acc(acc, "expanded", "countdown", f"{p}_first_pass_verified_incl_reasoning")]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "SD final − verifier-aided SC (incl. reasoning), Countdown: "
        f"expanded {_fmt_con(con, 'expanded', 'countdown', 'sd_final', 'sc_first_pass_verified_incl_reasoning')}; "
        f"no-anchor only {_fmt_con(con, 'expanded_no_anchor', 'countdown', 'sd_final', 'sc_first_pass_verified_incl_reasoning')}",
        "",
        "## 3. Countdown answer/reasoning mismatch (first-pass outputs)",
        "",
        "| View | Architecture | Outputs | Final correct | Final wrong | Wrong with solution in reasoning | Rate among wrong [95% CI] |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in mis.itertuples(index=False):
        rate = "n/a" if pd.isna(r.rate_among_wrong) else f"{100 * r.rate_among_wrong:.1f}% [{100 * r.ci_low:.1f}, {100 * r.ci_high:.1f}]"
        lines.append(f"| {r.view} | {r.architecture} | {r.n_first_pass_outputs} | {r.n_final_correct} | {r.n_final_wrong} | {r.n_wrong_with_solution_in_reasoning} | {rate} |")
    lines += [
        "",
        "## 4. Token cost ratios",
        "",
        "| View | Scope | Ratio | Value [95% CI] |",
        "|---|---|---|---|",
    ]
    for r in tok[tok["kind"] == "token_ratio"].itertuples(index=False):
        lines.append(f"| {r.view} | {r.scope} | {r.architecture} / {r.reference} | {r.value:.2f} [{r.ci_low:.2f}, {r.ci_high:.2f}] |")
    lines += [
        "",
        "## 5. Wrong-anchor rationale screening",
        "",
        "Lexical screening aid only (cues listed in `SELF_DISCLOSURE_CUES`); full rationales are in",
        "`anchor_rationale_audit.csv` for manual verification.",
        "",
        "| Benchmark | Anchors | Flagged as self-disclosing |",
        "|---|---|---|",
    ]
    for bench, g in audit.groupby("benchmark"):
        lines.append(f"| {bench} | {len(g)} | {int(g['self_disclosure_lexical'].sum())} |")
    lines.append(f"| all | {len(audit)} | {int(audit['self_disclosure_lexical'].sum())} |")
    lines += ["", "## 6. Consistency checks", "", "| Check | n | Agree | Rate |", "|---|---|---|---|"]
    for r in checks.itertuples(index=False):
        agree = "" if pd.isna(r.n_agree) else int(r.n_agree)
        rate = "" if pd.isna(r.agreement_rate) else f"{r.agreement_rate:.4f}"
        lines.append(f"| {r.check} | {r.n_trials} | {agree} | {rate} |")
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n")


def run(out_dir: Path = DEFAULT_OUT_DIR, n_bootstrap: int = N_BOOTSTRAP, seed: int = SEED) -> dict[str, pd.DataFrame]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    problems = load_problems()
    trials, outputs = build_trial_tables(problems, iter_raw_trials())
    acc = accuracy_table(trials, n_bootstrap, seed)
    con = contrast_table(trials, n_bootstrap, seed)
    mis = mismatch_table(outputs, n_bootstrap, seed)
    tok = token_table(trials, n_bootstrap, seed)
    audit = anchor_audit_table(problems=problems)
    checks = consistency_checks(trials)

    trials.to_csv(out_dir / "trial_level_decomposition.csv", index=False)
    outputs.to_csv(out_dir / "countdown_first_pass_outputs.csv", index=False)
    acc.to_csv(out_dir / "accuracy_by_measure.csv", index=False)
    con.to_csv(out_dir / "paired_contrasts.csv", index=False)
    mis.to_csv(out_dir / "countdown_answer_reasoning_mismatch.csv", index=False)
    tok.to_csv(out_dir / "token_cost_ratios.csv", index=False)
    audit.to_csv(out_dir / "anchor_rationale_audit.csv", index=False)
    checks.to_csv(out_dir / "consistency_checks.csv", index=False)
    write_summary(out_dir, acc, con, mis, tok, audit, checks)
    return {"trials": trials, "outputs": outputs, "accuracy": acc, "contrasts": con,
            "mismatch": mis, "tokens": tok, "audit": audit, "checks": checks}


def main() -> None:
    parser = argparse.ArgumentParser(description="Spec 018: offline decomposition (no model calls)")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--n-bootstrap", type=int, default=N_BOOTSTRAP)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    run(args.out_dir, args.n_bootstrap, args.seed)
    print(f"Wrote offline decomposition outputs to {args.out_dir}")


if __name__ == "__main__":
    main()
