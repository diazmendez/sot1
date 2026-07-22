# Spec 016: Applied Intelligence Paper Workspace, Figures, and Manuscript Scaffold

## Goal

Create a complete paper workspace for an **Applied Intelligence** submission based on the current post-rerun state of the `sot-agents` project.

**Target paper title:**

```text
A Controlled Evaluation of Deliberation, Dissent Preservation, and Anchoring in Multi-Agent LLM Reasoning
```

**Target venue:** Applied Intelligence (Springer Nature)

This spec defines everything needed to move from the completed experimental repository to paper production:

1. A dedicated paper workspace (`paper-sot1/`)
2. An Applied Intelligence / Springer Nature LaTeX scaffold
3. A figure and table generation plan
4. Draft figure/table script skeletons
5. Paper-facing notes
6. Manuscript section scaffold (outlines only, not final prose)
7. Submission preparation notes

This spec is a **planning and workspace spec**. It does **not** implement until the user explicitly approves.

## Scientific framing (authoritative)

The paper is a **controlled empirical evaluation of design assumptions** in multi-agent LLM reasoning—not a paper claiming a superior architecture.

### Core claim

> Multi-agent deliberation substantially improves hard reasoning, but explicit dissent preservation does not reliably improve accuracy beyond standard debate, and neutral wrong anchors rarely capture group reasoning under this controlled setup.

### Three design assumptions evaluated

| # | Assumption | Current empirical interpretation |
|---|---|---|
| 1 | Multi-agent deliberation improves hard reasoning over single-agent and self-consistency baselines | **Supported** |
| 2 | Additional deliberative structure, especially explicit dissent preservation, improves accuracy beyond standard debate | **Not supported** as a reliable accuracy gain after focal reruns |
| 3 | Wrong anchors can capture multi-agent reasoning | **Not supported** under neutral wrong-anchor presentation in this setup |

### Additional interpretation rules

- Dissent-Preserving remains useful as a **mechanistic/diagnostic** protocol, not a clearly superior accuracy architecture.
- Standard Debate captures nearly all observed deliberation accuracy benefit.
- **Gated Deliberation** is future work—not implemented or tested.
- **AG2 replication** is future work—not implemented or tested.

### Claims to avoid

Do **not** write or imply:

```text
Dissent-Preserving reliably improves accuracy over Standard Debate.
The project discovered structural sycophancy.
Neutral wrong anchors disprove sycophancy or anchoring in general.
Gated Deliberation has been implemented or tested.
AG2 replication has been done.
```

Qualified language is allowed:

```text
Under neutral wrong-anchor presentation with gpt-4.1-mini, anchor-following was rare.
The Knight-Knave advantage for Dissent-Preserving in the original 600-trial pilot did not replicate after focal reruns.
```

## Scope

### In scope

1. Create `paper-sot1/` workspace (structure below).
2. Extract and stage Springer Nature LaTeX template from repo-root zip.
3. Manuscript scaffold (`main.tex`, section files, `references.bib`) with placeholders and bullet outlines only.
4. Paper notes (`notes/`), TODO, submission checklist.
5. Script skeletons for tables and figures under `paper-sot1/scripts/`.
6. Draft table and figure generation plan wired to `results/post_rerun/`.
7. `notes/table_figure_captions.md` with draft captions.
8. Update `docs/specs/000_project_operating_protocol.md` maintenance sections (mark Spec 016 complete after implementation).
9. Optional: update `docs/runs/project_state_handoff.md` to point to `paper-sot1/`.

### Out of scope

1. New experiments or API calls.
2. Modifications to raw logs under `data/`.
3. Changes to experimental runners, prompts, normalizers, or anchors under `src/` (unless a later spec explicitly approves a minimal shared utility—and this spec does **not** require `src/` changes).
4. Full manuscript prose (Introduction through Conclusion as finished text).
5. Gated Deliberation implementation.
6. AG2 integration.
7. Modifying the original Springer template zip at repo root.
8. Submitting to Applied Intelligence.

## Inputs (authoritative sources)

### Committed documentation

