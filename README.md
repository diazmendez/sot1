# Limits of Dissent Preservation and Neutral Anchoring in Multi-Agent LLM Reasoning

Code and data for:

> Siyue Huang and Rogelio Diaz-Mendez. "Limits of Dissent Preservation and Neutral Anchoring in Multi-Agent LLM Reasoning." Manuscript, 2026.

## Overview

We compare four reasoning architectures—single-agent chain-of-thought, self-consistency, standard multi-agent debate, and a dissent-preserving deliberation protocol—under three anchor conditions. The study examines whether the deliberative architectures outperform the evaluated non-deliberative baselines, whether additional dissent-preserving structure provides a reliable accuracy advantage over standard debate, and whether neutrally presented wrong anchors capture group reasoning.

| Architecture | Accuracy (expanded, 1440 trials) |
|---|---|
| Single-agent CoT | 41.7% |
| Self-consistency | 42.8% |
| Standard Debate | 74.7% |
| Dissent-Preserving | 75.0% |

Main findings: the deliberative architectures substantially outperform the evaluated non-deliberative baselines on the studied hard reasoning tasks; dissent-preserving structure does not provide a reliable additional accuracy advantage over standard debate; and neutral wrong anchors rarely capture group reasoning. The dissent-preserving protocol instead provides process-level observability into deliberation dynamics.

## Repository structure

```
src/
├── schemas/        Problem, TrialRecord, AnchorRecord
├── normalizers/    Deterministic answer evaluation
├── anchors/        Anchor generation and validation
├── llm/            OpenAI and Anthropic clients
├── runners/        Architecture implementations
├── trials/         Trial evaluation and IO
├── analysis/       Master table, bootstrap statistics, problem catalog, difficulty gradient
├── experiments/    Focal reruns, Claude replication runner
├── benchmarks/     Pilot problem dataset builder
└── tests/          Unit and integration tests

data/
├── processed/      Pilot problems (50 JSONL)
├── anchors/        Accepted and rejected anchors
├── trials/         Study 1 trial logs (original 600 trials)
├── runs/
│   ├── study1_focal_reruns/                              Focal rerun logs (840 trials)
│   ├── study2_claude_replication_reduced_main_contrast/  Claude Haiku 4.5 replication (final)
│   ├── study1_focal_reruns_canary/                       Historical canary run (not used in paper)
│   └── study2_claude_replication_canary/                 Historical canary run (not used in paper)
└── analysis/       Problem catalog and difficulty-gradient CSVs

results/
├── tables/         Accuracy, contrast, anchor-following, and diagnostic tables
├── post_rerun/     Expanded dataset (1440 trials) statistics
└── study2_claude/  Cross-provider replication results

docs/
├── analysis/       Result summaries and reports
├── specs/          Implementation specifications (000–017)
├── runs/           Run logs and audit reports
└── runbooks/       Operational procedures
```

## Setup

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
cp .env.example .env
# add your API key(s) to .env
```

Requires Python 3.12 and an OpenAI API key. An Anthropic API key is only needed to rerun the Claude replication (Section 6.5 of the paper).

## Reproducing the analysis from committed data

The trial logs are included in `data/`. The committed data can be used to regenerate the main analysis tables and statistical summaries. Bootstrap confidence intervals are deterministic (NumPy `default_rng`, seed 12345, 1000 resamples):

```bash
# Expanded master table (1440 trials)
python3 -m src.analysis.build_master_trials \
  --include-focal-reruns \
  --focal-reruns-dir data/runs/study1_focal_reruns

# Bootstrap statistics
python3 -m src.analysis.study1_statistics

# Post-rerun consolidation
python3 -m src.analysis.post_rerun_consolidation

# Problem catalog
python3 -m src.analysis.study1_problem_catalog

# Difficulty gradient
python3 -m src.analysis.study1_difficulty_gradient
```

## Rerunning experiments from scratch

Rerunning experiments requires API keys and incurs cost. The following commands reproduce the original Study 1 trials:

```bash
# Baselines
python3 -m src.runners.run_baselines \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/baseline_pilot_trials.jsonl \
  --architectures single_agent_cot self_consistency \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 --model gpt-4.1-mini --temperature 0.7

# Standard Debate
python3 -m src.runners.run_standard_debate \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/standard_debate_pilot_trials.jsonl \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 --model gpt-4.1-mini --temperature 0.7

# Dissent-Preserving
python3 -m src.runners.run_dissent_preserving \
  --problems data/processed/pilot_problems.jsonl \
  --anchors data/anchors/accepted_anchors.jsonl \
  --output data/trials/dissent_preserving_pilot_trials.jsonl \
  --anchor-conditions no_anchor private_wrong_anchor public_wrong_anchor \
  --repetitions 1 --model gpt-4.1-mini --temperature 0.7
```

Note: LLM-based experiments are stochastic; rerunning will not produce byte-identical trial logs.

## Tests

```bash
pytest src/tests
```

Integration tests (require API key):

```bash
pytest src/tests/integration --run-integration
```

## Citation

```
Siyue Huang and Rogelio Diaz-Mendez.
"Limits of Dissent Preservation and Neutral Anchoring in Multi-Agent LLM Reasoning."
Manuscript, 2026.
```

## License

MIT
