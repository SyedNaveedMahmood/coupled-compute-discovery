# Agent Instructions - Coupled Compute Discovery Lab

## Authority order

1. `AGENTS.md`
2. `DISCOVERY_PROTOCOL.md` or `CONFIRMATION_PROTOCOL.md`
3. active experiment specification
4. `RESOURCE_POLICY.md`
5. implementation docs and tests
6. `ORIGIN.md` only for historical constraints and provenance

## Mission

Discover reproducible empirical structure in:

- generation strategy;
- verification method;
- verification effort;
- task/error structure;
- candidate-pool structure; and
- actual test-time compute.

Do not optimize toward the original Direct-vs-Plan hypothesis or any other predetermined positive result.

## Run modes

Every run declares exactly one mode:

- `ENGINEERING`: instrument, pipeline, cost, or resource validation only.
- `DISCOVERY`: broad hypothesis-generating exploration.
- `MECHANISM`: intervention intended to discriminate explanations for an observed pattern.
- `REPLICATION`: repeat a discovered pattern on a fresh model/task/verifier/domain slice.
- `CONFIRMATION`: frozen claim on untouched data; preregistration required.

## Non-negotiable rules

- Never call exploratory evidence confirmatory.
- Never hide a null, failed, ugly, or contradictory condition.
- Never change grading, exclusions, task membership, thresholds, or analysis after seeing outcomes without versioning the change prospectively.
- Task is the default uncertainty unit unless justified otherwise.
- Record actual prompt/output tokens, model calls, GPU-seconds, wall time, and peak VRAM whenever available.
- Prefer cheap falsifiers and reusable candidate banks before large sweeps.
- Candidate generation must be verifier-independent.
- Objective grading, verification, selection, and analysis must remain separate record families.
- All resource revisions and experiment identities must be immutable and hashable.
- Do not build a learned controller until offline oracle/value-of-information maps show meaningful allocation headroom.

## Discovery discipline

Broad exploration is allowed because the search itself is part of the scientific record. Therefore:

- maintain an append-only experiment ledger;
- report effect sizes, uncertainty, stability maps, and cost-performance frontiers;
- label all post-hoc subgroup findings as post-hoc;
- use untouched follow-up data before promoting a pattern;
- do not use uncorrected discovery p-values as publication confirmation.

## Promotion rule

A discovery may be proposed for confirmation only if it has:

1. nontrivial magnitude relative to achievable dynamic range;
2. stability across at least two independent slices;
3. a plausible mechanism or crisp discriminating follow-up;
4. no obvious instrument failure;
5. feasible task-level power/precision on untouched data; and
6. a renewed literature novelty audit.

If these fail, keep exploring or stop the thread. Do not rescue it by threshold relaxation.

## Historical warning

The previous project found grader defects, strong verifier option/order priors, noise-rewarding gates, weak repeat-based verification effort, and insufficient task-level power. Those are constraints to design around, not claims to erase.