```text
docs/analysis/post_rerun_consolidation.md
docs/analysis/post_rerun_paper_framing.md
docs/analysis/focal_rerun_checksums.txt
docs/runs/focal_reruns_013.md
docs/specs/000_project_operating_protocol.md
docs/runs/project_state_handoff.md
README.md
```

### Reproducible analysis tables (generated, not versioned in git by default)

```text
results/post_rerun/original/tables/
results/post_rerun/focal/tables/
results/post_rerun/expanded/tables/
results/post_rerun/_build/original/master_trials.csv
results/post_rerun/_build/focal/master_trials.csv
results/post_rerun/_build/expanded/master_trials.csv
```

If `results/post_rerun/` is missing or stale, regenerate before generating paper outputs:

```bash
python3 -m src.analysis.post_rerun_consolidation
```

**Rule:** Do not type accuracy numbers manually into tables or figure annotations. All numeric outputs must be loaded from CSV files produced by the consolidation pipeline or derived deterministically from them.

## Springer Nature template

### Detected template zip (repository root)

At spec draft time, the following file exists:

```text
Download+the+journal+article+template+package+(December+2024+version).zip
```

Contents (via `unzip -l`):

```text
sn-article-template/
  sn-jnl.cls
  sn-article.tex
  sn-article.pdf
  sn-bibliography.bib
  user-manual.pdf
  bst/*.bst
  empty.eps, fig.eps
```

If the zip is renamed or missing at implementation time, search repo root for `*template*.zip` and document the path in `paper-sot1/notes/applied_intelligence_requirements.md`.

### Template handling rules

1. **Inspect first:** `unzip -l "<zip-path>"`
2. **Extract to:** `paper-sot1/template/` (full `sn-article-template/` tree preserved under that directory).
3. **Do not modify** the original zip file.
4. **Do not copy** `sn-jnl.cls` or `bst/` into `paper/` — keep a single canonical tree under `paper-sot1/template/` and compile via `scripts/compile_paper.sh` (`TEXINPUTS` / `BSTINPUTS`).

```text
paper-sot1/template/sn-jnl.cls
paper-sot1/template/bst/           # sn-basic.bst or venue-appropriate style
paper-sot1/scripts/compile_paper.sh
```

5. `paper-sot1/paper/main.tex` should `\input` or adapt from `sn-article.tex`, using Springer `sn-jnl` document class.
6. Record in `paper-sot1/submission/README.md` that the **final uploaded LaTeX package** may need to be **flattened** (no subfolders) per Springer submission guidance—prepare a flattening step in the submission checklist, but do not submit in this spec.

### Applied Intelligence bibliography style

Default to `sn-basic.bst` unless the extracted template user manual specifies otherwise for Applied Intelligence. Document the chosen `.bst` in `paper-sot1/notes/applied_intelligence_requirements.md`.

## Required workspace structure

Create:

```text
paper-sot1/
├── README.md
├── TODO.md
├── notes/
│   ├── paper_state.md
│   ├── framing.md
│   ├── claims.md
│   ├── literature_notes.md
│   ├── analysis_plan.md
│   ├── applied_intelligence_requirements.md
│   └── table_figure_captions.md
├── data/
│   ├── raw/              # symlinks or README pointers only; no log copies
│   ├── processed/        # optional copies of post_rerun CSV slices
│   └── metadata/         # checksum pointer, dataset descriptors
├── analyses/             # optional human notes per analysis theme
│   ├── accuracy/
│   ├── benchmark_interactions/
│   ├── mechanisms/
│   ├── anchors/
│   └── tokens/
├── figures/
│   ├── draft/
│   └── final/
├── tables/
│   ├── draft/
│   └── final/
├── paper/
│   ├── main.tex
│   ├── references.bib
│   └── sections/
│       ├── 01_introduction.tex
│       ├── 02_related_work.tex
│       ├── 03_research_questions.tex
│       ├── 04_methods.tex
│       ├── 05_architectures.tex
│       ├── 06_results.tex
│       ├── 07_mechanistic_diagnostics.tex
│       ├── 08_discussion.tex
│       ├── 09_limitations.tex
│       └── 10_conclusion.tex
├── scripts/
│   ├── run_all_paper_outputs.py
│   ├── make_paper_tables.py
│   ├── make_paper_figures.py
│   ├── compile_paper.sh
│   └── utils.py
├── template/             # full extracted sn-article-template/ (canonical sn-jnl.cls + bst/)
└── submission/
    ├── README.md
    └── checklist.md
```

