# Codex First-Session Task

You are starting from a clean successor repository. Do not clone or vendor the historical repository into this one.

## Read first

1. `AGENTS.md`
2. `START_HERE.md`
3. `ORIGIN.md`
4. `PLOT.md`
5. `LITERATURE_GAPS.md`
6. `RESEARCH_MAP.md`
7. `DISCOVERY_PROTOCOL.md`
8. `CONFIRMATION_PROTOCOL.md`
9. `RESOURCE_POLICY.md`
10. `IMPLEMENTATION_ROADMAP.md`
11. `runbooks/FIRST_SESSION.md`

## First-session goal

Build the reusable measurement substrate only. Do not execute a scientific discovery experiment.

### Step 1 - historical reuse audit

Inspect `SyedNaveedMahmood/coupled-compute` at the provenance commits listed in `ORIGIN.md` and write `notes/REUSE_AUDIT.md` classifying components as:

- PORT WITH REGRESSION TESTS
- PORT AFTER REDESIGN
- REFERENCE ONLY
- DO NOT REUSE

Prioritize inspection of validated grader-v3 behavior, deterministic hashing/seeds, immutable records, task-level analysis, cost accounting, generation programs, and verifier-invariance tests.

Do not copy old G0.5/G1 gates, thresholds, splits, run banks, or experiment history.

### Step 2 - implement infrastructure

Implement:

- immutable experiment spec loader and hashing;
- append-only machine-readable experiment ledger;
- Task/Generation/Utility/Verification/Selection/Analysis records;
- verifier-independent candidate banks;
- objective grading adapter with explicit parse vs instrument failure;
- pluggable generation/verifier/selector interfaces;
- task-level analysis utilities;
- compute accounting.

### Step 3 - validated grader port

Port historical grader-v3 behavior only through regression tests. Behavioral equivalence matters; source-code verbatim copying is not required.

### Step 4 - synthetic falsifiers

Before GPU work, test oracle, anti-oracle, random, constant bias, order/label bias, tail inversion, calibration-vs-ranking, program-dependent signal, unanimous/mixed pools, parse errors, duplicates, permutation invariance, and task-cluster dependence.

### Step 5 - first engineering smoke

Only after CPU tests pass, run at most a 2-3 task ENGINEERING smoke if local hardware/resources are available. No scientific interpretation.

### Step 6 - propose, do not execute, DISCOVERY_001

Rank candidate first experiments by information gain, GPU cost, number of research questions illuminated, instrument risk, and candidate-bank reuse. Write `experiments/DISCOVERY_001_PROPOSAL.md` and stop for review.

The proposal must not simply rerun the original Direct-vs-Plan Gamma experiment.

## Critical historical constraint

The historical pairwise A/B interface produced 12/12 semantic-winner reversals under candidate-order swap because the verifier favored the second-presented option. Do not reuse that exact pairwise instrument as a scientific selector. Any pairwise adapter must first pass a prospectively frozen position/label/token invariance validation.

## End-of-session statement

Your report must end with:

`NO SCIENTIFIC DISCOVERY RUN WAS EXECUTED.`
