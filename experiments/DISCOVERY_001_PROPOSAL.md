# DISCOVERY_001 Proposal — Objective Portfolio Morphology

**Mode:** `DISCOVERY`
**Primary question IDs:** `RQ15`, `RQ16`
**Secondary question IDs:** `RQ13`, `RQ19`, `RQ26`
**Status:** `PLANNED — NOT EXECUTED`
**Scientific verifier calls proposed:** none

## Decision summary

The recommended first discovery experiment is a verifier-free, objectively
graded map of heterogeneous semantic-program portfolios. It asks whether
diversifying the *way* one generator represents and checks a solution creates
candidate-pool complementarity at matched generation width, and whether simple
pre-verification diversity statistics predict that complementarity.

This is deliberately not the historical Direct-versus-Plan interaction. It is
a three-program portfolio and pool-morphology study whose primary estimands are
mixed-portfolio headroom and diversity predictiveness. Direct is one baseline,
not one side of a privileged two-condition hypothesis.

No scientific run is authorized by this proposal. The exact task manifest,
prompt files, source revision, environment, expected identities, and executable
spec require review and a separate freeze.

## Ranked candidate first experiments

Scores are prospective judgments on a 1–5 scale, where 5 is most favorable
except for instrument risk, where 5 is highest risk.

| Rank | Candidate | Information gain | Estimated GPU cost | Questions illuminated | Instrument risk | Bank reuse | Decision |
|---:|---|---:|---|---:|---:|---:|---|
| 1 | Objective heterogeneous semantic-program portfolio morphology | 5 | Medium: about 288 generation calls; no verifier calls | 7 (`RQ15`, `RQ16`, `RQ13`, `RQ19`, `RQ26`, plus downstream `RQ01`/`RQ21`) | 1 | 5 | Recommend as `DISCOVERY_001` |
| 2 | Single-program generation-width and difficulty phase map | 4 | Medium-high: one 16-candidate bank over 20–24 tasks | 4 (`RQ13`, `RQ19`, `RQ21`, `RQ26`) | 1 | 5 | Strong fallback if three prompts cannot be cleanly matched |
| 3 | Self-correction trace morphology × process/outcome checking | 5 | High: multi-stage generation, annotation, and two verifier modes | 5 (`RQ07`, `RQ08`, `RQ09`, `RQ23`, `RQ26`) | 4 | 4 | Defer until both verifier interfaces qualify |
| 4 | Generator–verifier family cross-matrix | 4 | High: several model loads and repeated rescoring | 4 (`RQ10`, `RQ11`, `RQ24`, `RQ26`) | 5 | 4 | Defer; current generative-verdict smoke failed parsing |
| 5 | Offline generate/verify/repair/stop marginal-value map | 5 | Very high: needs candidate, verifier, and repair banks | 4 (`RQ17`, `RQ18`, `RQ25`, `RQ26`) | 4 | 5 | Premature until stable headroom exists; no controller work |

Rank 1 wins because every sign of the result is informative, objective grading
avoids the current verifier bottleneck, and the bank can later be rescored for
width, tail, calibration, process/outcome, verifier-size, and allocation
questions without regenerating candidates.

## Question

At fixed generator, task, sampling policy, nominal candidate width, and final
answer format:

1. Do pools that mix distinct one-response semantic programs have more
   objective any-correct/oracle headroom than homogeneous pools?
2. Does majority/self-consistency utility change in the same direction as
   oracle headroom, or does representation diversity mainly create unusable
   disagreement?
3. Which verifier-independent statistics—normalized-answer disagreement,
   trace-length dispersion, lexical distance, or program balance—predict the
   task-level gain or loss from mixing programs?

No directional hypothesis is required. Positive complementarity, a stable
null, a difficulty boundary, or a mixed-portfolio inversion would all sharpen
later work.

## Why this experiment now

The platform now supports immutable specs, verifier-independent banks,
validated objective grading, raw failure coverage, task-level analysis, and
actual compute accounting. The bounded GPU engineering smoke also exposed a
0/4 verdict parse-coverage failure for the first generative verifier prompt.
Using that opened and unqualified verifier in discovery would violate the
instrument rule.

An objective portfolio map is therefore the cheapest scientific question that
can generate broadly reusable evidence without treating a failed verifier as a
selector or tuning it against discovery outcomes.

## Provisional literature positioning

