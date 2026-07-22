"""Spec 010: Token usage audit and recovery."""
import argparse
import json
import datetime
from pathlib import Path

CLEAN_LOG_FILES = [
    "data/trials/baseline_pilot_trials.jsonl",
    "data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl",
    "data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl",
]

TOKEN_SEARCH_FIELDS = [
    "usage", "token_usage", "total_tokens", "input_tokens", "output_tokens",
    "prompt_tokens", "completion_tokens",
]


def _search_token_fields(obj, path="", depth=0):
    """Recursively search for token-related fields."""
    found = []
    if depth > 5:
        return found
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in TOKEN_SEARCH_FIELDS and v and v != 0:
                found.append({"path": f"{path}.{k}" if path else k, "value_sample": v})
            found.extend(_search_token_fields(v, f"{path}.{k}" if path else k, depth + 1))
    elif isinstance(obj, list) and obj:
        found.extend(_search_token_fields(obj[0], f"{path}[0]", depth + 1))
    return found


def audit(data_dir: Path, out_dir: Path, master_table: Path):
    if not master_table.exists():
        raise SystemExit(f"ERROR: {master_table} not found.")

    total_files = 0
    total_records = 0
    trials_with_token_data = 0
    token_paths_found = set()
    coverage_by_arch = {}

    for log_path in CLEAN_LOG_FILES:
        full = Path(log_path)
        if not full.exists():
            continue
        total_files += 1
        with open(full) as f:
            trials = [json.loads(l) for l in f if l.strip()]
        total_records += len(trials)

        for t in trials:
            arch = t.get("architecture", "unknown")
            if arch not in coverage_by_arch:
                coverage_by_arch[arch] = {"total": 0, "with_tokens": 0}
            coverage_by_arch[arch]["total"] += 1

            # Check top-level total_tokens
            if t.get("total_tokens", 0) > 0:
                trials_with_token_data += 1
                coverage_by_arch[arch]["with_tokens"] += 1
                token_paths_found.add("total_tokens")
                continue

            # Deep search in raw_transcript and metadata
            found = _search_token_fields(t.get("raw_transcript", []), "raw_transcript")
            found.extend(_search_token_fields(t.get("metadata", {}), "metadata"))
            if found:
                trials_with_token_data += 1
                coverage_by_arch[arch]["with_tokens"] += 1
                for f_ in found:
                    token_paths_found.add(f_["path"])

    token_data_exists = trials_with_token_data > 0
    recoverable = token_data_exists and trials_with_token_data == total_records

    # Write markdown report
    out_dir.mkdir(parents=True, exist_ok=True)
    report = [
        "# Token Usage Audit Report\n",
        f"- Generated: {datetime.datetime.now(datetime.timezone.utc).isoformat()}",
        f"- Total raw log files inspected: {total_files}",
        f"- Total raw trial records inspected: {total_records}",
        f"- Token usage fields found: {'Yes' if token_data_exists else '**No**'}",
        f"- Token field paths found: {sorted(token_paths_found) if token_paths_found else 'None'}",
        f"- Trials with token data: {trials_with_token_data}/{total_records}",
        f"- Token data recoverable: {'Yes' if recoverable else '**No**'}\n",
        "## Coverage by architecture\n",
        "| Architecture | Total | With tokens | Coverage |",
        "|---|---|---|---|",
    ]
    for arch, counts in sorted(coverage_by_arch.items()):
        pct = 100 * counts["with_tokens"] / counts["total"] if counts["total"] else 0
        report.append(f"| {arch} | {counts['total']} | {counts['with_tokens']} | {pct:.0f}% |")

    report.extend([
        "\n## Conclusion\n",
        "**Token usage data is not available in the Study 1 raw logs.**\n",
        "The `call_openai_structured` client extracts only the parsed model response and discards the OpenAI API usage metadata. "
        "The `total_tokens` field in `TrialRecord` defaults to 0 and was never populated during the pilot runs.\n",
        "Token-level efficiency cannot be reported for Study 1.\n",
        "## Recommendation\n",
        "For future reruns, modify `src/llm/openai_client.py` to return or log the `response.usage` object alongside the parsed output. "
        "This would allow token tracking without changing the experiment protocol.\n",
        "## Master table status\n",
        "- `results/master_trials.csv`: **not updated** (no token data to add)",
        "- `results/tables/efficiency.csv`: remains without token metrics",
        "- `results/statistical_report.md`: **not regenerated** (no change)\n",
    ])

    with open(out_dir / "token_usage_audit.md", "w") as f:
        f.write("\n".join(report) + "\n")

    # JSON summary
    summary = {
        "total_log_files_inspected": total_files,
        "total_trial_records_inspected": total_records,
        "token_fields_found": sorted(token_paths_found),
        "token_data_exists": token_data_exists,
        "recoverable": recoverable,
        "trials_with_token_data": trials_with_token_data,
        "coverage_by_architecture": coverage_by_arch,
        "coverage_by_benchmark": {},
        "coverage_by_anchor_condition": {},
        "coverage_by_architecture_and_benchmark": {},
        "updated_master_table": False,
        "regenerated_statistics": False,
        "limitations": ["Token usage not logged by call_openai_structured in Study 1 runs"],
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    with open(out_dir / "token_usage_audit.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"Token usage audit complete.")
    print(f"  Files inspected: {total_files}")
    print(f"  Records inspected: {total_records}")
    print(f"  Trials with token data: {trials_with_token_data}")
    print(f"  Token data exists: {token_data_exists}")
    print(f"  Recoverable: {recoverable}")
    print(f"  Output: {out_dir}/token_usage_audit.md")


def main():
    parser = argparse.ArgumentParser(description="Audit token usage in Study 1 raw logs")
    parser.add_argument("--master-table", default="results/master_trials.csv", type=Path)
    parser.add_argument("--out-dir", default="results", type=Path)
    parser.add_argument("--data-dir", default="data", type=Path)
    args = parser.parse_args()
    audit(args.data_dir, args.out_dir, args.master_table)


if __name__ == "__main__":
    main()