### Git policy for `paper-sot1/`

**Commit:**

- `README.md`, `TODO.md`, all `notes/`, `paper/` scaffold (manuscript only), `scripts/`, `submission/`, `template/` (canonical Springer files; do not duplicate into `paper/`).

**May gitignore (regenerable):**

```text
paper-sot1/figures/draft/*
paper-sot1/figures/final/*
paper-sot1/tables/draft/*
paper-sot1/tables/final/*
paper-sot1/data/processed/*
```

Add entries to root `.gitignore` only if needed; do not gitignore the manuscript scaffold or scripts.

## Required file content (implementation)

### 1. `paper-sot1/README.md`

Must explain:

- This folder is the working area for the Applied Intelligence paper titled *A Controlled Evaluation of Deliberation, Dissent Preservation, and Anchoring in Multi-Agent LLM Reasoning*.
- Authoritative numeric results live in `docs/analysis/post_rerun_consolidation.md` and `docs/analysis/post_rerun_paper_framing.md`.
- Regenerate analysis with `python3 -m src.analysis.post_rerun_consolidation` then `python3 -m paper_sot1.scripts.run_all_paper_outputs` (or `python3 paper-sot1/scripts/run_all_paper_outputs.py` from repo root—pick one convention and document it).
- This workspace must **not** modify raw logs or experimental code in `src/`.
- Gated Deliberation and AG2 are out of scope.

### 2. `paper-sot1/notes/paper_state.md`

**Manually editable living memo.** Header:

```markdown
<!-- MANUAL: Do not overwrite automatically. Scripts must not modify this file. -->
```

Include sections:

- Tentative title
- Core framing (controlled evaluation of design assumptions)
- Three design assumptions (table)
- Current best claim (one paragraph)
- Supported claims (bullets)
- Qualified claims (bullets)
- Claims to avoid (bullets)
- Open questions (bullets)
- Current practical decision (e.g. lead with expanded dataset for main accuracy figure; use original 600 for supplementary sensitivity)

### 3. `paper-sot1/notes/applied_intelligence_requirements.md`

Summarize (do not copy long website blocks):

- LaTeX manuscript using Springer Nature template
- Abstract **150–250 words**
- **4–6 keywords**
- Concise, informative title
- Editable source files required at submission
- Data availability statement
- Competing interests statement
- Code availability statement (point to `sot-agents` repo)
- Declare LLM use when beyond copy-editing
- Figure captions in manuscript text (not embedded plot titles)
- Final submission package may require flattened file layout
- Link to Springer author instructions (URL placeholder acceptable)

### 4. `paper-sot1/notes/framing.md`

Concise memo: controlled evaluation, not superiority claim. Reference three premises and post-rerun conclusions.

### 5. `paper-sot1/notes/claims.md`

Sections:

- Strongly supported
- Qualified / boundary conditions
- Claims to avoid
- Future-work claims (Gated Deliberation, AG2, stronger anchors)

### 6. `paper-sot1/notes/literature_notes.md`

Placeholder structure for related work buckets:

- Multi-agent LLM debate / collaboration
- Society of Thought / internal dialogue
- Sycophancy and anchoring in LLMs
- Self-consistency and ensembling
- Structured multi-agent protocols

No requirement to fill citations in this spec—scaffold headings only.

### 7. `paper-sot1/notes/analysis_plan.md`

Define analysis sections mapped to `results/post_rerun/`:

| Section | Primary inputs |
|---|---|
| Accuracy by architecture | `expanded/tables/global_accuracy.csv`, `original/` for sensitivity |
| Accuracy by benchmark | `expanded/tables/accuracy_by_benchmark.csv` |
| DP vs Standard Debate | `expanded/tables/bootstrap_contrasts.csv` (filter DP−SD rows) |
| Anchor-following | `expanded/tables/anchor_following.csv` |
| DP mechanistic diagnostics | `expanded/tables/dissent_diagnostics.csv` |
| Token/cost (focal only) | `focal/tables/token_efficiency.csv` |
| Non-normalizable handling | consolidation audit + `n_non_normalizable` columns |
| Dataset reweighting caveat | 1440 = 600 + 840; focal adds Countdown/Knave reps 2–3 |

