# Implementation Roadmap

Build a modular experiment platform, not a monolithic gate runner.

## Required package boundaries

### `config`
Immutable experiment specs, schema validation, prompt/config hashing, run identity.

### `registry`
Append-only experiment ledger and reproducibility registry.

### `records`
Separate immutable Task, Generation, Utility, Verification, Selection, and Analysis records.

### `data`
Pinned objective benchmark adapters, deterministic task manifests, task-family containment.

### `generation`
Pluggable semantic programs. Start with Direct; add Plan->Solve only as a separate adapter. Candidate-bank identity must exclude verifier identity.

### `grading`
Objective grading with explicit `PARSE_ERROR` versus reference/instrument failure. Port historical validated grader-v3 behavior through regression tests.

### `verification`
Interfaces for pointwise, pairwise, listwise/tournament, process, generative audit, decomposed checks, tool/formal checks, and uncertainty wrappers. Implement only what is needed for the next cheap discriminating experiment.

### `selection`
Random, majority/self-consistency, scalar BoN, tournament, uncertainty-aware, abstain/escalate, and heterogeneous portfolio selectors. Oracle/anti-oracle are debug/analysis only.

### `analysis`
Task-level effects, task-clustered uncertainty, ROC/calibration, score-success monotonicity, tail reliability, pool morphology, oracle/random headroom, program/domain/difficulty maps, and cost-performance frontiers.

### `cost`
Tokens, calls, GPU-seconds, wall time, model-load time, and peak VRAM.

## Engineering sequence

1. Write `notes/REUSE_AUDIT.md` before porting historical code.
2. Implement spec/registry/records.
3. Port objective grader behavior with regression tests.
4. Implement one verifier-independent candidate-bank vertical slice with mock inference first.
5. Add synthetic/null fixtures.
6. Run full CPU tests.
7. Run a maximum 2-3 task ENGINEERING smoke if hardware is available.
8. Propose the first discovery matrix and stop for review.

Do not implement all 26 research questions up front.
