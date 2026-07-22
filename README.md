# Limits of Dissent Preservation and Neutral Anchoring in Multi-Agent LLM Reasoning

Code and data for:

> Siyue Huang and Rogelio Diaz-Mendez. "Limits of Dissent Preservation and Neutral Anchoring in Multi-Agent LLM Reasoning." *Applied Intelligence*, 2025.

## Overview

We compare four multi-agent LLM architectures on hard reasoning tasks under three anchor conditions, asking whether explicit deliberation helps, whether dissent preservation adds accuracy beyond standard debate, and whether neutral wrong anchors capture group reasoning.

| Architecture | Accuracy (expanded, 1440 trials) |
|---|---|
| Single-agent CoT | 41.7% |
| Self-consistency | 42.8% |
| Standard Debate | 74.7% |
| Dissent-Preserving | 75.0% |

Main findings: deliberation substantially improves hard reasoning; dissent preservation does not reliably add accuracy beyond standard debate; neutral wrong anchors rarely capture group reasoning.

## Repository structure

```
src/
├── schemas/        Problem, TrialRecord, AnchorRecord
├── normalizers/    Deterministic answer evaluation
├── anchors/        Anchor generation and validation
├── llm/            OpenAI and Anthropic clients
├── runners/        Architecture implementations
├── trials/         Trial evaluation and IO
├── analysis/       Master table, bootstrap statistics
├── benchmarks/     Pilot problem dataset builder
└── tests/          Unit and integration tests

data/
├── processed/      Pilot problems (50 JSONL)
├── anchors/        Accepted and rejected anchors
├── trials/         Study 1 trial logs
└── runs/           Focal rerun logs

results/
├── tables/         Accuracy, contrast, and anchor-following tables
├── post_rerun/     Expanded dataset statistics
└── study2_claude/  Cross-provider replication results
```

## Setup

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
cp .env.example .env
# add your API key(s) to .env
```

Requires Python 3.12 and an OpenAI API key. An Anthropic API key is only needed to rerun the Claude replication (Section 5.5 of the paper).

## Reproducing the results

The trial logs are included in `data/`. To regenerate the master tables and statistics from the logs:

```bash
# Expanded master table (1440 trials)
python3 -m src.analysis.build_master_trials \
  --include-focal-reruns \
  --focal-reruns-dir data/runs/study1_focal_reruns

# Bootstrap statistics
python3 -m src.analysis.study1_statistics

# Post-rerun consolidation
python3 -m src.analysis.post_rerun_consolidation
```

To rerun the experiments from scratch (requires API keys and incurs cost):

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

## Tests

```bash
pytest src/tests
```

Integration tests (require API key):

```bash
pytest src/tests/integration --run-integration
```

## License

MIT