State which figures/tables use **expanded** vs **original** vs **focal** view.

### 8. `paper-sot1/TODO.md`

Concrete checklist:

- [ ] Verify template extraction
- [ ] Regenerate `results/post_rerun/` if missing
- [ ] Run `make_paper_tables.py`
- [ ] Run `make_paper_figures.py`
- [ ] Inspect figure quality (fonts, labels, no embedded titles)
- [ ] Draft Methods (from scaffold bullets)
- [ ] Draft Results
- [ ] Draft Discussion
- [ ] Populate `references.bib`
- [ ] Fill declarations (funding, competing interests, data/code availability, LLM use)
- [ ] Compile LaTeX
- [ ] Prepare flattened submission package

### 9. Manuscript scaffold

#### `paper-sot1/paper/main.tex`

- Use `sn-jnl` class from `paper-sot1/template/` via `compile_paper.sh`
- Title: *A Controlled Evaluation of Deliberation, Dissent Preservation, and Anchoring in Multi-Agent LLM Reasoning*
- Author placeholders (`\author*[1]{\fnm{First} \sur{Author}}`, affiliations placeholder)
- Abstract placeholder marked `%% DRAFT ABSTRACT — target 150–250 words` with bullet outline of what abstract must cover (not final prose)
- 4–6 keyword placeholders
- `\input{sections/01_introduction}` … through `10_conclusion`
- Back matter placeholders:

```text
Funding
Competing interests
Data availability
Code availability
Author contributions
Use of LLMs / AI tools
```

#### Section files (`paper/sections/*.tex`)

Each file contains **structured bullet outlines and `\todo{}` placeholders only**. Example pattern:

```latex
\section{Results}
%% OUTLINE ONLY — Spec 016. Do not write final prose here yet.
\begin{itemize}
  \item RQ1: Deliberation gain on Countdown and Knight-Knave
  \item Report expanded dataset global accuracies with CIs
  \item ...
\end{itemize}
```

Section purposes:

| File | Content outline |
|---|---|
| `01_introduction.tex` | Motivation; three design assumptions; contributions (evaluation, not new SOTA architecture) |
| `02_related_work.tex` | Debate, SoT, sycophancy, anchoring, self-consistency |
| `03_research_questions.tex` | Map RQs to three premises |
| `04_methods.tex` | Benchmarks, anchors, model, temperatures, trial counts, evaluation |
| `05_architectures.tex` | Four architectures; DP pipeline stages; what is *not* included (Gated, AG2) |
| `06_results.tex` | Accuracy, contrasts, anchors; cite figs/tables by label |
| `07_mechanistic_diagnostics.tex` | DP dissent metrics; diagnostic framing |
| `08_discussion.tex` | Interpret premises; SD vs DP; neutral anchors |
| `09_limitations.tex` | Single model, neutral anchors, BBH ceiling, expanded reweighting |
| `10_conclusion.tex` | Controlled evaluation summary; future work |

#### `paper-sot1/paper/references.bib`

Include 2–3 placeholder entries (`@article{placeholder2024,...}`) so LaTeX compiles. Real bibliography is a later task.

### 10. Paper tables (`paper-sot1/tables/draft/`)

`make_paper_tables.py` must generate:

| Output file | Content |
|---|---|
| `table_01_experimental_design.csv` | Problems per benchmark, architectures, anchor conditions, repetitions, model, temperature, trial counts (600 / 840 / 1440) |
| `table_02_global_accuracy_original_expanded.csv` | Side-by-side or long-format global accuracy from `original/` and `expanded/` `global_accuracy.csv` |
| `table_03_dp_vs_standard_contrasts.csv` | Filtered from `expanded/tables/bootstrap_contrasts.csv` (DP−SD, global + benchmarks) |
| `table_04_anchor_following.csv` | From `expanded/tables/anchor_following.csv` |
| `table_05_dissent_diagnostics.csv` | From `expanded/tables/dissent_diagnostics.csv` (global scope) |
| `table_06_token_efficiency_focal_only.csv` | From `focal/tables/token_efficiency.csv` |

