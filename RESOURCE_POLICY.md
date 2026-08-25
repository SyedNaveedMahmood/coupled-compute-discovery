# Resource Policy

## Default hardware target

Single NVIDIA RTX 4080 SUPER, 16 GB VRAM unless an active experiment records another machine.

## Historical baselines allowed for engineering reuse

These are baselines, not mandatory scientific choices:

- generator: `Qwen/Qwen3-4B@1cfa9a7208912126459214e8b04321603b3df60c`
- verifier: `Qwen/Qwen2.5-Math-1.5B-Instruct@aafeb0fc6f22cbf0eaeed126eff8be45b0360a35`
- dataset: `HuggingFaceH4/MATH-500@6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be`

A larger or quantized verifier is allowed after an engineering benchmark records exact model revision, quantization, context, memory, and cost.

## Compute discipline

- sequentially load models when VRAM requires it;
- cache candidate banks and reuse them;
- do not store full-vocabulary logits unless needed;
- start with 10-30 task discovery probes;
- expand only when the result changes a decision;
- compare methods with actual GPU-seconds, tokens, and latency rather than call count alone.
