"""Lazy local-only Transformers generation with measured GPU resources."""

from __future__ import annotations

import time
from typing import Any

from coupled_compute.cost.accounting import ComputeCost
from coupled_compute.generation.base import GenerationBackend, GenerationOutput
from coupled_compute.hashing import sha256_text


class TransformersGenerationBackend(GenerationBackend):
    def __init__(
        self,
        *,
        model_id: str,
        revision: str,
        backend_id: str,
        do_sample: bool,
        temperature: float = 0.6,
        top_p: float = 0.95,
        top_k: int = 20,
        enable_thinking: bool | None = None,
    ) -> None:
        self.model_id = model_id
        self.revision = revision
        self.backend_id = backend_id
        self.do_sample = do_sample
        self.temperature = temperature
        self.top_p = top_p
        self.top_k = top_k
        self.enable_thinking = enable_thinking
        self._model: Any = None
        self._tokenizer: Any = None
        self._pending_load_seconds = 0.0

    def _load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is required for the GPU engineering backend")
        started = time.perf_counter()
        self._tokenizer = AutoTokenizer.from_pretrained(
            self.model_id, revision=self.revision, local_files_only=True,
        )
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_id,
            revision=self.revision,
            local_files_only=True,
            dtype=torch.bfloat16,
            device_map={"": 0},
        )
        self._model.eval()
        torch.cuda.synchronize()
        self._pending_load_seconds = time.perf_counter() - started

    def _chat_text(self, prompt: str) -> str:
        kwargs: dict[str, Any] = {
            "tokenize": False,
            "add_generation_prompt": True,
        }
        if self.enable_thinking is not None:
            kwargs["enable_thinking"] = self.enable_thinking
        try:
            return self._tokenizer.apply_chat_template(
                [{"role": "user", "content": prompt}], **kwargs,
            )
        except TypeError:
            kwargs.pop("enable_thinking", None)
            return self._tokenizer.apply_chat_template(
                [{"role": "user", "content": prompt}], **kwargs,
            )

    def generate(self, prompt: str, *, seed: int, max_new_tokens: int) -> GenerationOutput:
        self._load()
        import torch

        chat_text = self._chat_text(prompt)
        encoded = self._tokenizer(chat_text, return_tensors="pt")
        encoded = {key: value.to("cuda:0") for key, value in encoded.items()}
        input_length = int(encoded["input_ids"].shape[-1])
        # Transformers 5.x no longer accepts a per-call ``generator`` kwarg
        # for this model family. The smoke is strictly sequential, so freezing
        # both global CPU and CUDA RNGs before each call preserves job-order
        # independence without leaking scheduler state into sampling.
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        generation_kwargs: dict[str, Any] = {
            "max_new_tokens": max_new_tokens,
            "do_sample": self.do_sample,
            "pad_token_id": self._tokenizer.pad_token_id or self._tokenizer.eos_token_id,
        }
        if self.do_sample:
            generation_kwargs.update(
                temperature=self.temperature, top_p=self.top_p, top_k=self.top_k,
            )
        torch.cuda.reset_peak_memory_stats(0)
        start_event = torch.cuda.Event(enable_timing=True)
        end_event = torch.cuda.Event(enable_timing=True)
        wall_started = time.perf_counter()
        start_event.record()
        with torch.inference_mode():
            sequences = self._model.generate(**encoded, **generation_kwargs)
        end_event.record()
        torch.cuda.synchronize()
        wall_seconds = time.perf_counter() - wall_started
        gpu_seconds = start_event.elapsed_time(end_event) / 1000.0
        generated_ids = sequences[0, input_length:]
        text = self._tokenizer.decode(generated_ids, skip_special_tokens=True)
        eos_ids = self._model.generation_config.eos_token_id
        eos_set = {eos_ids} if isinstance(eos_ids, int) else set(eos_ids or [])
        terminated_by_eos = bool(len(generated_ids) and int(generated_ids[-1]) in eos_set)
        load_seconds = self._pending_load_seconds
        self._pending_load_seconds = 0.0
        return GenerationOutput(
            text=text,
            termination_reason="eos" if terminated_by_eos else "max_new_tokens",
            cost=ComputeCost(
                prompt_tokens=input_length,
                output_tokens=int(len(generated_ids)),
                model_calls=1,
                gpu_seconds=gpu_seconds,
                wall_seconds=wall_seconds,
                model_load_seconds=load_seconds,
                peak_vram_bytes=int(torch.cuda.max_memory_reserved(0)),
            ),
            metadata={
                "chat_prompt_hash": sha256_text(chat_text),
                "do_sample": self.do_sample,
                "temperature": self.temperature if self.do_sample else None,
                "top_p": self.top_p if self.do_sample else None,
                "top_k": self.top_k if self.do_sample else None,
                "enable_thinking": self.enable_thinking,
                "device": "cuda:0",
                "dtype": "bfloat16",
                "rng_method": "torch_manual_seed_and_cuda_manual_seed_all_v1",
            },
        )

    def close(self) -> None:
        if self._model is None:
            return
        import gc
        import torch

        self._model = None
        self._tokenizer = None
        gc.collect()
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