Also emit LaTeX-friendly `.tex` fragments optional (e.g. `table_02_....tex`) if straightforward; not required for spec completion.

### 11. Paper figures (`paper-sot1/figures/draft/`)

`make_paper_figures.py` must generate from `results/post_rerun/`:

| Base name | Plot type | Primary data |
|---|---|---|
| `fig1_global_accuracy_by_architecture` | Grouped bar: original vs expanded (or two panels) | `global_accuracy.csv` |
| `fig2_accuracy_by_benchmark` | Bar or heatmap by benchmark × architecture | `accuracy_by_benchmark.csv` (expanded) |
| `fig3_dp_vs_standard_contrasts` | Forest-style or bar with CI error bars | `bootstrap_contrasts.csv` DP−SD rows |
| `fig4_anchor_following_rates` | Bar by architecture × condition | `anchor_following.csv` |
| `fig5_dissent_diagnostics` | Bar chart of key DP mechanism rates | `dissent_diagnostics.csv` |
| `fig6_token_efficiency_focal_only` | Optional: mean tokens or correct/1k tokens | `focal/.../token_efficiency.csv` |

**Figure style rules:**

- Journal-friendly: readable font size (≥10pt in figure), colorblind-safe palette preferred
- **No titles inside figures** (captions live in manuscript)
- Axis labels with units where applicable
- Architecture display labels: “Single-agent CoT”, “Self-consistency”, “Standard Debate”, “Dissent-Preserving”
- Save **both** `.png` (300 dpi) and `.pdf` when matplotlib allows
- Use canonical `_v2` IDs internally; display names in plots

Reference prior styling in `src/analysis/make_pilot_figures.py` for colors/order but **do not import stale pre-rerun data paths** from that script.

### 12. `paper-sot1/notes/table_figure_captions.md`

Draft captions for all six tables and five required figures (plus optional fig6). Each caption:

- Describes what is plotted
- States dataset view (original / expanded / focal)
- Notes bootstrap CI method where relevant
- Avoids overclaiming (DP superiority, sycophancy discovery)

### 13. `paper-sot1/submission/checklist.md`

Checklist items:

- [ ] Abstract 150–250 words
- [ ] 4–6 keywords
- [ ] Title finalized
- [ ] LaTeX compiles (`pdflatex` / `latexmk` on `paper/main.tex`)
- [ ] All figures cited in text
- [ ] All tables cited in text
- [ ] References complete (no placeholders)
- [ ] Data availability statement
- [ ] Code availability statement (GitHub repo URL)
- [ ] Competing interests
- [ ] Funding
- [ ] Author contributions
- [ ] LLM use declaration
- [ ] Figure files named consistently (`fig1_...pdf`)
- [ ] Final source package prepared (flattened if required)
- [ ] Corresponding author contact
- [ ] Confirm Applied Intelligence scope fit (applied ML / intelligent systems)

### 14. `paper-sot1/submission/README.md`

Explain submission packaging, flattening note, and that generated figures/tables are reproduced via scripts.

## Scripts

### `paper-sot1/scripts/utils.py`

Shared helpers:

- `REPO_ROOT` path resolution
- `POST_RERUN_DIR = REPO_ROOT / "results/post_rerun"`
- `load_post_rerun_table(mode, name)` → DataFrame
- `require_post_rerun()` → exit with message to run consolidation if missing
- Architecture label maps (`_v2` → display name)
- Consistent color palette constants

### `paper-sot1/scripts/make_paper_tables.py`

- Load tables from `results/post_rerun/`
- Write to `paper-sot1/tables/draft/`
- Print summary of row counts
- No fabricated data

### `paper-sot1/scripts/make_paper_figures.py`

- Same input contract as tables
- Write to `paper-sot1/figures/draft/`
- Matplotlib AGG backend
- No embedded suptitles

### `paper-sot1/scripts/run_all_paper_outputs.py`

