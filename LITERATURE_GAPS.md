# Literature Gaps and Recurring Tensions

This file records recurring unresolved tensions rather than claiming universally agreed gaps. Recheck the literature before promoting any finding.

## 1. Verifiability is distribution-dependent

Recent work shows verifier effectiveness changes with problem difficulty, generator capability, verifier capability, and model family.

Open space: within the same generator and task, do semantic reasoning programs create different error morphologies or trace structures that change verifiability?

## 2. Pointwise scoring is not obviously the right primitive

Pairwise, listwise, tournament, generative, and scalar verification have different failure modes and costs.

Open space: what candidate-pool properties determine which comparison topology works, and when do presentation-order biases dominate topology gains?

## 3. Process versus outcome verification remains regime-dependent

Process supervision can help in some math settings, while later multi-domain work reports cases where outcome-style generative verification is more robust and stepwise aggregation compounds errors on long or self-correcting traces.

Open space: trace morphology x verification granularity under matched compute.

## 4. Verification effort is multi-dimensional

Effort may mean repeats, verifier size, reasoning depth, token budget, decomposition, tool access, process checking, critique, or escalation.

Open space: separate capability-changing effort from variance-reduction effort and measure marginal value per actual GPU-second.

## 5. Score-success monotonicity can fail

Adaptive test-time methods often assume higher cheap scores imply greater success probability.

Open space: map local monotonicity violations and whether they depend on reasoning program, difficulty, or candidate width.

## 6. Best-of-N exposes verifier tails and Goodhart effects

Selection pressure can amplify reward-model proxy errors.

Open space: program-conditioned tail reliability, width-dependent failure, and uncertainty-aware selection on objectively gradable reasoning tasks.

## 7. Calibration and ranking are distinct

AUC, calibration, verdict balance, tail correctness, and deployed selection utility need not agree.

Open space: when do calibration, uncertainty bounds, abstention, or distributional scores improve selection rather than merely diagnostics?

## 8. Heterogeneous portfolios are promising but poorly decomposed

Mixed-model and mixed-configuration portfolios can outperform single configurations.

Open space: separate capability diversity from semantic-program diversity and identify cheap statistics that predict portfolio value.

## 9. Structured reasoning may change auditability independently of accuracy

Rationale-aware and semi-structured reasoning work suggests trace representation affects auditability.

Open space: causal interventions on representation while holding task/model/final-answer properties as fixed as possible.

## 10. Cost conclusions depend on the compute metric

Tokens, GPU-seconds, wall-clock latency, model-load overhead, and sequential-versus-parallel execution can change the apparent optimum.

Open space: compare policies under several real deployment cost metrics.

## 11. No single test-time scaling strategy universally dominates

Recent comparative work increasingly reports regime dependence.

Open space: build empirical phase diagrams identifying where generation, verification, repair, search, or stopping has the highest marginal value.

## 12. Evaluation itself is part of the problem

Order/token priors, dependent repeats, invalid graders, censoring, and dynamic-range limitations can change conclusions.

Open space: standard instrument-invariance tests and candidate-bank diagnostics that predict when end-to-end scaling claims are trustworthy.

## Priority criteria

A thread is high priority when at least three hold:

- surrounding phenomenon exists in multiple papers but a moderator/mechanism remains unresolved;
- objective outcomes are available;
- one-GPU testing is feasible with reusable banks;
- positive, null, and inversion outcomes are all informative;
- the result can expose a mechanism rather than only a leaderboard delta;
- later clean confirmation is feasible.
