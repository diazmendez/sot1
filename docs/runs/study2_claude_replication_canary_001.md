# Study 2 Claude Replication — Canary Run 001

- Date: 2026-06-25T18:29:03.753978+00:00
- Spec: `017_claude_haiku_45_cross_provider_robustness_replication`
- Run kind: `canary`
- Provider: `anthropic`
- Model: `claude-haiku-4-5-20251001`
- Model label: `claude_haiku_4_5`
- Output directory: `data/runs/study2_claude_replication_canary`
- Selected problem IDs: ['countdown_0001', 'countdown_0002', 'knight_knave_0001', 'knight_knave_0002']
- Expected trials: 48
- Estimated API calls: 300
# Study 2 Claude Replication — Canary Validation

- Log path: `data/runs/study2_claude_replication_canary/study2_claude_canary_20260625_181011.jsonl`
- Trials: 48/48
- Malformed JSONL rows: 0
- All checks passed: **True**

## Checklist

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

## Structured output path distribution

```json
{
  "tool_use": 48
}
```

## Token summary

- total_input_tokens: 347915
- total_output_tokens: 84424
- total_tokens: 432339
- observed_api_calls: 300
- estimated_api_calls: 300
- avg_tokens_per_call: 1441.13
- projected_full_run_tokens: 11348898
- projected_full_run_api_calls: 7875

## Full-run projection

- Projected tokens for 7875 API calls: 11348898
- Cost estimate: multiply projected tokens by current Anthropic Haiku 4.5 pricing.

## Canary exclusion

- `run_kind=canary` rows must be excluded from all main Study 2 analyses.

