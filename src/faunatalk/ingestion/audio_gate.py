"""Audio quality gate for ingestion.

Enforces per-species SNR floors and clipping checks before any clip enters
the pipeline. Rejected clips are logged, never silently dropped.

Species SNR floors (dB):
- canine: 0 (hard-negative negatives may carry their own floor)
- avian_gallus: -5 (barn conditions; models must be robust to this)
- feline: 0 (Phase 2)
"""

from __future__ import annotations

from dataclasses import dataclass

SNR_FLOORS_DB: dict[str, float] = {
    "canine": 0.0,
    "avian_gallus": -5.0,
    "feline": 0.0,
}

REQUIRED_SAMPLE_RATES = (16000, 22050, 44100, 48000)


@dataclass
class AudioMeta:
    species: str
    sample_rate_hz: int
    snr_db: float
    clipping_detected: bool
    lossy_only_source: bool = False


def check_audio(meta: AudioMeta) -> tuple[bool, str]:
    """Return (accepted, reason)."""
    if meta.species not in SNR_FLOORS_DB:
        return False, f"unregistered species: {meta.species}"
    if meta.sample_rate_hz not in REQUIRED_SAMPLE_RATES:
        return False, f"unsupported sample rate: {meta.sample_rate_hz} Hz"
    if meta.clipping_detected:
        return False, "clipping detected"
    if meta.lossy_only_source:
        return False, "lossy-only original rejected for raw archive"
    floor = SNR_FLOORS_DB[meta.species]
    if meta.snr_db < floor:
        return False, f"snr {meta.snr_db:.1f} dB below floor {floor:.1f} dB"
    return True, "ok"
