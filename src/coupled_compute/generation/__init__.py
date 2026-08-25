"""Pluggable, verifier-independent candidate generation."""

from coupled_compute.generation.base import GenerationBackend, GenerationOutput, GenerationProgram
from coupled_compute.generation.bank import CandidateJob, bank_identity, candidate_jobs
from coupled_compute.generation.direct import DirectProgram

__all__ = [
    "CandidateJob", "DirectProgram", "GenerationBackend", "GenerationOutput",
    "GenerationProgram", "bank_identity", "candidate_jobs",
]
