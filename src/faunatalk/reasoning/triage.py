"""Triage classifier envelope and output construction.

MVP label scheme: normal / needs_attention / emergency / ambiguous.
Emergency is never produced here directly; it is set only by the red-flag
engine. Ambiguous is produced whenever cross-modal congruence is below
threshold, and it forces an uncertainty note rather than a best guess.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

from faunatalk.safety.red_flags import RedFlag, emergency_advisory


class Triage(str, Enum):
    NORMAL = "normal"
    NEEDS_ATTENTION = "needs_attention"
    EMERGENCY = "emergency"
    AMBIGUOUS = "ambiguous"


CONGRUENCE_THRESHOLD = 0.55


@dataclass
class ModalityScores:
    audio: float
    posture: float
    baseline_deviation: float


@dataclass
class TriageResult:
    profile_id: str
    species: str
    triage: Triage
    confidence: float
    red_flags: list[RedFlag] = field(default_factory=list)
    uncertainty_note: str | None = None
    advisory: dict | None = None
    ethological_states: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    heuristic: bool = False
    ts: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def classify(
    profile_id: str,
    species: str,
    scores: ModalityScores,
    congruence: float,
    red_flags: list[RedFlag] | None = None,
    ethological_states: list[dict] | None = None,
    notes: list[str] | None = None,
    heuristic: bool = False,
) -> TriageResult:
    flags = red_flags or []

    # Guardrail 1: red flags lock the output to emergency + escalation.
    if flags:
        adv = emergency_advisory(flags)
        return TriageResult(
            profile_id=profile_id,
            species=species,
            triage=Triage.EMERGENCY,
            confidence=1.0,
            red_flags=[f.value for f in flags],
            notes=notes or [],
            heuristic=heuristic,
            advisory={"kind": adv.kind, "text": adv.text, "disclaimer": adv.disclaimer},
        )

    # Guardrail 2: low cross-modal congruence forces ambiguity, never a guess.
    if congruence < CONGRUENCE_THRESHOLD:
        return TriageResult(
            profile_id=profile_id,
            species=species,
            triage=Triage.AMBIGUOUS,
            confidence=congruence,
            notes=notes or [],
            heuristic=heuristic,
            uncertainty_note=(
                "Sensor evidence is inconclusive. No behavioral classification is "
                "offered; continue monitoring or improve capture conditions."
            ),
            advisory={
                "kind": "uncertainty_statement",
                "text": "Insufficient or conflicting signal; no classification issued.",
                "disclaimer": "FaunaTalk is a caretaking aid, not a veterinary diagnostic tool.",
            },
        )

    # Heuristic composite pending trained models.
    composite = 0.5 * scores.audio + 0.3 * scores.posture + 0.2 * scores.baseline_deviation
    triage = Triage.NORMAL if composite < 0.4 else Triage.NEEDS_ATTENTION
    return TriageResult(
        profile_id=profile_id,
        species=species,
        triage=triage,
        confidence=min(composite, 1.0),
        ethological_states=ethological_states or [],
        notes=notes or [],
        heuristic=heuristic,
        advisory={
            "kind": "routine" if triage is Triage.NORMAL else "care_protocol",
            "text": (
                "Within individual baseline."
                if triage is Triage.NORMAL
                else "Behavioral deviation detected; check food, water, temperature, and stressors."
            ),
            "disclaimer": "FaunaTalk is a caretaking aid, not a veterinary diagnostic tool.",
        },
    )
