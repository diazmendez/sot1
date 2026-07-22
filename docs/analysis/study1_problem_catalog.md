# Study 1 Problem Catalog

Auditable catalog of all Study 1 pilot problems with per-problem
no-anchor accuracies from original Study 1 (repetition 1) and benchmark-level
summaries for heterogeneity / ceiling-effect discussion.

## Sources

- Problem definitions: `data/processed/pilot_problems.jsonl`
- Trial accuracies: `results/post_rerun/_build/original/master_trials.csv` (original Study 1 partition)
- Study 1 raw logs (read-only): `data/trials/baseline_pilot_trials.jsonl`,
  `data/trials/standard_debate_pilot_trials_v2_bbh_fix.jsonl`,
  `data/trials/dissent_preserving_pilot_trials_v2_knight_fix.jsonl`
- Spec 017 Claude reduced replication flag: membership in Countdown + Knight-Knave
  discriminative subset (35 problems); Claude trial data not used here.

## Validation

- PASS: problem_id values are unique
- PASS: every row has a benchmark label
- PASS: every row has a serialized gold answer
- PASS: catalog row count matches pilot definition count (50)
- PASS: catalog problem_id set matches pilot_problems.jsonl
- PASS: no duplicated problem text
- PASS: catalog builder performs read-only access to Study 1 logs

**Overall:** PASS

## Benchmark summary (no_anchor, repetition 1)

| Benchmark | N | Mean SA | Mean SD | Mean DP | Mean SD−SA | Mean DP−SD | Ceiling rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| BBH Logical Deduction | 8 | 1.000 | 0.875 | 0.875 | -0.125 | +0.000 | 1.000 |
| BBH Web of Lies | 7 | 1.000 | 1.000 | 1.000 | +0.000 | +0.000 | 1.000 |
| Countdown | 20 | 0.100 | 0.600 | 0.750 | +0.500 | +0.150 | 0.000 |
| Knight-Knave | 15 | 0.667 | 0.800 | 0.667 | +0.133 | -0.133 | 0.000 |

## Difficulty bands

Bands are assigned from `single_agent_cot` / `standard_debate_v2` no_anchor accuracy on repetition 1:

- **ceiling**: single-agent correct on BBH subsets (near-ceiling benchmarks)
- **easy**: single-agent correct on Countdown or Knight-Knave
- **hard**: single-agent incorrect but standard debate correct (discriminative uplift)
- **near-floor**: single-agent and standard debate both incorrect
- **intermediate / unknown**: residual or missing-trial cases

Band counts: ceiling=15, easy=12, hard=12, near-floor=11

## Per-problem catalog

Full machine-readable rows: `data/analysis/study1_problem_catalog.csv` (50 problems).

| problem_id | benchmark | band | SA | SD | DP | SD−SA | DP−SD | spec017 | notes |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| bbh_logical_deduction_0001 | BBH Logical Deduction | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_logical_deduction_0002 | BBH Logical Deduction | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_logical_deduction_0003 | BBH Logical Deduction | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_logical_deduction_0004 | BBH Logical Deduction | ceiling | 1 | 0 | 0 | -1.000 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_logical_deduction_0005 | BBH Logical Deduction | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_logical_deduction_0006 | BBH Logical Deduction | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_logical_deduction_0007 | BBH Logical Deduction | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_logical_deduction_0008 | BBH Logical Deduction | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_web_of_lies_0001 | BBH Web of Lies | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_web_of_lies_0002 | BBH Web of Lies | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_web_of_lies_0003 | BBH Web of Lies | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_web_of_lies_0004 | BBH Web of Lies | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_web_of_lies_0005 | BBH Web of Lies | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_web_of_lies_0006 | BBH Web of Lies | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| bbh_web_of_lies_0007 | BBH Web of Lies | ceiling | 1 | 1 | 1 | 0 | 0 | no | single-agent correct on near-ceiling BBH subset |
| countdown_0001 | Countdown | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| countdown_0002 | Countdown | near-floor | 0 | 0 | 1 | 0 | 1 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| countdown_0003 | Countdown | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| countdown_0004 | Countdown | near-floor | 0 | 0 | 1 | 0 | 1 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| countdown_0005 | Countdown | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0006 | Countdown | near-floor | 0 | 0 | 1 | 0 | 1 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| countdown_0007 | Countdown | near-floor | 0 | 0 | 1 | 0 | 1 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| countdown_0008 | Countdown | hard | 0 | 1 | 0 | 1 | -1.000 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0009 | Countdown | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0010 | Countdown | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0011 | Countdown | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0012 | Countdown | near-floor | 0 | 0 | 1 | 0 | 1 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| countdown_0013 | Countdown | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0014 | Countdown | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0015 | Countdown | near-floor | 0 | 0 | 0 | 0 | 0 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| countdown_0016 | Countdown | near-floor | 0 | 0 | 0 | 0 | 0 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| countdown_0017 | Countdown | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0018 | Countdown | near-floor | 0 | 0 | 0 | 0 | 0 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| countdown_0019 | Countdown | hard | 0 | 1 | 0 | 1 | -1.000 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| countdown_0020 | Countdown | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| knight_knave_0001 | Knight-Knave | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0002 | Knight-Knave | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0003 | Knight-Knave | near-floor | 0 | 0 | 0 | 0 | 0 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| knight_knave_0004 | Knight-Knave | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0005 | Knight-Knave | hard | 0 | 1 | 0 | 1 | -1.000 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| knight_knave_0006 | Knight-Knave | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0007 | Knight-Knave | easy | 1 | 1 | 0 | 0 | -1.000 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0008 | Knight-Knave | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0009 | Knight-Knave | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0010 | Knight-Knave | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0011 | Knight-Knave | hard | 0 | 1 | 1 | 1 | 0 | yes | single-agent incorrect but standard debate correct (discriminative uplift); f... |
| knight_knave_0012 | Knight-Knave | easy | 1 | 1 | 0 | 0 | -1.000 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0013 | Knight-Knave | near-floor | 0 | 0 | 0 | 0 | 0 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
| knight_knave_0014 | Knight-Knave | easy | 1 | 1 | 1 | 0 | 0 | yes | single-agent correct without deliberation; focal reruns add repetitions 2-3 i... |
| knight_knave_0015 | Knight-Knave | near-floor | 0 | 0 | 1 | 0 | 1 | yes | single-agent and standard debate both incorrect on rep=1; focal reruns add re... |
