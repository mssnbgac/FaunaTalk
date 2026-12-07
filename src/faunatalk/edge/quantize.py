"""Edge deployment helpers (offline-first guardrail).

Primary monitoring and emergency hazard alerts must remain fully
operational without cloud connectivity. This module exposes the
quantization contract for edge-native models; concrete backends
(ONNX Runtime / TFLite / ExecuTorch) land in Phase 2.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EdgeModelSpec:
    name: str
    species: str
    task: str  # e.g. "audio_triage", "keypoint_extraction"
    target_backend: str  # "onnx", "tflite", "executorch"
    max_model_size_mb: float
    offline_capable: bool = True


CANINE_AUDIO_TRIAGE = EdgeModelSpec(
    name="canine-audio-triage-v0",
    species="canine",
    task="audio_triage",
    target_backend="onnx",
    max_model_size_mb=50.0,
)

AVIAN_AUDIO_TRIAGE = EdgeModelSpec(
    name="gallus-audio-triage-v0",
    species="avian_gallus",
    task="audio_triage",
    target_backend="onnx",
    max_model_size_mb=50.0,
)


def validate_edge_spec(spec: EdgeModelSpec) -> list[str]:
    errors = []
    if not spec.offline_capable:
        errors.append("primary monitoring models must be offline capable")
    if spec.max_model_size_mb > 100:
        errors.append("model exceeds edge budget of 100 MB")
    return errors
