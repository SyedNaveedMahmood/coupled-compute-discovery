# Historical Reuse Audit

**Session mode:** `ENGINEERING`
**Audit date:** 2026-08-25
**New-repository HEAD before work:** `9cb7199c76386ffa9d02a3254da75b9310e681f6`
**Historical repository:** `SyedNaveedMahmood/coupled-compute`

This audit was completed before any historical implementation was ported. The
historical repository was inspected in a temporary checkout outside this
repository. Nothing was cloned, vendored, or imported into the new source
tree.

## Provenance inspected

- Canonical historical STOP state: `f13a88f69f9d9987dcc88ce0289b265c9cdb8f2c`
- Later exploration-infrastructure snapshot: `c10df3894953f490314c618ca3e7ffe2d0460c53`

The later snapshot is not treated as the starting implementation. It is a
second historical artifact whose code and engineering results were audited
component by component.

## PORT WITH REGRESSION TESTS

| Component | Historical evidence | Decision and required regression |
|---|---|---|
| Grader-v3 normalization, extraction, and mathematical equivalence | STOP `src/coupled_compute/grading/math_grader.py`, blob `b3febfb680e86f38ab8b19461c67351b6dfc7796`; `tests/test_grader_v3.py`; `notes/GRADER_V3_VALIDATION.md`. The same grader blob is present at the later snapshot. | Port only the v3 behavior. Reproduce the validated positive, negative, ambiguity, fail-closed, matrix, tuple, set, equation, unit, categorical, factorial, complex, base-notation, and plus/minus fixtures. Preserve a compatibility entry point for historical verdict behavior. The active objective-grading adapter must additionally expose candidate parse failures separately from gold/reference or grader instrument failures. |
| Canonical hashing and deterministic seed derivation | STOP `src/coupled_compute/hashing.py`, blob `ac2201d7cc3b14a632426367e3b3563c45f4160b`; later snapshot retains the same canonical JSON, line-ending normalization, SHA-256, and namespace-derived seed behavior. | Port the behavior with fixed-vector, line-ending, key-order, non-finite-value, determinism, and seed-namespace isolation tests. |
| Conflict-detecting append semantics | STOP `src/coupled_compute/records/io.py`; later snapshot adds immutable single-write JSON behavior. | Port the invariant, not the surrounding schemas: identical ID and content is a resume no-op; identical ID with different content is a hard conflict; corrupt or duplicate JSONL fails closed. Add ledger and record-bank regressions. |
| Conservative task-level resampling principle | STOP analysis code and reproducibility policy; later `analysis/metrics.py`. | Port the principle that task is the default uncertainty unit. Implement generic task-clustered bootstrap and leave-one-task-out utilities with deterministic regressions. Do not port fixed program/template/fork layouts. |

## PORT AFTER REDESIGN

