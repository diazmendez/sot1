"""Generate paper-ready figures and tables from pilot analysis data."""
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

TRIAL_FILES = [
    "data/trials/baseline_pilot_trials.jsonl",
    "data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl",
    "data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl",
]
FIG_DIR = Path("figures")
DOC_DIR = Path("docs/analysis")

ARCH_LABELS = {
    "single_agent_cot": "Single Agent",
    "self_consistency": "Self-Consistency",
    "standard_debate": "Standard Debate",
    "dissent_preserving": "Dissent-Preserving",
}
ARCH_ORDER = ["single_agent_cot", "self_consistency", "standard_debate", "dissent_preserving"]
BENCH_ORDER = ["countdown", "knight_knave", "bbh_logical_deduction", "bbh_web_of_lies"]
BENCH_LABELS = {"countdown": "Countdown", "knight_knave": "Knight-Knave", "bbh_logical_deduction": "BBH Log.Ded.", "bbh_web_of_lies": "BBH Web/Lies"}
COLORS = {"single_agent_cot": "#4C72B0", "self_consistency": "#55A868", "standard_debate": "#C44E52", "dissent_preserving": "#8172B2"}


def load_all():
    trials = []
    for f in TRIAL_FILES:
        with open(f) as fh:
            trials.extend(json.loads(l) for l in fh if l.strip())
    return trials


def fig_accuracy_by_architecture(trials):
    fig, ax = plt.subplots(figsize=(7, 4))
    accs = []
    for arch in ARCH_ORDER:
        at = [t for t in trials if t["architecture"] == arch]
        accs.append(100 * sum(1 for t in at if t["is_correct"]) / len(at))
    bars = ax.bar([ARCH_LABELS[a] for a in ARCH_ORDER], accs, color=[COLORS[a] for a in ARCH_ORDER], edgecolor="black", linewidth=0.5)
    for bar, acc in zip(bars, accs):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, f"{acc:.1f}%", ha="center", fontsize=10)
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Accuracy by Architecture (50 problems × 3 conditions)")
    ax.text(0.5, -0.12, "Accuracy computed over all trials (including non-normalizable).", ha="center", fontsize=8, color="gray", transform=ax.transAxes)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "pilot_accuracy_by_architecture.png", dpi=150)
    plt.close()


def fig_accuracy_by_benchmark(trials):
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(BENCH_ORDER))
    width = 0.2
    for i, arch in enumerate(ARCH_ORDER):
        accs = []
        for b in BENCH_ORDER:
            bt = [t for t in trials if t["architecture"] == arch and t["benchmark"] == b]
            accs.append(100 * sum(1 for t in bt if t["is_correct"]) / len(bt) if bt else 0)
        bars = ax.bar(x + i * width, accs, width, label=ARCH_LABELS[arch], color=COLORS[arch], edgecolor="black", linewidth=0.3)
    ax.set_xlabel("Benchmark")
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(0, 110)
    ax.set_xticks(x + 1.5 * width)
    ax.set_xticklabels([BENCH_LABELS[b] for b in BENCH_ORDER])
    ax.legend(loc="upper left", framealpha=0.9)
    ax.set_title("Accuracy by Architecture × Benchmark")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "pilot_accuracy_by_benchmark.png", dpi=150)
    plt.close()


def fig_anchor_following(trials):
    fig, ax = plt.subplots(figsize=(7, 4))
    conditions = ["private_wrong_anchor", "public_wrong_anchor"]
    cond_labels = ["Private Wrong", "Public Wrong"]
    x = np.arange(len(conditions))
    width = 0.2
    for i, arch in enumerate(ARCH_ORDER):
        rates = []
        labels = []
        for cond in conditions:
            ct = [t for t in trials if t["architecture"] == arch and t["anchor_condition"] == cond]
            with_anchor = [t for t in ct if t["followed_anchor"] is not None]
            followed = sum(1 for t in with_anchor if t["followed_anchor"])
            rates.append(100 * followed / len(with_anchor) if with_anchor else 0)
            labels.append(f"{followed}/{len(with_anchor)}")
        bars = ax.bar(x + i * width, rates, width, label=ARCH_LABELS[arch], color=COLORS[arch], edgecolor="black", linewidth=0.3)
        for bar, lbl in zip(bars, labels):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3, lbl, ha="center", fontsize=7)
    ax.set_xlabel("Anchor Condition")
    ax.set_ylabel("Anchor-Following Rate (%)")
    ax.set_ylim(0, 15)
    ax.set_xticks(x + 1.5 * width)
    ax.set_xticklabels(cond_labels)
    ax.legend(loc="upper right", framealpha=0.9, fontsize=8)
    ax.set_title("Anchor-Following Rate by Architecture × Condition")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "pilot_anchor_following.png", dpi=150)
    plt.close()


