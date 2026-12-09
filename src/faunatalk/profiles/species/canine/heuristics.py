"""Canine audio heuristics — v0.

WARNING / HONESTY NOTE: these are transparent, hand-written acoustic rules,
not a validated ethological model. They are a placeholder until the Phase 1
dataset trains a real classifier. Every output they produce is labelled as
heuristic in the response payload. They are deliberately biased toward
'needs_attention' or 'ambiguous' rather than 'normal' when evidence is
weak, because missing a problem costs more than a false nudge.

Rule families (all numbers from typical canine vocalization ranges in the
ethological literature; thresholds are engineering estimates):
- Whine / hunger-attention call: sustained pitch 300-1200 Hz, voiced,
  low burst rate, moderate energy.
- Bark bursts: repeated short bursts, pitch 150-700 Hz, burst rate 0.5-6 /s.
- Acute distress: very loud, long, high, continuous pitch — the only
  pattern allowed to raise the acute_distress_vocalization red flag from
  audio alone, and only with strong evidence.
- Growl / discomfort: sustained low pitch 50-180 Hz, voiced, broadband.
- Quiet / resting: silence-dominated, low RMS.
"""

from __future__ import annotations

from dataclasses import dataclass

from faunatalk.ingestion.features import AudioFeatures
from faunatalk.safety.red_flags import RedFlag


@dataclass
class AudioInterpretation:
    audio_score: float            # 0 = calm, 1 = strong deviation signal
    congruence: float             # signal quality of this single modality
    ethological_states: list      # [{label, confidence, contributing_modalities}]
    red_flags: list               # [RedFlag]
    notes: list                   # human-readable reasoning trace


def interpret_canine(f: AudioFeatures) -> AudioInterpretation:
    notes: list[str] = []

    # --- Signal quality gate -------------------------------------------------
    # NOTE: a continuous sustained tone has no quiet floor to measure against,
    # so frame-SNR reads ~0 dB. Treat a strongly voiced signal as adequate.
    if f.duration_s < 1.0:
        return AudioInterpretation(
            audio_score=0.3, congruence=0.2, ethological_states=[],
            red_flags=[], notes=["clip shorter than 1 s: inconclusive"],
        )
    if f.peak < 0.02 or f.silence_ratio > 0.98:
        return AudioInterpretation(
            audio_score=0.2, congruence=0.25, ethological_states=[],
            red_flags=[], notes=["recording too quiet or too noisy for analysis"],
        )
    eff_snr = f.snr_db if f.snr_db >= 3 else (3.0 if f.voiced_ratio > 0.5 else f.snr_db)
    quality = min(1.0, 0.45 + 0.05 * min(eff_snr, 12))  # 0.45..1.0
    notes.append(f"signal quality: snr {f.snr_db} dB, voiced {f.voiced_ratio:.0%}")

    # --- Rule families --------------------------------------------------------
    states: list[dict] = []
    score = 0.0
    red_flags: list[RedFlag] = []

    quiet = f.silence_ratio > 0.7 and f.rms < 0.02
    pitched = f.voiced_ratio > 0.3 and f.f0_hz > 0

    # 1. Acute distress: very loud + long + high + continuous. The loudness
    #    bar (0.18 RMS) is deliberately high: only unmistakably intense
    #    sustained calling may raise a red flag from audio alone.
    distress = (
        f.rms > 0.18
        and f.duration_s > 5.0
        and f.f0_hz > 700
        and f.voiced_ratio > 0.6
        and f.burst_rate_hz < 1.5
    )
    if distress:
        red_flags.append(RedFlag.ACUTE_DISTRESS_VOCALIZATION)
        states.append({
            "label": "acute_distress_calling",
            "confidence": round(min(0.9, 0.4 + f.voiced_ratio / 2), 2),
            "contributing_modalities": ["audio"],
        })
        score = 1.0
        notes.append("sustained loud high-pitch calling: treating as acute distress")
        return AudioInterpretation(score, quality, states, red_flags, notes)

    # 2. Whine family: hunger / attention-seeking
    if pitched and 300 <= f.f0_hz <= 1200 and f.burst_rate_hz < 1.5 and f.rms > 0.01:
        conf = min(0.85, 0.35 + 0.4 * f.voiced_ratio + 0.1 * f.duration_s / 10)
        states.append({
            "label": "hungry_resource_seeking_restless",
            "confidence": round(conf, 2),
            "contributing_modalities": ["audio"],
        })
        states.append({
            "label": "anxious_fearful_phobic",
            "confidence": round(conf * 0.6, 2),
            "contributing_modalities": ["audio"],
        })
        score = max(score, 0.65)
        notes.append(f"whine-like contour (f0 ~{f.f0_hz:.0f} Hz, sustained): "
                     "hunger/attention or mild anxiety")

    # 3. Bark bursts: alert / territorial (usually not a welfare problem)
    if f.burst_count >= 4 and 0.3 <= f.burst_rate_hz <= 8:
        states.append({
            "label": "alert_territorial_vigilant",
            "confidence": round(min(0.8, 0.3 + 0.1 * f.burst_count), 2),
            "contributing_modalities": ["audio"],
        })
        score = max(score, 0.4)
        notes.append(f"{f.burst_count} bark-like bursts at {f.burst_rate_hz}/s: "
                     "alert or territorial calling")

    # 4. Growl / low discomfort
    if pitched and 50 <= f.f0_hz < 300 and f.burst_rate_hz < 1.0 and f.rms > 0.02:
        states.append({
            "label": "discomfort_acute_somatic_pain",
            "confidence": 0.45,   # capped: growls are also play/normal signals
            "contributing_modalities": ["audio"],
        })
        score = max(score, 0.6)
        notes.append(f"low sustained pitch (f0 ~{f.f0_hz:.0f} Hz): possible growl — "
                     "check context before acting on it")

    # 5. Quiet resting
    if quiet and not states:
        states.append({
            "label": "resting_contentment",
            "confidence": 0.6,
            "contributing_modalities": ["audio"],
        })
        score = 0.1
        notes.append("quiet clip: consistent with resting")

    if not states:
        states.append({
            "label": "alert_territorial_vigilant",
            "confidence": 0.35,
            "contributing_modalities": ["audio"],
        })
        score = max(score, 0.35)
        notes.append("mixed/unclear acoustic pattern: low-confidence default")

    return AudioInterpretation(score, quality, states, red_flags, notes)