`LITERATURE_GAPS.md` identifies heterogeneous portfolios as promising but
poorly decomposed, particularly the distinction between model/configuration
diversity and semantic-program diversity. It also identifies candidate-pool
morphology and score monotonicity as under-measured moderators.

This is provisional positioning, not a novelty claim. A current literature
audit is required before execution, and a renewed audit is mandatory before
any finding is promoted beyond discovery.

## Resources and exact revisions proposed

- Generator engineering baseline:
  `Qwen/Qwen3-4B@1cfa9a7208912126459214e8b04321603b3df60c`.
- Objective dataset baseline:
  `HuggingFaceH4/MATH-500@6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be`,
  source split `test`.
- Objective grader behavior:
  `math_grader_v3` / `math_normalization_v3`; the executable spec must bind
  the final source-tree hash and regression-suite result.
- Learned verifier: none in the proposed discovery conditions.
- Hardware: whichever single machine is used must be recorded exactly. The
  first-session engineering hardware was an RTX 3090 with 24 GiB, which differs
  from the default RTX 4080 SUPER target in `RESOURCE_POLICY.md`.

These are proposed resources, not a frozen executable spec. A two-task
`ENGINEERING` timing check of the final three prompts must precede discovery.

## Task bank and selection rule

- Select 24 tasks prospectively by deterministic hash within broad published
  subject/level strata from the pinned dataset revision.
- Construct a new manifest from dataset fields and the stated rule; do not use
  historical G-series manifests or outcomes.
- Keep task families contained.
- Record all selected task IDs before generation.
- Reserve the remaining task supply. No claim from these 24 tasks is
  confirmatory, and no post-hoc threshold may redefine task membership.

Twenty-four tasks sit inside the resource policy's 10–30 task initial range and
provide enough clusters for a discovery stability map without pretending to
deliver confirmation-grade precision.

## Generation programs

All programs use one final model response, the same model revision, sampling
parameters, maximum new-token budget, and final `\boxed{}` answer contract.
The exact prompt text and hashes must be frozen before execution.

1. `direct_freeform_v1`: solve directly with concise work.
2. `equation_first_v1`: identify quantities/relations, write a compact
   equation or invariant, then solve in the same response.
3. `solve_check_final_v1`: solve, perform an explicit independent check, then
   emit one final answer in the same response.

The third program is not the historical two-stage Plan-to-Solve adapter. There
is no frozen plan bank, no plan-conditioned second call, and no Direct/Plan
interaction gate.

Generate four independently seeded candidates per task and program:

`24 tasks × 3 programs × 4 forks = 288 GenerationRecords`.

Candidate identity must contain only manifest, generator, model config,
program, template, seed namespace, task, and fork information. It must not
contain grader outcomes, verifier identity, selector identity, or analysis
choices.

## Pool construction

For each task, construct six frozen width-four pools from the same bank:

- three homogeneous pools, one containing all four candidates from each
  program; and
- three heterogeneous pools with `(2,1,1)` allocation, rotating which program
  contributes two candidates.

This yields `24 × 6 = 144` task-pools. Candidate membership and allocation
rotation are determined from candidate hashes, never from utilities.

## Outcomes and diagnostics

Record and report regardless of direction:

- candidate accuracy and `PARSE_ERROR` rate by program;
- unanimous-correct, unanimous-wrong, mixed, and correct-count pool morphology;
- any-correct/oracle utility, exact random expectation, anti-oracle floor, and
  oracle-minus-random headroom;
- majority/self-consistency utility with a frozen normalized-answer and tie
  rule;
- heterogeneous-minus-homogeneous paired task effects for oracle and majority;
- answer-disagreement, trace-length dispersion, lexical-distance, and program
  balance diagnostics;
- difficulty/subject maps labeled exploratory;
- task leave-one-out stability;
- actual prompt/output tokens, model calls, GPU-seconds, wall time,
  model-load time, and peak VRAM; and
- cost-performance frontiers under calls, tokens, GPU-seconds, and latency.

Oracle and anti-oracle are analysis/debug quantities only. They are not
deployable selectors and must be marked `debug_only` in selection records.

## Primary estimands and analysis

For task `t`, define:

- `H_oracle(t)` as mean any-correct utility over the three heterogeneous pools
  minus mean any-correct utility over the three homogeneous pools; and
- `H_majority(t)` analogously for the frozen majority selector.

