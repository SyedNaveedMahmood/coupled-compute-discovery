# Discovery Protocol

## Purpose

Discovery maps empirical structure and generates hypotheses. It does not produce final confirmatory claims.

## Before each run

Create an experiment spec containing:

- experiment ID and mode;
- question IDs;
- exact resource revisions;
- task bank and selection rule;
- conditions/factors;
- outcomes and diagnostics;
- maximum compute budget;
- mechanical validity checks;
- what will be recorded regardless of outcome.

A directional hypothesis is optional.

## Search transparency

Every executed condition enters the authoritative experiment ledger. Never delete a failed or boring condition.

For adaptive exploration, record what existing evidence motivated the next experiment.

## Statistics

Discovery emphasizes:

- task-level paired effects;
- task-clustered uncertainty;
- calibration/ROC/tail diagnostics;
- full distributions and subgroup maps;
- leave-one-task-out stability;
- oracle-minus-baseline headroom;
- compute-performance Pareto fronts.

Do not present uncorrected discovery p-values as confirmation.

## Candidate-bank rule

Generate candidate banks independently of verifier choice so the same texts can be rescored under multiple protocols. Preserve program, template, seed, termination, token count, and stage metadata.

## Factorial philosophy

Do not run every Cartesian combination. Prefer small fractional designs that discriminate competing explanations.

## Instrument rule

Before using any verifier/selector in a scientific discovery condition, demonstrate that the exact interface is not dominated by presentation position, label/token identity, parser failure, or other surface artifacts. Engineering failures are themselves recorded results.

## Promotion

Discovery -> mechanism/replication only when the pattern is material relative to dynamic range, stable, not an obvious instrument artifact, and cheap enough to test again on a fresh slice.
