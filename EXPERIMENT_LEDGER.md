# Experiment Ledger

GENERATED/HUMAN-READABLE VIEW - do not treat this Markdown table as the authoritative machine record.

The authoritative append-only record is `ledger/experiment_ledger.jsonl`.

| event | experiment_id | time/date | mode | status | question_ids | summary | compute | commit |
|---|---|---|---|---|---|---|---|---|
| legacy-init | REPO_INIT_001 | 2026-08-25 | ENGINEERING | COMPLETE | RQ26 | Clean open-discovery repository initialized; no model calls or scientific experiment executed. | {'gpu_seconds': 0} | b8f31f37ed46 |
| a9a782a7d2d9 | ENG_GPU_SMOKE_001 | 2026-08-25T06:23:55+00:00 | ENGINEERING | FAILED | RQ26 | GPU backend failed before a forward pass because Transformers rejected the per-call generator argument. | {'gpu_seconds': None, 'model_calls': 0, 'outer_wall_seconds': 17.0} | 9cb7199c7638 |
| 262d547d49b2 | ENG_GPU_SMOKE_002 | 2026-08-25T06:26:05+00:00 | ENGINEERING | FAILED | RQ26 | Two-task GPU smoke preserved all records and stopped before selection after 0/4 generative verdicts parsed. | {'gpu_seconds': 10.420996734619141, 'model_calls': 8, 'model_load_seconds': 7.006464000034612, 'output_tokens': 176, 'peak_vram_bytes': 8088715264, 'prompt_tokens': 564, 'wall_seconds': 10.421451099973638} | 9cb7199c7638 |
| 6605548edc45 | ENG_PLATFORM_001 | 2026-08-25T06:27:05+00:00 | ENGINEERING | COMPLETE | RQ26 | Three-task mock vertical slice completed and exact resume reproduced all immutable records. | {'gpu_seconds': 0.0, 'model_calls': 12, 'output_tokens': 42, 'peak_vram_bytes': 0, 'prompt_tokens': 288, 'wall_seconds': 0.0} | 9cb7199c7638 |
| 7533d6244410 | DISCOVERY_001 | 2026-08-25T06:30:00+00:00 | DISCOVERY | PLANNED | RQ15, RQ16, RQ13, RQ19, RQ26 | Objective heterogeneous semantic-program portfolio morphology proposed; no executable spec frozen and no discovery run executed. | {'gpu_seconds': 0.0, 'model_calls': 0} | 9cb7199c7638 |
