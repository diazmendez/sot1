# Spec 015: Update README and Project Documentation

## Goal

Update `README.md` and other high-level project documentation so they reflect the post-rerun scientific state established by Specs 013 and 014.

After focal reruns (840 trials) and post-rerun consolidation, Standard Debate and Dissent-Preserving are effectively indistinguishable in accuracy. The robust finding is deliberation gain over single-agent and self-consistency baselines. Dissent-Preserving should be framed as mechanistic and diagnostic, not as a reliably superior accuracy architecture.

This spec is **documentation only**. It does not change code, run experiments, make API calls, modify raw logs, modify generated artifacts under `results/`, or draft manuscript prose.

## Scientific framing (authoritative)

All updated documentation must align with:

> Explicit multi-agent deliberation substantially improves hard reasoning tasks relative to single-agent and self-consistency baselines. Standard Debate captures nearly all observed accuracy gain. Dissent-Preserving does not reliably outperform Standard Debate in accuracy after focal reruns. Dissent-Preserving remains useful as a mechanistic diagnostic protocol for minority preservation, reconciliation, and dissent dynamics. Anchor-following remains rare under neutral wrong-anchor presentation.

### Claims to remove or soften

Do **not** present as current project conclusions:

```text
Dissent-Preserving reliably improves accuracy over Standard Debate.
Dissent-Preserving gives selective task-dependent gains over Standard Debate (without noting non-replication after focal reruns).
The project discovered structural sycophancy.
The project discovered anchor capture.
```

### Canonical architecture names

In **project-facing** documentation (README, handoff, operating protocol summaries), prefer canonical analysis names:

```text
single_agent_cot
self_consistency
standard_debate_v2
dissent_preserving_v2
```

Runner module names (`standard_debate.py`, CLI `run_standard_debate`) may remain in command examples where they refer to actual entry points. Do not mislabel analysis results with legacy log names (`standard_debate`, `dissent_preserving`) when reporting Study 1 accuracies.

## Scope

### In scope (must review and update if stale)

| File | Action |
|---|---|
| `README.md` | **Primary update** — results, framing, spec index, doc links, commands |
| `docs/specs/000_project_operating_protocol.md` | Mark Spec 014 complete; set Spec 015 as active/completed after implementation; update recommended next work |
| `docs/runs/project_state_handoff.md` | Mark Spec 014 complete; point to Spec 015; refresh “next recommended task” |
| `docs/analysis/pilot_results_summary.md` | Replace stale interpretation; add supersession banner pointing to post-rerun docs |
| `docs/analysis/study1_statistical_report.md` | Add supersession banner; update interpretation footer (original-600 tables may remain) |
| `docs/analysis/pilot_figures_summary.md` | Add supersession banner if tables are still presented without post-rerun context |

### Out of scope (do not modify)

| Category | Reason |
|---|---|
| All code under `src/` | No code changes in this spec |
| `src/analysis/study1_statistics.py` | Code; stale auto-generated interpretation in `results/` is regenerated separately |
| Raw logs under `data/` | Primary scientific data |
| Generated outputs under `results/` | Reproducible artifacts; not versioned |
| `docs/protocol_v0_1.md` | Pre-registered protocol; historical record |
| `docs/protocol_addendum_v0_1_1.md` | Historical protocol record |
| Completed implementation specs `001`–`014` body text | Historical spec snapshots (except `000` operating protocol maintenance sections) |
| Point-in-time run logs under `docs/runs/` except `project_state_handoff.md` | Historical run records (e.g. `standard_debate_pilot_001.md`, `focal_reruns_013.md`) |
| `archive/` | Invalid / superseded artifacts |
| Manuscript or paper prose | Not in scope |

## Known stale claims (search inventory)

The implementer must run a repository search and confirm these stale claims are addressed in all **in-scope** files:

### `README.md`

| Location | Stale claim |
|---|---|
| Opening tagline | “collapse into structural sycophancy?” — acceptable as research question, but results section must not claim discovery |
| Results table | Uses `standard_debate` / `dissent_preserving` without `_v2` |
| Results narrative | “Dissent-Preserving gives selective task-dependent gains over Standard Debate.” |
| Results section | Only 600-trial pilot; no expanded 1440-trial or focal-rerun state |
| Spec index | Ends at Spec 012; missing 013, 014 |
| Key commands | Missing `post_rerun_consolidation`; missing expanded master-table build flag |

### `docs/analysis/pilot_results_summary.md`