```bash
python3 paper-sot1/scripts/run_all_paper_outputs.py
```

Steps:

1. `require_post_rerun()`
2. Call `make_paper_tables.main()`
3. Call `make_paper_figures.main()`
4. Print output paths

Must **not** call OpenAI or experimental runners.

### Script import path

Scripts must run from repository root. Use:

```python
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
```

Or equivalent. Document in `paper-sot1/README.md`.

## Data directory policy

`paper-sot1/data/raw/` must **not** duplicate JSONL logs. Instead:

- `paper-sot1/data/metadata/dataset_manifest.md` listing paths to authoritative logs and checksum file
- Optional symlink README pointing to `data/trials/` and `data/runs/study1_focal_reruns/`

`paper-sot1/data/processed/` may hold copied CSV slices from `results/post_rerun/` for paper-only convenience (optional, regenerable).

## Prerequisites

Before implementation:

```bash
git status
git log --oneline -10
```

Confirm Specs 014 and 015 are committed.

Verify post-rerun outputs exist:

```bash
python3 -m src.analysis.post_rerun_consolidation
```

Confirm template zip present at repo root.

## Testing

No new pytest required in `src/tests/` unless `src/` is changed (this spec should not change `src/`).

Manual verification after implementation:

```bash
python3 paper-sot1/scripts/run_all_paper_outputs.py
# inspect paper-sot1/tables/draft/ and paper-sot1/figures/draft/
# compile LaTeX scaffold (optional smoke test):
cd paper-sot1/paper && latexmk -pdf main.tex || pdflatex main.tex
```

Record commands in implementation report.

## Git protocol

Preferred commits:

1. **Spec + workspace scaffold** — spec file, `paper-sot1/` notes, paper tex scaffold, template copies, scripts (skeletons), submission docs.
2. **Generated drafts (optional)** — only if team chooses to version draft CSV/PNG; otherwise gitignored.

Update `docs/specs/000_project_operating_protocol.md`:

- Add Spec 016 under completed specs after implementation
- Set next active spec to manuscript drafting / submission prep (human task) or a future Spec 017

## Acceptance criteria

Spec 016 is complete when:

1. `docs/specs/016_applied_intelligence_paper_workspace_figures_and_manuscript_scaffold.md` exists (this file).
2. No implementation occurred before user approval (this document is the draft).
3. After approved implementation: full `paper-sot1/` workspace exists per structure above.
4. Springer template zip located, extracted to `paper-sot1/template/`, necessary files copied to `paper-sot1/paper/`.
5. Original zip file unmodified.
6. `main.tex` + ten section scaffolds + `references.bib` compile (or document minimal manual fix needed).
7. Script skeletons exist and `run_all_paper_outputs.py` generates all six draft tables and at least five draft figures from `results/post_rerun/`.
8. `notes/paper_state.md` marked manual-only.
9. `notes/table_figure_captions.md` and `submission/checklist.md` exist.
10. No experiments run.
11. No API calls made.
12. No raw logs modified.
13. No fake results created.
14. No `src/` modifications (unless explicitly approved later).
15. Gated Deliberation not implemented.
16. AG2 not introduced.
17. Framing avoids DP superiority and sycophancy discovery claims.
18. Implementation report lists template path, commands run, and output file paths.

## Implementation instruction

1. Read this spec and confirm clean git state.
2. Extract template; copy class/bst into `paper-sot1/paper/`.
3. Create directory tree and all note files with content specified above.
4. Create LaTeX scaffold (outlines only).
5. Implement `utils.py`, then `make_paper_tables.py`, then `make_paper_figures.py`, then `run_all_paper_outputs.py`.
6. Regenerate `results/post_rerun/` if needed.
7. Run all paper outputs; inspect figures.
8. Update operating protocol maintenance sections.
9. Report files changed and sample figure/table paths.

Do not start until the user explicitly approves this spec.

## Implementation report template

```text
Spec path:
Template zip detected: (yes/no, path)
Files created:
Commands run:
Tables generated:
Figures generated:
LaTeX compile: (ok / blocked / not attempted)
Stale claims avoided: (confirmation)
Suggested git add:
```
