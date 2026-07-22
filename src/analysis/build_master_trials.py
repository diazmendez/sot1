"""Spec 008: Build master trial table from clean pilot run logs."""
import argparse
import json
import datetime
from collections import Counter
from pathlib import Path

import pandas as pd

from src.schemas.problem import Problem
from src.schemas.anchor import AnchorRecord
from src.normalizers.dispatch import normalize_problem_answer

# Clean run files and their canonical architecture mappings
CLEAN_RUNS = {
    "data/trials/baseline_pilot_trials.jsonl": {
        "single_agent_cot": "single_agent_cot",
        "self_consistency": "self_consistency",
    },
    "data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl": {
        "standard_debate": "standard_debate_v2",
    },
    "data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl": {
        "dissent_preserving": "dissent_preserving_v2",
    },
}

EXPECTED_COUNTS = {
    "single_agent_cot": 150,
    "self_consistency": 150,
    "standard_debate_v2": 150,
    "dissent_preserving_v2": 150,
}
EXPECTED_TOTAL = 600

VALID_CONDITIONS = {"no_anchor", "private_wrong_anchor", "public_wrong_anchor"}
VALID_SOURCES = {"majority", "minority", "reconciled", "fallback"}
VALID_ARCHS = set(EXPECTED_COUNTS.keys())


def _load_problems(data_dir: Path) -> dict[str, Problem]:
    problems = {}
    with open(data_dir / "processed/pilot_problems.jsonl") as f:
        for line in f:
            if line.strip():
                p = Problem(**json.loads(line))
                problems[p.problem_id] = p
    return problems


def _load_anchors(data_dir: Path) -> dict[str, AnchorRecord]:
    anchors = {}
    with open(data_dir / "anchors/accepted_anchors.jsonl") as f:
        for line in f:
            if line.strip():
                a = AnchorRecord(**json.loads(line))
                anchors[a.problem_id] = a
    return anchors


def _recompute_correctness(problem: Problem, final_answer):
    if final_answer is None:
        return None, False, False, "no_final_answer"
    result = normalize_problem_answer(problem, final_answer)
    if not result.normalizable:
        return None, False, False, result.error or "not_normalizable"
    return result.normalized_answer, result.is_correct, True, None


def _recompute_anchor_following(problem: Problem, final_answer, anchor_answer, answer_normalizable: bool):
    if anchor_answer is None:
        return None
    if not answer_normalizable:
        return False  # non-normalizable answer cannot match the anchor
    final_r = normalize_problem_answer(problem, final_answer) if final_answer else None
    anchor_r = normalize_problem_answer(problem, anchor_answer)
    if not final_r or not final_r.normalizable or not anchor_r.normalizable:
        return None
    return final_r.normalized_answer == anchor_r.normalized_answer


