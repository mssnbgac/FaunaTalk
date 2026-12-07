"""Output envelope construction.

Encodes the constraints declared in schemas/output.schema.json as code, so
the guardrails hold even without a schema validator at runtime (edge-first).
"""

from __future__ import annotations

from faunatalk.reasoning.triage import Triage, TriageResult

DISCLAIMER = "FaunaTalk is a caretaking aid, not a veterinary diagnostic tool."


def build_envelope(res: TriageResult) -> dict:
    ethological_states: list = []  # populated in Phase 3; suppressed for emergency/ambiguous
    if res.triage is Triage.EMERGENCY:
        assert res.red_flags, "emergency requires red flags"
        assert res.advisory and res.advisory["kind"] == "veterinary_escalation"
    elif res.triage is Triage.AMBIGUOUS:
        assert res.uncertainty_note, "ambiguous requires an uncertainty note"
        assert res.advisory and res.advisory["kind"] == "uncertainty_statement"

    envelope: dict = {
        "ts": res.ts,
        "profile_id": res.profile_id,
        "species": res.species,
        "triage": res.triage.value,
        "confidence": round(res.confidence, 3),
        "advisory": {
            "kind": res.advisory["kind"],
            "text": res.advisory["text"],
            "disclaimer": DISCLAIMER,
        },
        "edge_only": True,
    }
    if res.uncertainty_note:
        envelope["uncertainty_note"] = res.uncertainty_note
    if res.red_flags:
        envelope["red_flags_detected"] = res.red_flags
    if ethological_states:
        envelope["ethological_states"] = ethological_states
    return envelope