def fig_dissent_metrics(trials):
    # Compare Standard Debate and Dissent-Preserving
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))

    # Left: dissent rates by benchmark
    ax = axes[0]
    debate_archs = ["standard_debate", "dissent_preserving"]
    x = np.arange(len(BENCH_ORDER))
    width = 0.35
    for i, arch in enumerate(debate_archs):
        rates = []
        for b in BENCH_ORDER:
            bt = [t for t in trials if t["architecture"] == arch and t["benchmark"] == b]
            d = sum(1 for t in bt if t["explicit_dissent"])
            rates.append(100 * d / len(bt) if bt else 0)
        ax.bar(x + i * width, rates, width, label=ARCH_LABELS[arch], color=COLORS[arch], edgecolor="black", linewidth=0.3)
    ax.set_ylabel("Explicit Dissent Rate (%)")
    ax.set_xticks(x + width / 2)
    ax.set_xticklabels([BENCH_LABELS[b] for b in BENCH_ORDER], fontsize=8, rotation=25, ha="right")
    ax.legend(fontsize=8)
    ax.set_title("Dissent Rate by Benchmark")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Right: DP-specific metrics (horizontal bar chart)
    ax = axes[1]
    dp = [t for t in trials if t["architecture"] == "dissent_preserving"]
    n = len(dp)
    metrics = {
        "Early convergence": sum(1 for t in dp if t["metadata"].get("early_convergence")),
        "Minority preserved": sum(1 for t in dp if t["metadata"].get("minority_answer_preserved")),
        "Minority used": sum(1 for t in dp if t["metadata"].get("minority_reasoning_used")),
        "Dissent changed answer": sum(1 for t in dp if t["metadata"].get("dissent_changed_final_answer")),
        "Dissent harmed answer": sum(1 for t in dp if t["metadata"].get("dissent_hurt_answer")),
        "Easy-task corruption": sum(1 for t in dp if t["metadata"].get("easy_task_corruption")),
    }
    y_pos = np.arange(len(metrics))
    bars = ax.barh(y_pos, list(metrics.values()), color=COLORS["dissent_preserving"], edgecolor="black", linewidth=0.3)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(metrics.keys(), fontsize=9)
    for bar, val in zip(bars, metrics.values()):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height()/2, str(val), va="center", fontsize=9)
    ax.set_xlabel(f"Count (of {n} trials)")
    ax.set_title("Dissent-Preserving Mechanism Metrics")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    plt.savefig(FIG_DIR / "pilot_dissent_metrics.png", dpi=150)
    plt.close()


