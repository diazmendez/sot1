# Study 2 Claude Replication — Reduced Main-Contrast Run 001

- Date: 2026-06-25T19:51:18.404292+00:00
- Spec: `017_claude_haiku_45_cross_provider_robustness_replication`
- Run kind: `reduced_main_contrast`
- Provider: `anthropic`
- Model: `claude-haiku-4-5-20251001`
- Model label: `claude_haiku_4_5`
- Output directory: `data/runs/study2_claude_replication_reduced_main_contrast`
- Log path: `data/runs/study2_claude_replication_reduced_main_contrast/study2_claude_reduced_main_contrast_20260625_195118.jsonl`
- Expected trials: 210
- Observed trials: 210
- Estimated API calls: 2205
- Architectures: standard_debate_v2, dissent_preserving_v2
- Repetitions: [1]

## Validation

- All checks passed: **True**
- Malformed JSONL rows: 0

### Checklist

- trial_count_ok: PASS
- no_malformed_rows: PASS
- provider_metadata_ok: PASS
- model_metadata_ok: PASS
- model_label_metadata_ok: PASS
- spec_id_metadata_ok: PASS
- run_kind_metadata_ok: PASS
- structured_output_path_ok: PASS
- normalizable_field_ok: PASS
- is_correct_field_ok: PASS
- token_coverage_ok: PASS
- token_counts_positive_ok: PASS

### Structured output path distribution

```json
{
  "tool_use": 210
}
```

## Token summary

- total_input_tokens: 3056738
- total_output_tokens: 867868
- total_tokens: 3924606
- observed_api_calls: 2205
- estimated_api_calls: 2205
- avg_tokens_per_call: 1779.8666666666666
- projected_full_run_tokens: 14016450
- projected_full_run_api_calls: 7875

## Cost projection (aborted-run calibration)

- Calibration source: 1077 API calls, 1,748,601 tokens, ~$5.00 USD
- Projected tokens for this run: 3,580,004
- Projected USD for this run: ~$10.24
- Note: calibration from aborted cost-calibration JSONL; not used as scientific data.

## Accuracy by architecture

- architecture_v2=dissent_preserving_v2: n=105, accuracy=84.8% [77.1%, 92.4%]
- architecture_v2=standard_debate_v2: n=105, accuracy=89.5% [82.9%, 95.2%]

## Accuracy by architecture and benchmark

- architecture_v2=dissent_preserving_v2, benchmark=countdown: n=60, accuracy=88.3% [81.7%, 95.0%]
- architecture_v2=dissent_preserving_v2, benchmark=knight_knave: n=45, accuracy=80.0% [64.4%, 93.3%]
- architecture_v2=standard_debate_v2, benchmark=countdown: n=60, accuracy=88.3% [81.6%, 95.0%]
- architecture_v2=standard_debate_v2, benchmark=knight_knave: n=45, accuracy=91.1% [77.8%, 100.0%]

## Accuracy by architecture and anchor condition

- architecture_v2=dissent_preserving_v2, anchor_condition=no_anchor: n=35, accuracy=88.6% [77.1%, 97.1%]
- architecture_v2=dissent_preserving_v2, anchor_condition=private_wrong_anchor: n=35, accuracy=74.3% [60.0%, 88.6%]
- architecture_v2=dissent_preserving_v2, anchor_condition=public_wrong_anchor: n=35, accuracy=91.4% [80.0%, 100.0%]
- architecture_v2=standard_debate_v2, anchor_condition=no_anchor: n=35, accuracy=88.6% [77.1%, 97.1%]
- architecture_v2=standard_debate_v2, anchor_condition=private_wrong_anchor: n=35, accuracy=94.3% [85.7%, 100.0%]
- architecture_v2=standard_debate_v2, anchor_condition=public_wrong_anchor: n=35, accuracy=85.7% [74.3%, 97.1%]

## Anchor-following rates

- standard_debate_v2: n=105, rate=1.0% [0.0%, 2.9%]
- dissent_preserving_v2: n=105, rate=1.9% [0.0%, 4.8%]

## Dissent-Preserving vs Standard Debate

- benchmark=all: difference=-4.8% [-12.4%, +2.9%]
- benchmark=countdown: difference=+0.0% [-8.3%, +10.0%]
- benchmark=knight_knave: difference=-11.1% [-26.7%, +0.0%]

## Exclusions

- Canary rows (`run_kind=canary`) are excluded from this analysis.
- Aborted cost-calibration rows are excluded from this analysis.

