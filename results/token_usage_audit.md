# Token Usage Audit Report

- Generated: 2026-06-24T16:58:39.981264+00:00
- Total raw log files inspected: 3
- Total raw trial records inspected: 600
- Token usage fields found: **No**
- Token field paths found: None
- Trials with token data: 0/600
- Token data recoverable: **No**

## Coverage by architecture

| Architecture | Total | With tokens | Coverage |
|---|---|---|---|
| dissent_preserving | 150 | 0 | 0% |
| self_consistency | 150 | 0 | 0% |
| single_agent_cot | 150 | 0 | 0% |
| standard_debate | 150 | 0 | 0% |

## Conclusion

**Token usage data is not available in the Study 1 raw logs.**

The `call_openai_structured` client extracts only the parsed model response and discards the OpenAI API usage metadata. The `total_tokens` field in `TrialRecord` defaults to 0 and was never populated during the pilot runs.

Token-level efficiency cannot be reported for Study 1.

## Recommendation

For future reruns, modify `src/llm/openai_client.py` to return or log the `response.usage` object alongside the parsed output. This would allow token tracking without changing the experiment protocol.

## Master table status

- `results/master_trials.csv`: **not updated** (no token data to add)
- `results/tables/efficiency.csv`: remains without token metrics
- `results/statistical_report.md`: **not regenerated** (no change)

