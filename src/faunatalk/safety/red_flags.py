"""Clinical red-flag engine.

Any detection below forcibly locks the output triage to EMERGENCY and the
advisory kind to veterinary_escalation, bypassing standard heuristics.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class RedFlag(str, Enum):
    LABORED_RESPIRATION = "labored_respiration"
    SEVERE_LETHARGY = "severe_lethargy"
    NON_WEIGHT_BEARING_LAMENESS = "non_weight_bearing_lameness"
    FEED_WATER_REFUSAL = "feed_water_refusal"
    ACUTE_DISTRESS_VOCALIZATION = "acute_distress_vocalization"


DISCLAIMER = "FaunaTalk is a caretaking aid, not a veterinary diagnostic tool."


@dataclass(frozen=True)
class Advisory:
    kind: str
    text: str
    disclaimer: str = DISCLAIMER


def emergency_advisory(flags: list[RedFlag]) -> Advisory:
    listed = ", ".join(f.value for f in flags)
    return Advisory(
        kind="veterinary_escalation",
        text=(
            f"Urgent indicators detected ({listed}). Please contact a "
            "veterinarian promptly; do not wait for further monitoring."
        ),
    )


def apply_red_flags(detections: set[RedFlag]) -> list[RedFlag] | None:
    """Return non-empty flag list when red flags are present, else None."""
    ordered = [f for f in RedFlag if f in detections]
    return ordered or None