| Component | Historical evidence | Redesign required |
|---|---|---|
| Experiment specs and run identity | Later `config/spec.py` and `config/run_identity.py`. | Retain strict revisions, canonical identity, prompt/task-manifest hashes, and environment identity. Replace shallowly frozen dataclasses containing mutable dictionaries with recursively immutable values. Validate a strict schema and bind external file hashes before producing a spec hash. |
| Record families | STOP JSON schemas and later `records/types.py`, `records/bank.py`. | Keep Task, Generation, Utility, Verification, Selection, and Analysis as separate immutable families. Use design-neutral fields, recursive immutability, a shared schema discriminator, and separate append-only banks. Do not retain pairwise- or old-experiment-specific record types in the first vertical slice. |
| Experiment ledger | Later `registry/ledger.py`. | Keep JSONL as the authority and Markdown as a derived view, but model ledger rows as immutable events so one experiment may acquire a planned, running, invalid, failed, or completed event without rewriting history. Preserve the pre-platform initialization row as legacy history. |
| Verifier-independent candidate banks | STOP identities in `generation/programs.py`; later `generation/base.py` and `generation/bank.py`. | Build a fresh bank identity from task-manifest hash, generator revision/config, program/template identity, seed namespace, and fork count. Candidate and bank identity must exclude verifier, selector, utility, and analysis identity. Verify this by changing verifier configuration while holding bank identity fixed. |
| Generation programs | STOP `generation/programs.py`; later pluggable adapters. | Keep a generic program/backend interface and implement only Direct for the mock vertical slice. Do not carry forward the fixed `{direct, plan_then_solve}` requirement, fixed fork count, or the old Plan-to-Solve experiment comparison. Additional semantic programs require prospective specs. |
| Verifier and selector interfaces | STOP scoring and selection helpers; later abstract interfaces. | Use explicit score orientation, blinded verifier inputs, deterministic tie rules, and debug-only oracle/anti-oracle selectors. Pairwise/listwise/process adapters remain unimplemented until needed and validated. |
| Prompt leakage checks | STOP prompting/verifier helpers; later `verification/leakage.py`. | Rebuild a structural blinded-input boundary. The verifier API receives problem and candidate text only; gold, reference solution, utility, program, and template are unavailable. Add deliberately leaking prompt tests. |
| Compute accounting | STOP token/call helpers and inference timing; later `cost/accounting.py`. | Use one design-neutral cost record for prompt/output tokens, calls, GPU-seconds, wall time, model-load time, and peak VRAM. Aggregate by stage and preserve missing hardware metrics as unavailable rather than zero when appropriate. |
| Pool morphology, headroom, ranking, calibration, tails, and Pareto analysis | STOP selection/aggregation patterns; later generic metrics and synthetic tests. | Reimplement generic task/pool analyses. Correct issues found in the later prototype: do not call a near-extreme-probability fixture “perfectly calibrated,” do not silently coerce parse errors to utility zero, and report width-specific tail behavior rather than one pooled top-score statistic. |
| Resume and raw-coverage validation | STOP append logic; later vertical slice. | Resume by exact expected record identities, not only by matching a row count. Reject partial, extra, cross-task, or conflicting records. Record every raw generation, including parse failures and truncations. |

## REFERENCE ONLY

| Component | Reason |
|---|---|
| Historical schemas and manifests | Useful for field and failure-mode lessons, but they encode old run families, splits, and record topology. |
| Historical prompts | Useful examples of blinding and prompt hashing only. Every future prompt requires a new pinned path and hash. |
| Historical model/dataset adapters | Useful for revision-pinning and resource-accounting lessons. MATH-500 and the historical Qwen models are optional engineering baselines, not mandatory scientific resources. |
| Later pairwise factorial/invariance analysis | The orthogonal decomposition and synthetic nuisance tests are useful design references. A future pairwise adapter must receive a prospectively frozen position/label/token invariance specification and its own regression suite before scientific use. |
| Later pointwise-readiness analysis | The CPU reanalysis is an instrument lesson: the historical 1.5B score did not show robust positive selection value. It is not a selector to inherit. |
| Historical notes and experiment documents | They remain provenance and negative-result evidence. They are not active specifications for this repository. |

## DO NOT REUSE

| Component | Reason |
|---|---|
| V1-V8, G-minus-1, G0, G0.5, or G1 names, gates, thresholds, splits, run banks, and experiment history | These encode the stopped hypothesis chain and are expressly outside the new repository boundary. |
| Fixed Direct-versus-Plan comparison or interaction aggregate | STOP `analysis/aggregation.py` requires exactly Direct and Plan, fixed templates, fixed forks, and `k={1,2,4}`. It is the old scientific design, not reusable infrastructure. |
| Fixed verification-effort repeats and historical SESOI/gates | Repeat count is only one effort axis; old thresholds and the five-point SESOI have no authority here. |
| Exact historical A/B next-token pairwise selector | The later engineering smoke observed 12/12 semantic-winner reversals under candidate-order swap, with both readings favoring the second-presented option. The exact interface is blocked from scientific selection. |
| Historical pairwise and pointwise model outputs as new-repository evidence | They may motivate safeguards only. They are neither fresh discovery data nor candidate banks for this repository. |
| Learned controller/router | Prohibited until offline oracle and value-of-information maps show meaningful stable allocation headroom. |
| Wholesale source-tree or `previous_history` migration | It would silently reintroduce obsolete assumptions and experiment identities. |

## Port boundary for this session

The first platform implementation may therefore use:

1. grader-v3 behavior with historical fixture parity;
2. canonical hashing and namespace-separated seeds;
3. append-only conflict semantics;
4. generic, redesigned record, bank, interface, analysis, and cost concepts.

It may not implement or execute an old gate, old scientific matrix, or the
historical A/B selector. Any differences from historical behavior are assigned
a new platform version and tested explicitly.