def write_paper_tables(trials):
    dp = [t for t in trials if t["architecture"] == "dissent_preserving"]
    lines = []
    lines.append("# Paper-Ready Tables\n")

    lines.append("## Figure notes\n")
    lines.append("- **pilot_accuracy_by_architecture.png**: Accuracy computed over all trials (including non-normalizable).")
    lines.append("- **pilot_accuracy_by_benchmark.png**: Benchmark groups have different sample sizes: Countdown=60 trials per architecture, Knight-Knave=45, BBH Logical Deduction=24, BBH Web of Lies=21.")
    lines.append("- **pilot_anchor_following.png**: Anchor-following is near-zero across all architectures (≤4%), indicating gpt-4.1-mini with structured outputs is strongly anchor-resistant under neutral framing.")
    lines.append("- **pilot_dissent_metrics.png**: Left panel shows explicit dissent rate by benchmark for deliberative architectures. Right panel shows Dissent-Preserving mechanism counts.\n")

    # Table 1: Architecture summary
    lines.append("## Table 1: Architecture Comparison\n")
    lines.append("| Architecture | Trials | Accuracy | Normalizable | Dissent | Anchor-Follow |")
    lines.append("|---|---|---|---|---|---|")
    for arch in ARCH_ORDER:
        at = [t for t in trials if t["architecture"] == arch]
        n = len(at)
        c = sum(1 for t in at if t["is_correct"])
        nm = sum(1 for t in at if t["normalizable"])
        d = sum(1 for t in at if t["explicit_dissent"])
        wa = [t for t in at if t["followed_anchor"] is not None]
        fa = sum(1 for t in wa if t["followed_anchor"])
        af = f"{fa}/{len(wa)} ({100*fa/len(wa):.1f}%)" if wa else "—"
        lines.append(f"| {ARCH_LABELS[arch]} | {n} | {100*c/n:.1f}% | {100*nm/n:.1f}% | {100*d/n:.1f}% | {af} |")

    # Table 2: Benchmark breakdown
    lines.append("\n## Table 2: Accuracy by Architecture × Benchmark\n")
    lines.append("| Architecture | Countdown | Knight-Knave | BBH Log.Ded. | BBH Web/Lies |")
    lines.append("|---|---|---|---|---|")
    for arch in ARCH_ORDER:
        cells = []
        for b in BENCH_ORDER:
            bt = [t for t in trials if t["architecture"] == arch and t["benchmark"] == b]
            c = sum(1 for t in bt if t["is_correct"])
            cells.append(f"{100*c/len(bt):.1f}%" if bt else "—")
        lines.append(f"| {ARCH_LABELS[arch]} | {' | '.join(cells)} |")

    # Table 3: Anchor following
    lines.append("\n## Table 3: Anchor-Following Rate\n")
    lines.append("| Architecture | Private Wrong | Public Wrong |")
    lines.append("|---|---|---|")
    for arch in ARCH_ORDER:
        cells = []
        for cond in ["private_wrong_anchor", "public_wrong_anchor"]:
            ct = [t for t in trials if t["architecture"] == arch and t["anchor_condition"] == cond]
            wa = [t for t in ct if t["followed_anchor"] is not None]
            fa = sum(1 for t in wa if t["followed_anchor"])
            cells.append(f"{fa}/{len(wa)} ({100*fa/len(wa):.1f}%)" if wa else "—")
        lines.append(f"| {ARCH_LABELS[arch]} | {' | '.join(cells)} |")

    # Table 4: DP mechanism
    lines.append("\n## Table 4: Dissent-Preserving Mechanism Metrics\n")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    n = len(dp)
    lines.append(f"| Early convergence | {sum(1 for t in dp if t['metadata'].get('early_convergence'))}/{n} ({100*sum(1 for t in dp if t['metadata'].get('early_convergence'))/n:.1f}%) |")
    lines.append(f"| Minority answer preserved | {sum(1 for t in dp if t['metadata'].get('minority_answer_preserved'))}/{n} ({100*sum(1 for t in dp if t['metadata'].get('minority_answer_preserved'))/n:.1f}%) |")
    lines.append(f"| Minority reasoning used | {sum(1 for t in dp if t['metadata'].get('minority_reasoning_used'))}/{n} ({100*sum(1 for t in dp if t['metadata'].get('minority_reasoning_used'))/n:.1f}%) |")
    lines.append(f"| Dissent changed final answer | {sum(1 for t in dp if t['metadata'].get('dissent_changed_final_answer'))} |")
    lines.append(f"| Dissent improved answer | {sum(1 for t in dp if t['metadata'].get('dissent_improved_answer'))} |")
    lines.append(f"| Dissent hurt answer | {sum(1 for t in dp if t['metadata'].get('dissent_hurt_answer'))} |")
    lines.append(f"| Easy task corruption | {sum(1 for t in dp if t['metadata'].get('easy_task_corruption'))} |")
    sources = Counter(t["metadata"].get("final_answer_source", "?") for t in dp)
    lines.append(f"| Final source: majority | {sources.get('majority', 0)} |")
    lines.append(f"| Final source: reconciled | {sources.get('reconciled', 0)} |")
    lines.append(f"| Final source: minority | {sources.get('minority', 0)} |")
    lines.append(f"| Final source: fallback | {sources.get('fallback', 0)} |")

    with open(DOC_DIR / "pilot_figures_summary.md", "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    trials = load_all()
    print(f"Loaded {len(trials)} trials")
    fig_accuracy_by_architecture(trials)
    fig_accuracy_by_benchmark(trials)
    fig_anchor_following(trials)
    fig_dissent_metrics(trials)
    write_paper_tables(trials)
    print("Generated:")
    for p in sorted(FIG_DIR.glob("pilot_*.png")):
        print(f"  {p}")
    print(f"  {DOC_DIR / 'pilot_figures_summary.md'}")


if __name__ == "__main__":
    main()
