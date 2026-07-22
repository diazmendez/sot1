# Invalid Run: Dissent-Preserving Dirty State

## Metadata

- Date: 2026-06-23 19:53–19:59 CEST
- Git commit: 1bea1dc
- Process PID: 281327 (killed)

## Reason invalid

1. Dissent-Preserving pilot was started before Spec 007 was finalized.
2. It ran while the working tree had uncommitted Standard Debate BBH formatting fixes (answer_label schema, normalizer enhancement).
3. It ran before Standard Debate was rerun with the corrected BBH schema/normalizer.
4. The trial data is from a dirty, intermediate codebase state and cannot be meaningfully compared to other runs.

## Actions taken

- Process PID 281327 killed.
- Output file moved from `data/trials/dissent_preserving_pilot_trials.jsonl` to `data/trials/invalid_dissent_preserving_pilot_trials_pre_spec_dirty_state.jsonl`.

## Statement

This run must not be used for analysis or paper claims.