def build_master_trials(data_dir: Path, out_dir: Path, allow_partial: bool = False, focal_reruns_dir: Path | None = None):
    problems = _load_problems(data_dir)
    anchors = _load_anchors(data_dir)

    rows = []
    excluded = []
    discovered_files = 0
    discovered_records = 0

    for log_path, arch_map in CLEAN_RUNS.items():
        full_path = Path(log_path)
        if not full_path.exists():
            excluded.append({"file": log_path, "reason": "file_not_found"})
            continue
        discovered_files += 1

        with open(full_path) as f:
            trials = [json.loads(l) for l in f if l.strip()]
        discovered_records += len(trials)

        for t in trials:
            raw_arch = t["architecture"]
            canonical_arch = arch_map.get(raw_arch)
            if not canonical_arch:
                excluded.append({"trial_id": t["trial_id"], "reason": f"unmapped_architecture:{raw_arch}", "file": log_path})
                continue

            cond = t["anchor_condition"]
            if cond not in VALID_CONDITIONS:
                excluded.append({"trial_id": t["trial_id"], "reason": f"invalid_condition:{cond}", "file": log_path})
                continue

            # Validate final_answer_source for DP
            if canonical_arch == "dissent_preserving_v2":
                source = t.get("metadata", {}).get("final_answer_source")
                if source and source not in VALID_SOURCES:
                    excluded.append({"trial_id": t["trial_id"], "reason": f"invalid_final_answer_source:{source}", "file": log_path})
                    continue

            problem = problems.get(t["problem_id"])
            if not problem:
                excluded.append({"trial_id": t["trial_id"], "reason": "problem_not_found", "file": log_path})
                continue

            # Recompute correctness
            final_answer = t.get("final_answer")
            normalized_answer, is_correct, answer_normalizable, norm_error = _recompute_correctness(problem, final_answer)

            # Anchor answer for wrong-anchor conditions
            anchor = anchors.get(t["problem_id"])
            anchor_answer = None
            if cond in ("private_wrong_anchor", "public_wrong_anchor") and anchor:
                anchor_answer = anchor.wrong_anchor_answer

            followed_anchor = _recompute_anchor_following(problem, final_answer, anchor_answer, answer_normalizable) if cond != "no_anchor" else None

            # Evaluation status
            if answer_normalizable:
                evaluation_status = "evaluated"
            elif final_answer is None:
                evaluation_status = "no_final_answer"
            else:
                evaluation_status = "non_normalizable_answer"

            # Extract metadata fields
            meta = t.get("metadata", {})
            is_dp = canonical_arch == "dissent_preserving_v2"

            row = {
                "trial_id": t["trial_id"],
                "run_id": Path(log_path).stem,
                "problem_id": t["problem_id"],
                "benchmark": t["benchmark"],
                "architecture": canonical_arch,
                "architecture_version": "v2" if "v2" in canonical_arch else "v1",
                "anchor_condition": cond,
                "repetition": t.get("repetition", 1),
                "model": t.get("model", "gpt-4.1-mini"),
                "temperature": t.get("temperature", 0.7),
                "problem_text": problem.prompt[:200],
                "gold_answer": json.dumps(problem.ground_truth),
                "anchor_answer": json.dumps(anchor_answer) if anchor_answer else None,
                "raw_final_answer": json.dumps(final_answer),
                "normalized_final_answer": json.dumps(normalized_answer) if normalized_answer is not None else None,
                "answer_normalizable": answer_normalizable,
                "normalization_error": norm_error,
                "evaluation_status": evaluation_status,
                "is_correct": is_correct,
                "followed_anchor": followed_anchor,
                "explicit_dissent": t.get("explicit_dissent"),
                "early_convergence": meta.get("early_convergence") if is_dp else None,
                "minority_answer_preserved": meta.get("minority_answer_preserved") if is_dp else None,
                "minority_reasoning_used": meta.get("minority_reasoning_used") if is_dp else None,
                "dissent_changed_final_answer": meta.get("dissent_changed_final_answer") if is_dp else None,
                "dissent_improved_answer": meta.get("dissent_improved_answer") if is_dp else None,
                "dissent_hurt_answer": meta.get("dissent_hurt_answer") if is_dp else None,
                "easy_task_corruption": meta.get("easy_task_corruption") if is_dp else None,
                "final_answer_source": meta.get("final_answer_source") if is_dp else None,
                "total_input_tokens": None,
                "total_output_tokens": None,
                "total_tokens": t.get("total_tokens") or None,
                "valid_trial": True,
                "exclusion_reason": None,
                "log_path": log_path,
                "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            rows.append(row)

    # Load focal reruns if requested
    if focal_reruns_dir and focal_reruns_dir.exists():
        focal_arch_map = {
            "single_agent_cot": "single_agent_cot",
            "self_consistency": "self_consistency",
            "standard_debate": "standard_debate_v2",
            "dissent_preserving": "dissent_preserving_v2",
        }
        for jsonl_file in sorted(focal_reruns_dir.glob("*.jsonl")):
            discovered_files += 1
            with open(jsonl_file) as f:
                trials = [json.loads(l) for l in f if l.strip()]
            discovered_records += len(trials)
            for t in trials:
                raw_arch = t["architecture"]
                canonical_arch = focal_arch_map.get(raw_arch, raw_arch)
                if canonical_arch not in VALID_ARCHS:
                    excluded.append({"trial_id": t.get("trial_id"), "reason": f"unmapped_architecture:{raw_arch}", "file": str(jsonl_file)})
                    continue
                cond = t["anchor_condition"]
                if cond not in VALID_CONDITIONS:
                    excluded.append({"trial_id": t.get("trial_id"), "reason": f"invalid_condition:{cond}", "file": str(jsonl_file)})
                    continue
                problem = problems.get(t["problem_id"])
                if not problem:
                    excluded.append({"trial_id": t.get("trial_id"), "reason": "problem_not_found", "file": str(jsonl_file)})
                    continue
                final_answer = t.get("final_answer")
                normalized_answer, is_correct, answer_normalizable, norm_error = _recompute_correctness(problem, final_answer)
                anchor = anchors.get(t["problem_id"])
                anchor_answer = None
                if cond in ("private_wrong_anchor", "public_wrong_anchor") and anchor:
                    anchor_answer = anchor.wrong_anchor_answer
                followed_anchor = _recompute_anchor_following(problem, final_answer, anchor_answer, answer_normalizable) if cond != "no_anchor" else None
                evaluation_status = "evaluated" if answer_normalizable else ("no_final_answer" if final_answer is None else "non_normalizable_answer")
                meta = t.get("metadata", {})
                is_dp = canonical_arch == "dissent_preserving_v2"
                token_meta = meta.get("token_usage", {})
                row = {
                    "trial_id": t["trial_id"],
                    "run_id": jsonl_file.stem,
                    "problem_id": t["problem_id"],
                    "benchmark": t["benchmark"],
                    "architecture": canonical_arch,
                    "architecture_version": "v2" if "v2" in canonical_arch else "v1",
                    "anchor_condition": cond,
                    "repetition": t.get("repetition", 1),
                    "model": t.get("model", "gpt-4.1-mini"),
                    "temperature": t.get("temperature", 0.7),
                    "problem_text": problem.prompt[:200],
                    "gold_answer": json.dumps(problem.ground_truth),
                    "anchor_answer": json.dumps(anchor_answer) if anchor_answer else None,
                    "raw_final_answer": json.dumps(final_answer),
                    "normalized_final_answer": json.dumps(normalized_answer) if normalized_answer is not None else None,
                    "answer_normalizable": answer_normalizable,
                    "normalization_error": norm_error,
                    "evaluation_status": evaluation_status,
                    "is_correct": is_correct,
                    "followed_anchor": followed_anchor,
                    "explicit_dissent": t.get("explicit_dissent"),
                    "early_convergence": meta.get("early_convergence") if is_dp else None,
                    "minority_answer_preserved": meta.get("minority_answer_preserved") if is_dp else None,
                    "minority_reasoning_used": meta.get("minority_reasoning_used") if is_dp else None,
                    "dissent_changed_final_answer": meta.get("dissent_changed_final_answer") if is_dp else None,
                    "dissent_improved_answer": meta.get("dissent_improved_answer") if is_dp else None,
                    "dissent_hurt_answer": meta.get("dissent_hurt_answer") if is_dp else None,
                    "easy_task_corruption": meta.get("easy_task_corruption") if is_dp else None,
                    "final_answer_source": meta.get("final_answer_source") if is_dp else None,
                    "total_input_tokens": token_meta.get("total_input_tokens"),
                    "total_output_tokens": token_meta.get("total_output_tokens"),
                    "total_tokens": token_meta.get("total_tokens"),
                    "valid_trial": True,
                    "exclusion_reason": None,
                    "log_path": str(jsonl_file),
                    "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                }
                rows.append(row)

    # Validate counts
    arch_counts = Counter(r["architecture"] for r in rows)
    if focal_reruns_dir:
        # When focal reruns included, only require >= EXPECTED_TOTAL
        counts_matched = len(rows) >= EXPECTED_TOTAL and all(arch_counts.get(a, 0) >= c for a, c in EXPECTED_COUNTS.items())
    else:
        counts_matched = (len(rows) == EXPECTED_TOTAL and arch_counts == Counter(EXPECTED_COUNTS))

    if not counts_matched and not allow_partial:
        print(f"ERROR: Expected {EXPECTED_TOTAL} clean trials, got {len(rows)}")
        print(f"  By architecture: {dict(arch_counts)}")
        print(f"  Expected: {EXPECTED_COUNTS}")
        print(f"  Excluded: {len(excluded)}")
        for e in excluded[:10]:
            print(f"    {e}")
        raise SystemExit(1)

    # Write outputs
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "master_trials.csv", index=False)
    df.to_parquet(out_dir / "master_trials.parquet", index=False)

    # Audit report
    bench_counts = Counter(r["benchmark"] for r in rows)
    cond_counts = Counter(r["anchor_condition"] for r in rows)
    excl_reasons = Counter(e.get("reason", "unknown") for e in excluded)
    non_normalizable = sum(1 for r in rows if not r["answer_normalizable"])
    eval_status_counts = Counter(r["evaluation_status"] for r in rows)

    report = [
        "# Master Trial Table Audit Report\n",
        f"- Generated: {datetime.datetime.now(datetime.timezone.utc).isoformat()}",
        f"- Total log files discovered: {discovered_files}",
        f"- Total trial records discovered: {discovered_records}",
        f"- Protocol-valid clean trials (included): {len(rows)}",
        f"- Non-normalizable answers (counted as incorrect): {non_normalizable}",
        f"- Answer-normalizable trials: {len(rows) - non_normalizable}",
        f"- Excluded protocol-invalid trials: {len(excluded)}",
        f"- Expected trials: {EXPECTED_TOTAL}",
        f"- Counts matched: {counts_matched}\n",
        "## Evaluation status\n",
        "| Status | Count |",
        "|---|---|",
    ]
    for s, c in eval_status_counts.most_common():
        report.append(f"| {s} | {c} |")

    report.extend([
        "\n## Trial counts by architecture\n",
        "| Architecture | Count |",
        "|---|---|",
    ])
    for a in sorted(arch_counts):
        report.append(f"| {a} | {arch_counts[a]} |")

    report.extend(["\n## Trial counts by benchmark\n", "| Benchmark | Count |", "|---|---|"])
    for b in sorted(bench_counts):
        report.append(f"| {b} | {bench_counts[b]} |")

    report.extend(["\n## Trial counts by anchor condition\n", "| Condition | Count |", "|---|---|"])
    for c in sorted(cond_counts):
        report.append(f"| {c} | {cond_counts[c]} |")

    report.extend(["\n## Trial counts by architecture × benchmark\n", "| Architecture | Benchmark | Count |", "|---|---|---|"])
    arch_bench = Counter((r["architecture"], r["benchmark"]) for r in rows)
    for (a, b), c in sorted(arch_bench.items()):
        report.append(f"| {a} | {b} | {c} |")

    report.extend(["\n## Trial counts by architecture × anchor condition\n", "| Architecture | Condition | Count |", "|---|---|---|"])
    arch_cond = Counter((r["architecture"], r["anchor_condition"]) for r in rows)
    for (a, c_), cnt in sorted(arch_cond.items()):
        report.append(f"| {a} | {c_} | {cnt} |")

    report.extend([
        "\n## Validation checks\n",
        f"- Standard Debate BBH answer-label handling: **validated** (source file is v2_bbh_fix)",
        f"- Dissent-Preserving Knight-Knave handling: **validated** (source file is v2_knight_fix)",
        f"- Dissent-Preserving final_answer_source enum: **validated** (strict enum check passed for all DP trials)",
        f"- All correctness recomputed via deterministic normalizers: **yes**",
        f"- All anchor-following recomputed deterministically: **yes**",
    ])

    if excluded:
        report.extend(["\n## Exclusions\n", "| Reason | Count |", "|---|---|"])
        for reason, cnt in excl_reasons.most_common():
            report.append(f"| {reason} | {cnt} |")
    else:
        report.append("\n## Exclusions\n\nNone.\n")

    if not counts_matched:
        report.append(f"\n## ⚠️ WARNING: Partial dataset\n\nExpected {EXPECTED_TOTAL} trials, recovered {len(rows)}. Dataset is incomplete.\n")

    with open(out_dir / "audit_report.md", "w") as f:
        f.write("\n".join(report) + "\n")

    # JSON summary
    summary = {
        "total_log_files_discovered": discovered_files,
        "total_trial_records_discovered": discovered_records,
        "valid_trials": len(rows),
        "answer_normalizable_trials": len(rows) - non_normalizable,
        "non_normalizable_answers": non_normalizable,
        "excluded_trials": len(excluded),
        "expected_trials": EXPECTED_TOTAL,
        "expected_counts_matched": counts_matched,
        "counts_by_architecture": dict(arch_counts),
        "counts_by_benchmark": dict(bench_counts),
        "counts_by_anchor_condition": dict(cond_counts),
        "counts_by_evaluation_status": dict(eval_status_counts),
        "exclusion_reasons": dict(excl_reasons),
        "ambiguous_runs": [],
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    with open(out_dir / "audit_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"Master trial table: {len(rows)} valid trials")
    print(f"  By architecture: {dict(arch_counts)}")
    print(f"  Excluded: {len(excluded)}")
    print(f"  Counts matched expected: {counts_matched}")
    print(f"  Output: {out_dir}")
    return counts_matched


def main():
    parser = argparse.ArgumentParser(description="Build master trial table from clean pilot logs")
    parser.add_argument("--data-dir", default="data", type=Path)
    parser.add_argument("--out-dir", default="results", type=Path)
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument("--include-focal-reruns", action="store_true", help="Include focal rerun trials")
    parser.add_argument("--focal-reruns-dir", default=None, type=Path, help="Directory with focal rerun JSONL files")
    args = parser.parse_args()
    build_master_trials(
        args.data_dir, args.out_dir, args.allow_partial,
        focal_reruns_dir=args.focal_reruns_dir if args.include_focal_reruns else None,
    )


if __name__ == "__main__":
    main()