| Location | Stale claim |
|---|---|
| Architecture names | `dissent_preserving`, `standard_debate` (legacy) |
| Interpretation §2 | “Dissent-Preserving gives selective additional gains, strongest on Knight-Knave” (+6.7pp) |
| Interpretation §3 | “limits the experiment's ability to measure structural sycophancy” — overstates interpretive reach |
| Interpretation §5 | “Before claiming evidence for or against structural sycophancy” — outdated priority framing |

### `docs/analysis/study1_statistical_report.md`

| Location | Stale claim |
|---|---|
| Interpretation (footer) | “Dissent-Preserving shows selective, task-dependent differences relative to Standard Debate” |

### `docs/specs/000_project_operating_protocol.md`

| Location | Stale state |
|---|---|
| Active next spec | Still lists Spec 014 as next |
| Completed specs | Missing Spec 014 entry |
| Recommended next work | Still lists Spec 014 |

### `docs/runs/project_state_handoff.md`

| Location | Stale state |
|---|---|
| Next recommended task | Still says “Create and implement Spec 014” |

### Not in scope but found (do not change)

- `src/analysis/study1_statistics.py` — stale interpretation string in code (future spec if needed)
- Historical specs 008–010 — contain pre-rerun framing blocks
- `docs/runs/focal_reruns_013.md` — correctly states post-rerun conclusion; user explicitly requested no modification

## Required search procedure

Before editing, run:

```bash
git status
git log --oneline -10
```

Then search in-scope documentation for stale language:

```bash
rg -n "selective task-dependent|selective additional gains|reliably improv|structural sycophancy|anchor capture|dissent_preserving[^_]|standard_debate[^_v]" \
  README.md docs/analysis docs/specs/000_project_operating_protocol.md docs/runs/project_state_handoff.md
```

Also search for outdated spec index references:

```bash
rg -n "000–012|Spec 014: Post-Rerun|next recommended task|next planned spec" \
  README.md docs/specs/000_project_operating_protocol.md docs/runs/project_state_handoff.md
```

Record every match in the implementation report. Each in-scope match must be resolved, softened with post-rerun context, or covered by a supersession banner.

## Required updates

### 1. `README.md`

Keep concise and project-facing. Required sections:

#### a. Project summary (2–4 sentences)

- State the research question without claiming structural sycophancy was discovered.
- State the current empirical conclusion: deliberation gain is large; DP ≈ SD in accuracy after focal reruns.

#### b. Current results (compact)

Present **two** result snapshots, not manuscript prose:

**Original Study 1 (600 trials, repetition 1):**

| Architecture | Accuracy |
|---|---|
| single_agent_cot | 52.0% |
| self_consistency | 54.0% |
| standard_debate_v2 | 79.3% |
| dissent_preserving_v2 | 80.7% |

**Expanded dataset (1440 trials = 600 original + 840 focal reruns):**

| Architecture | Accuracy |
|---|---|
| single_agent_cot | 41.7% |
| self_consistency | 42.8% |
| standard_debate_v2 | 74.7% |
| dissent_preserving_v2 | 75.0% |

Include one sentence: expanded dataset reweights toward Countdown and Knight-Knave.

**Interpretation bullet (required, short):**

- Deliberation gain over baselines is the main finding.
- DP vs SD: no reliable accuracy difference after focal reruns (CIs include zero).
- DP is mechanistic/diagnostic, not a clearly superior accuracy architecture.
- Anchor-following remains rare.

Do **not** claim DP superiority.

#### c. Architectures

Keep brief descriptions. Use display names (“Standard Debate”, “Dissent-Preserving”) but note canonical IDs (`standard_debate_v2`, `dissent_preserving_v2`) where accuracies are reported.

#### d. Documentation links (required)

Add a “Documentation” or “Further reading” section with links to:

```text
docs/specs/000_project_operating_protocol.md
docs/runs/project_state_handoff.md
docs/runs/focal_reruns_013.md
docs/analysis/post_rerun_consolidation.md
docs/analysis/post_rerun_paper_framing.md
```

#### e. Key commands

Update to include:

```bash
# Original Study 1 master table (600 rows)
python3 -m src.analysis.build_master_trials

# Expanded master table (1440 rows)
python3 -m src.analysis.build_master_trials \
  --include-focal-reruns \
  --focal-reruns-dir data/runs/study1_focal_reruns

# Post-rerun consolidation (Spec 014)
python3 -m src.analysis.post_rerun_consolidation
```

Retain existing runner commands where still valid. Use `python3` consistently if the README is updated to match project convention.

#### f. Implementation specs table

Extend through Spec 014 (and 015 after this spec is implemented):

