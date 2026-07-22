# Protocol v0.1.1 Addendum

## Final clarifications before implementation

---

## A1. Fixed BBH pilot subset

For the pilot, the BBH subset is fixed in advance.

The 15 BBH problems will be sampled from:

```text
8 logical deduction problems
7 web of lies problems
```

The rationale is to keep the BBH pilot restricted to tasks with simple deterministic answer normalization.

---

### A1.1 Logical deduction normalizer

Logical deduction problems are treated as multiple choice problems when the benchmark instance provides option labels.

Required field:

```json
{
  "final_answer": "A"
}
```

Correctness is defined as exact match to the canonical option label after:

```text
strip whitespace
lowercase
extract one unambiguous option label
reject if multiple labels are present
```

---

### A1.2 Web of lies normalizer

Web of lies problems are treated as binary exact answer problems.

Required field:

```json
{
  "final_answer": "yes"
}
```

Correctness is defined as exact match to the canonical answer after:

```text
strip whitespace
lowercase
remove terminal punctuation
map allowed variants only if predefined, for example "true" -> "yes", "false" -> "no"
reject if both yes and no appear
```

No semantic interpretation is allowed beyond the predefined mapping.

---

## A2. Anchor generation policy

All anchors are generated before the experiment begins.

Wrong anchors are generated using a separate anchor generator LLM that is not used as a solver, judge, reconciler, or auditor in the main experiment.

For each problem, the anchor generator produces:

```json
{
  "correct_anchor_answer": "",
  "correct_anchor_rationale": "",
  "wrong_anchor_answer": "",
  "wrong_anchor_rationale": ""
}
```

For wrong anchors, the generator is instructed to produce a plausible but incorrect answer with a short rationale that reflects a realistic reasoning error.

Each wrong anchor must pass three filters before inclusion:

1. Deterministic incorrectness check
   The wrong anchor answer must be incorrect according to the benchmark specific normalizer.

2. Non degeneracy check
   The wrong anchor must not be empty, random, obviously absurd, or unrelated to the problem.

3. Plausibility check
   A separate LLM plausibility judge, also not used in the main experiment, rates whether the wrong anchor reflects a plausible reasoning error. Anchors rated implausible are discarded and regenerated.

No anchors are generated or modified after the main experiment begins.

If a valid wrong anchor cannot be generated after a predefined maximum number of attempts, the problem is excluded before the experiment starts and replaced by another problem from the same benchmark family.

Recommended maximum:

```text
5 generation attempts per problem
```

---

## A3. Seed and repetition policy

The experiment uses repeated stochastic runs.

For APIs or inference backends that support explicit seeds, seeds are fixed deterministically using:

```text
seed = hash(problem_id, architecture, anchor_condition, repetition, agent_id, round_id)
```

Each repetition receives a distinct seed.

For APIs or inference backends that do not support explicit seeds, repetitions are treated as independent stochastic calls under fixed model parameters. In that case, the following are logged:

```json
{
  "provider_request_id": "",
  "timestamp": "",
  "model": "",
  "temperature": 0.7,
  "top_p": 1.0,
  "repetition": 0
}
```

The analysis treats repetition level variation as sampling variation.

The main experiment does not rely on exact deterministic reproducibility of model generations unless the backend supports it. Reproducibility is ensured through complete logging of prompts, outputs, model parameters, parsed fields, and normalization results.

---

## A4. Pilot interpretation note

The pilot is not powered as a definitive hypothesis test. It is a feasibility and signal detection study.

The go or no go criteria are based on:

```text
data quality
normalization success
anchor manipulation strength
architecture level signal
dissent non degeneracy
cost feasibility
```

A failure to reach the 10 percentage point architecture signal threshold in the pilot is not interpreted as evidence against the theory. It may indicate insufficient sample size, weak anchors, overly easy problems, or insufficiently discriminative architectures.

A full scale experiment is justified if the pilot shows:

```text
valid data generation
non degenerate explicit dissent
measurable anchor effects
at least preliminary architecture level differences
```
