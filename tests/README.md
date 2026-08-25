# Tests

Before any scientific GPU work, the suite should cover:

- immutable spec/hash identity;
- schema validation;
- deterministic and isolated seed namespaces;
- task-family containment;
- no gold/objective-label leakage into verifier prompts;
- objective-grader regression;
- score orientation and presentation/label/token invariance;
- verifier-independent candidate-bank reuse;
- resume and duplicate-record behavior;
- raw coverage;
- task-level aggregation;
- cost accounting;
- oracle/anti-oracle/random/null synthetic behavior;
- tail inversion / Goodhart fixtures;
- calibration-vs-ranking separation.