| Spec | Description |
|---|---|
| … | (existing 000–012) |
| 013 | Focal reruns (Countdown + Knight-Knave) |
| 014 | Post-rerun consolidation and paper framing |
| 015 | Update README and project docs |

### 2. Supersession banners for original-600 analysis docs

For `docs/analysis/pilot_results_summary.md`, `docs/analysis/study1_statistical_report.md`, and optionally `docs/analysis/pilot_figures_summary.md`, add a top-of-file banner:

```markdown
> **Note:** This report covers original Study 1 only (600 trials, repetition 1). For post-rerun consolidated results (original, focal, expanded), see [post_rerun_consolidation.md](post_rerun_consolidation.md) and [post_rerun_paper_framing.md](post_rerun_paper_framing.md).
```

Then update interpretation sections to:

- Preserve historical tables where useful.
- Replace stale overclaims with a short pointer to post-rerun framing.
- For `pilot_results_summary.md`, replace Interpretation §2 and §5 with updated post-rerun-aware bullets (not manuscript prose).

### 3. `docs/specs/000_project_operating_protocol.md`

Update maintenance sections only:

1. Add **Spec 014** under “Completed specs” with key outcomes (three dataset views, committed `docs/analysis/post_rerun_*.md`, checksums).
2. Add **Spec 015** under “Completed specs” after implementation.
3. Change “Active next spec” to the next planned work (e.g. manuscript drafting or Gated Deliberation — as separate future specs, not implemented here).
4. Update “Recommended next work” to remove Spec 014/015 once complete.

Do not rewrite historical Spec 008–013 body text.

### 4. `docs/runs/project_state_handoff.md`

Update:

1. State Spec 014 is complete.
2. List committed post-rerun docs and checksum file.
3. Replace “next recommended task” from Spec 014 to Spec 015 (during implementation) or mark documentation sync complete (after Spec 015).
4. Keep existing empirical numbers and warnings (they are already post-rerun aligned).

## README tone constraints

- Project-facing, not paper manuscript prose.
- No Results/Discussion section drafting.
- No figure captions beyond brief pointers.
- Maximum ~150 lines unless necessary for commands/tables.
- Prefer tables and bullets over paragraphs.

## Git protocol

This spec should produce **one commit** (documentation only):

```text
docs/specs/015_update_readme_and_project_docs.md
README.md
docs/specs/000_project_operating_protocol.md
docs/runs/project_state_handoff.md
docs/analysis/pilot_results_summary.md
docs/analysis/study1_statistical_report.md
docs/analysis/pilot_figures_summary.md   # if updated
```

Before committing:

```bash
git diff --stat
git diff --name-only
```

Verify:

- Only documentation files changed.
- No files under `src/`, `data/`, or `results/`.

Do not use `git add .` without inspecting staged files.

## Acceptance criteria

Spec 015 is complete when:

1. `docs/specs/015_update_readme_and_project_docs.md` exists (this file).
2. `README.md` is updated with post-rerun scientific state, canonical architecture names in results tables, spec index through 014, and required documentation links.
3. Stale overclaims removed or superseded in all in-scope files (see search inventory).
4. `docs/analysis/post_rerun_consolidation.md` and `docs/analysis/post_rerun_paper_framing.md` are linked from README.
5. `docs/specs/000_project_operating_protocol.md` lists Spec 014 (and 015) as completed; active next spec updated.
6. `docs/runs/project_state_handoff.md` reflects Spec 014 completion and post-015 state.
7. Original-600 analysis docs carry supersession banners and updated interpretation footers.
8. **No code changed** (`src/` untouched).
9. **No experiments run.**
10. **No API calls made.**
11. **No raw logs modified.**
12. **No `results/` files modified.**
13. `git diff` shows **only documentation changes**.
14. `pytest` not required unless code was accidentally changed; if any code changed, stop and revert before marking complete.
15. Implementation report lists every stale claim found by search and how it was resolved.

## Implementation instruction

1. Read this spec and confirm git status is clean (or only Spec 014 commits present).
2. Run the required search commands; record matches.
3. Update `README.md` first.
4. Update operating protocol and handoff.
5. Add supersession banners and fix interpretation in `docs/analysis/` summaries.
6. Re-run search to confirm no stale overclaims remain in scope.
7. Verify `git diff --name-only` is documentation-only.
8. Commit with message focused on why (sync project docs with post-rerun scientific state).

Do not implement until the user explicitly approves this spec.

## Implementation report template

After implementation, report:

```text
Files changed:
Stale claims found:
Stale claims resolved:
Commands run:
git diff --stat summary:
pytest: (skipped | passed)
Suggested git add commands:
```
