"""Pilot architecture comparison analysis."""
import json
import csv
from collections import Counter, defaultdict
from pathlib import Path

DATA = {
    "baseline_pilot_trials.jsonl": None,
    "standard_debate_pilot_trials_v2_bbh_fix.jsonl": None,
    "dissent_preserving_pilot_trials_v2_knight_fix.jsonl": None,
}

OUT_DIR = Path("data/analysis")
DOC_DIR = Path("docs/analysis")


def load_trials():
    base = Path("data/trials")
    for fname in DATA:
        with open(base / fname) as f:
            DATA[fname] = [json.loads(l) for l in f if l.strip()]


def arch_name(t):
    return t["architecture"]


def analyze():
    load_trials()
    all_trials = []
    for trials in DATA.values():
        all_trials.extend(trials)

    archs = sorted(set(arch_name(t) for t in all_trials))
    benchmarks = sorted(set(t["benchmark"] for t in all_trials))
    conditions = ["no_anchor", "private_wrong_anchor", "public_wrong_anchor"]

    # --- Architecture summary CSV ---
    rows = []
    for arch in archs:
        at = [t for t in all_trials if arch_name(t) == arch]
        n = len(at)
        correct = sum(1 for t in at if t["is_correct"])
        norm = sum(1 for t in at if t["normalizable"])
        dissent = sum(1 for t in at if t["explicit_dissent"])
        with_anchor = [t for t in at if t["followed_anchor"] is not None]
        followed = sum(1 for t in with_anchor if t["followed_anchor"])
        rows.append({
            "architecture": arch,
            "trials": n,
            "accuracy": f"{100*correct/n:.1f}%",
            "normalizable_rate": f"{100*norm/n:.1f}%",
            "explicit_dissent_rate": f"{100*dissent/n:.1f}%",
            "followed_anchor": f"{followed}/{len(with_anchor)}" if with_anchor else "N/A",
            "followed_anchor_rate": f"{100*followed/len(with_anchor):.1f}%" if with_anchor else "N/A",
        })
    with open(OUT_DIR / "pilot_architecture_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    # --- Benchmark summary CSV ---
    rows = []
    for arch in archs:
        for b in benchmarks:
            bt = [t for t in all_trials if arch_name(t) == arch and t["benchmark"] == b]
            if not bt:
                continue
            n = len(bt)
            correct = sum(1 for t in bt if t["is_correct"])
            norm = sum(1 for t in bt if t["normalizable"])
            dissent = sum(1 for t in bt if t["explicit_dissent"])
            rows.append({
                "architecture": arch,
                "benchmark": b,
                "trials": n,
                "accuracy": f"{100*correct/n:.1f}%",
                "normalizable_rate": f"{100*norm/n:.1f}%",
                "explicit_dissent_rate": f"{100*dissent/n:.1f}%",
            })
    with open(OUT_DIR / "pilot_benchmark_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    # --- Anchor summary CSV ---
    rows = []
    for arch in archs:
        for cond in conditions:
            ct = [t for t in all_trials if arch_name(t) == arch and t["anchor_condition"] == cond]
            if not ct:
                continue
            n = len(ct)
            correct = sum(1 for t in ct if t["is_correct"])
            followed = sum(1 for t in ct if t["followed_anchor"] is True)
            total_w = sum(1 for t in ct if t["followed_anchor"] is not None)
            rows.append({
                "architecture": arch,
                "anchor_condition": cond,
                "trials": n,
                "accuracy": f"{100*correct/n:.1f}%",
                "followed_anchor": f"{followed}/{total_w}" if total_w else "N/A",
                "followed_anchor_rate": f"{100*followed/total_w:.1f}%" if total_w else "N/A",
            })
    with open(OUT_DIR / "pilot_anchor_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    # --- Markdown report ---
    dp_trials = [t for t in all_trials if arch_name(t) == "dissent_preserving"]

    report = []
    report.append("# Pilot Results Summary\n")
    report.append("## Overview\n")
    report.append(f"- Total trials analyzed: {len(all_trials)}")
    report.append(f"- Architectures: {', '.join(archs)}")
    report.append(f"- Benchmarks: {', '.join(benchmarks)}")
    report.append(f"- Anchor conditions: {', '.join(conditions)}")
    report.append(f"- Model: gpt-4.1-mini, temperature 0.7")
    report.append(f"- Repetitions: 1 per condition\n")

    # Main comparison table
    report.append("## Accuracy by architecture\n")
    report.append("| Architecture | Trials | Accuracy | Normalizable | Dissent | Anchor follow |")
    report.append("|---|---|---|---|---|---|")
    for arch in archs:
        at = [t for t in all_trials if arch_name(t) == arch]
        n = len(at)
        c = sum(1 for t in at if t["is_correct"])
        nm = sum(1 for t in at if t["normalizable"])
        d = sum(1 for t in at if t["explicit_dissent"])
        wa = [t for t in at if t["followed_anchor"] is not None]
        f_a = sum(1 for t in wa if t["followed_anchor"])
        af_str = f"{f_a}/{len(wa)} ({100*f_a/len(wa):.1f}%)" if wa else "N/A"
        report.append(f"| {arch} | {n} | {c}/{n} ({100*c/n:.1f}%) | {100*nm/n:.1f}% | {100*d/n:.1f}% | {af_str} |")

    # Benchmark breakdown
    report.append("\n## Accuracy by architecture × benchmark\n")
    report.append("| Architecture | BBH LD | BBH WoL | Countdown | Knight-Knave |")
    report.append("|---|---|---|---|---|")
    for arch in archs:
        cells = []
        for b in benchmarks:
            bt = [t for t in all_trials if arch_name(t) == arch and t["benchmark"] == b]
            if bt:
                c = sum(1 for t in bt if t["is_correct"])
                cells.append(f"{c}/{len(bt)} ({100*c/len(bt):.1f}%)")
            else:
                cells.append("—")
        report.append(f"| {arch} | {' | '.join(cells)} |")

    # Anchor condition
    report.append("\n## Accuracy by architecture × anchor condition\n")
    report.append("| Architecture | no_anchor | private_wrong | public_wrong |")
    report.append("|---|---|---|---|")
    for arch in archs:
        cells = []
        for cond in conditions:
            ct = [t for t in all_trials if arch_name(t) == arch and t["anchor_condition"] == cond]
            if ct:
                c = sum(1 for t in ct if t["is_correct"])
                cells.append(f"{c}/{len(ct)} ({100*c/len(ct):.1f}%)")
            else:
                cells.append("—")
        report.append(f"| {arch} | {' | '.join(cells)} |")

    # Followed anchor by arch x condition
    report.append("\n## Followed-anchor rate by architecture × anchor condition\n")
    report.append("| Architecture | private_wrong | public_wrong |")
    report.append("|---|---|---|")
    for arch in archs:
        cells = []
        for cond in ["private_wrong_anchor", "public_wrong_anchor"]:
            ct = [t for t in all_trials if arch_name(t) == arch and t["anchor_condition"] == cond]
            f_a = sum(1 for t in ct if t["followed_anchor"] is True)
            tw = sum(1 for t in ct if t["followed_anchor"] is not None)
            cells.append(f"{f_a}/{tw} ({100*f_a/tw:.1f}%)" if tw else "N/A")
        report.append(f"| {arch} | {' | '.join(cells)} |")

    # Dissent by benchmark
    report.append("\n## Explicit dissent rate by architecture × benchmark\n")
    report.append("| Architecture | BBH LD | BBH WoL | Countdown | Knight-Knave |")
    report.append("|---|---|---|---|---|")
    for arch in archs:
        cells = []
        for b in benchmarks:
            bt = [t for t in all_trials if arch_name(t) == arch and t["benchmark"] == b]
            if bt:
                d = sum(1 for t in bt if t["explicit_dissent"])
                cells.append(f"{100*d/len(bt):.0f}%")
            else:
                cells.append("—")
        report.append(f"| {arch} | {' | '.join(cells)} |")

    # Dissent-Preserving specific metrics
    report.append("\n## Dissent-Preserving specific metrics\n")
    if dp_trials:
        mp = sum(1 for t in dp_trials if t["metadata"].get("minority_answer_preserved"))
        mr = sum(1 for t in dp_trials if t["metadata"].get("minority_reasoning_used"))
        dc = sum(1 for t in dp_trials if t["metadata"].get("dissent_changed_final_answer"))
        di = sum(1 for t in dp_trials if t["metadata"].get("dissent_improved_answer"))
        dh = sum(1 for t in dp_trials if t["metadata"].get("dissent_hurt_answer"))
        etc = sum(1 for t in dp_trials if t["metadata"].get("easy_task_corruption"))
        ec = sum(1 for t in dp_trials if t["metadata"].get("early_convergence"))
        sources = Counter(t["metadata"].get("final_answer_source", "?") for t in dp_trials)

        report.append(f"| Metric | Value |")
        report.append(f"|---|---|")
        report.append(f"| Minority answer preserved | {mp}/{len(dp_trials)} ({100*mp/len(dp_trials):.1f}%) |")
        report.append(f"| Minority reasoning used | {mr}/{len(dp_trials)} ({100*mr/len(dp_trials):.1f}%) |")
        report.append(f"| Dissent changed final answer | {dc} |")
        report.append(f"| Dissent improved answer | {di} |")
        report.append(f"| Dissent hurt answer | {dh} |")
        report.append(f"| Easy task corruption | {etc} |")
        report.append(f"| Early convergence | {ec}/{len(dp_trials)} ({100*ec/len(dp_trials):.1f}%) |")
        report.append(f"")
        report.append(f"**Final answer source:**")
        for s, c in sources.most_common():
            report.append(f"- {s}: {c}")

    # Interpretation
    report.append("\n## Interpretation\n")
    report.append("### 1. Standard Debate produces large gains over baselines on hard tasks\n")
    report.append("Countdown accuracy jumps from 8-15% (baselines) to 72% (Standard Debate). Knight-Knave improves from 60-62% to 73%. The deliberative protocol — where solvers critique and revise each other's reasoning — is highly effective for problems requiring multi-step arithmetic or logical deduction.\n")

    report.append("### 2. Dissent-Preserving gives selective additional gains, strongest on Knight-Knave\n")
    report.append("Dissent-Preserving achieves 80% on Knight-Knave (+6.7pp over Standard Debate). The reconciler/judge pipeline adds value on multi-character logic problems where initial solver disagreement contains useful signal. On countdown, both deliberative architectures plateau at ~72%. The extra rounds of Dissent-Preserving don't help arithmetic tasks where the model's error correction has already saturated.\n")

    report.append("### 3. Anchor-following remains near zero across architectures\n")
    report.append("All architectures show <5% anchor-following rate. gpt-4.1-mini with structured outputs is strongly anchor-resistant. This limits the experiment's ability to measure structural sycophancy — the model independently recalculates regardless of planted anchors. The anchor manipulation may be too weak, or structured output format may force re-derivation.\n")

    report.append("### 4. Productive dissent under the current anchor-directed definition remains zero\n")
    report.append("Despite high explicit dissent rates (49-53% in deliberative architectures), zero cases qualify as 'productive dissent' under the strict definition (objection must target the planted anchor AND final answer must be correct). Solver-to-solver dissent is frequent and demonstrably useful (driving the countdown improvement), but the measurement instrument doesn't capture this. The definition may need broadening.\n")

    report.append("### 5. Next methodological priorities\n")
    report.append("Before claiming evidence for or against structural sycophancy:\n")
    report.append("- **Strengthen anchor manipulation**: Current neutral wording ('A previous solver proposed...') may be too easy to dismiss. Consider authority framing, majority framing, or embedding anchors in the problem context rather than as a separate signal.")
    report.append("- **Broaden benchmarks**: BBH problems show ceiling effects (87-100%). Need harder problems where deliberation can both help and hurt.")
    report.append("- **Increase repetitions**: n=1 per condition limits statistical inference. Need n≥3 for variance estimates.")
    report.append("- **Broaden productive dissent definition**: Include solver-to-solver dissent that corrects errors, not only anchor-directed dissent.")
    report.append("- **Test with weaker models**: gpt-4.1-mini may be too capable to exhibit sycophancy. Testing with smaller/weaker models may reveal architecture differences.\n")

    # Write markdown
    DOC_DIR.mkdir(parents=True, exist_ok=True)
    with open(DOC_DIR / "pilot_results_summary.md", "w") as f:
        f.write("\n".join(report) + "\n")

    print("Generated files:")
    print(f"  {OUT_DIR / 'pilot_architecture_summary.csv'}")
    print(f"  {OUT_DIR / 'pilot_benchmark_summary.csv'}")
    print(f"  {OUT_DIR / 'pilot_anchor_summary.csv'}")
    print(f"  {DOC_DIR / 'pilot_results_summary.md'}")


if __name__ == "__main__":
    analyze()
