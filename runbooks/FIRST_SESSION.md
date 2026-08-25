# First Coding Session

Do not run a scientific GPU experiment in this session.

1. Confirm clean `main` and record HEAD.
2. Read all authority docs.
3. Inspect the historical repository only for reusable validated components.
4. Write `notes/REUSE_AUDIT.md` before porting code.
5. Implement experiment spec/registry/record schemas first.
6. Implement one mock-backed vertical slice: objective task -> generation -> grade -> verify -> select -> task-level analysis.
7. Port validated grader-v3 behavior with regression tests.
8. Add synthetic fixtures for oracle, anti-oracle, random/no-signal, order bias, label bias, tail inversion, calibration-vs-ranking, and program-dependent signal.
9. Add raw-coverage, resume, leakage, hashing, seed-isolation, schema, task-cluster, and cost tests.
10. Run the full CPU suite.
11. If resources are available, run at most a 2-3 task ENGINEERING GPU smoke.
12. Write `experiments/DISCOVERY_001_PROPOSAL.md` but do not execute it.
13. Update the authoritative ledger.
14. Stop and report.

Do not create V8, G0.5 numbering, or the old G1 design.
