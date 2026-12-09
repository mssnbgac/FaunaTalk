"""End-to-end clip analysis: file → features → species heuristics → envelope.

Species dispatch is explicit — the isolation guardrail. Only species with a
registered heuristic module are analyzed; everything else returns an
ambiguous envelope stating that audio analysis is not yet available for it,
never a borrowed cross-species guess.
"""

from __future__ import annotations

from pathlib import Path

from faunatalk.ingestion.features import extract_features, load_audio
from faunatalk.reasoning.envelope import build_envelope
from faunatalk.reasoning.triage import ModalityScores, Triage, classify
from faunatalk.safety.red_flags import RedFlag

SUPPORTED_SPECIES = {"canine"}


def _unsupported(species: str, profile_id: str, reason: str) -> dict:
    res = classify(
        profile_id, species,
        ModalityScores(audio=0.2, posture=0.2, baseline_deviation=0.2),
        congruence=0.1,
        red_flags=None,
        notes=[reason],
    )
    return build_envelope(res)


def analyze_clip(path: Path, species: str, profile_id: str = "unknown") -> dict:
    try:
        x, sr, from_video = load_audio(Path(path))
        feats = extract_features(x, sr)
    except ValueError as e:
        return _unsupported(species, profile_id, f"audio could not be processed: {e}")

    if species not in SUPPORTED_SPECIES:
        return dict(
            _unsupported(
                species, profile_id,
                f"audio heuristics are not yet available for '{species}'; "
                "no cross-species borrowing is performed",
            ),
            features=feats.summary(),
            source_was_video=from_video,
        )

    if species == "canine":
        from faunatalk.profiles.species.canine.heuristics import interpret_canine

        interp = interpret_canine(feats)

    res = classify(
        profile_id,
        species,
        # audio-only session: posture unknown (neutral 0), baseline not yet
        # established for ad-hoc uploads (neutral 0.2 keeps composite honest)
        ModalityScores(audio=interp.audio_score, posture=0.0,
                       baseline_deviation=interp.audio_score),
        congruence=interp.congruence,
        red_flags=interp.red_flags,
        ethological_states=interp.ethological_states,
        notes=interp.notes,
        heuristic=True,
    )
    envelope = build_envelope(res)
    envelope["features"] = feats.summary()
    envelope["source_was_video"] = from_video
    return envelope