Report the task mean, task-clustered bootstrap interval, full task distribution,
and leave-one-task-out range for both. Also report each program and allocation
cell separately; do not collapse an inversion or ugly condition.

Diversity-predictiveness models are descriptive and interpretable only. Use
task-level cross-validation and report incremental prediction over pool correct
count only when that count is an explicitly labeled oracle analysis. Do not
build a learned online controller.

No discovery p-value is a publication confirmation. No PASS/FAIL gate is
defined for this experiment.

## Mechanical validity checks

The executable spec must prospectively require:

- exact resource revision, task-manifest hash, prompt hashes, source-tree hash,
  and run-identity hash;
- exact 24-task, 288-generation, and 288-utility raw coverage;
- unique candidate IDs and exact resume behavior;
- independent seed namespaces and order-independent job enumeration;
- task/family containment;
- candidate-bank identity invariant to any later verifier configuration;
- no gold/reference/utility fields available to generation or pool construction;
- every raw output retained, including truncations and parse failures;
- any `GOLD_UNPARSEABLE` or `GRADER_ERROR` treated as an instrument failure,
  never as an incorrect candidate;
- task, not candidate row, as the uncertainty unit; and
- compute-budget enforcement using actual recorded metrics.

Candidate `PARSE_ERROR` is an observed generation outcome and does not by
itself invalidate the run. Missing raw coverage, gold/reference failure,
grader failure, identity conflict, family leakage, or budget overrun makes the
affected condition mechanically invalid and preserves all preceding records.

## Compute budget and stop rules

The frozen execution spec should cap:

- tasks at 24;
- generation calls at 288, plus at most six pre-discovery calls in a separately
  versioned two-task `ENGINEERING` timing check;
- learned-verifier calls at zero;
- maximum new tokens at one common prospectively chosen value per call; and
- total GPU-seconds at a value derived from the final engineering benchmark,
  with a hard ceiling no greater than two GPU-hours on the recorded machine.

Stop without replacement if raw coverage, revision, manifest, prompt, seed,
grader, or cost instrumentation checks fail. Do not repair a scientific run in
place; diagnose under a new `ENGINEERING` identity and version any later
discovery spec prospectively.

## Expected record counts

Proposed exact raw counts:

| Family | Count |
|---|---:|
| TaskRecord | 24 |
| GenerationRecord | 288 |
| UtilityRecord | 288 |
| VerificationRecord | 0 |
| SelectionRecord | 288 (`144 pools × {majority, oracle-debug}`) |
| AnalysisRecord | 25 (`24 task summaries + 1 aggregate summary`) |

Random expectation, anti-oracle floor, morphology, and diversity quantities
are stored in AnalysisRecords rather than invented model-verifier rows.

## What would motivate the next experiment

- Stable positive heterogeneous oracle headroom with weak majority capture:
  prioritize a separately qualified verifier or uncertainty-aware selector on
  this frozen bank (`RQ06`, `RQ13`, `RQ21`, `RQ22`).
- Positive gains associated with specific diversity statistics: design a fresh
  mechanism intervention that changes that statistic without using objective
  outcomes for online selection.
- Difficulty- or subject-localized complementarity: replicate prospectively on
  a fresh slice before treating the subgroup as more than post-hoc discovery.
- Stable majority gains as well as oracle gains: test width/cost scaling and a
  second domain.

## What would kill or pause the thread

- Near-zero oracle-minus-random headroom across mixed pools: pause selector and
  verifier work on this bank.
- Heterogeneous pools consistently lose both oracle and majority utility at
  matched width: record the inversion and shift toward single-program width or
  a mechanism study; do not relax the portfolio definition.
- Diversity metrics fail to predict task-level portfolio value: retain the
  null and do not build an allocation controller from them.
- Instrument failure or unstable cost instrumentation: stop discovery and
  return to a versioned `ENGINEERING` diagnosis.

## Reusable artifacts

If executed after review, the bank should support later pointwise, pairwise,
listwise, process/outcome, calibration, width/tail, verifier-size, and
uncertainty-aware analyses. Any such reuse must preserve the generation bank
unchanged and qualify the exact new verifier interface independently before
scientific selection.

## Review boundary

This proposal intentionally stops before task selection, prompt authoring,
executable-spec freezing, model loading, or candidate generation.

`DISCOVERY_001` has not been executed.
