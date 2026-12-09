"""Output envelope construction.

Encodes the constraints declared in schemas/output.schema.json as code, so
the guardrails hold even without a schema validator at runtime (edge-first).
"""

from __future__ import annotations

from faunatalk.reasoning.triage import Triage, TriageResult

DISCLAIMER = "FaunaTalk is a caretaking aid, not a veterinary diagnostic tool."


def build_envelope(res: TriageResult) -> dict:
    # Layer-2 states are suppressed under emergency and ambiguity — the
    # guardrail design: no fine-grained storytelling when safety is the point.
    if res.triage is Triage.EMERGENCY:
        assert res.red_flags, "emergency requires red flags"
        assert res.advisory and res.advisory["kind"] == "veterinary_escalation"
        ethological_states: list = []
    elif res.triage is Triage.AMBIGUOUS:
        assert res.uncertainty_note, "ambiguous requires an uncertainty note"
        assert res.advisory and res.advisory["kind"] == "uncertainty_statement"
        ethological_states = []
    else:
        ethological_states = res.ethological_states

    envelope: dict = {
        "ts": res.ts,
        "profile_id": res.profile_id,
        "species": res.species,
        "triage": res.triage.value,
        "confidence": round(res.confidence, 3),
        "heuristic_model": res.heuristic,
        "advisory": {
            "kind": res.advisory["kind"],
            "text": res.advisory["text"],
            "disclaimer": DISCLAIMER,
        },
        "edge_only": True,
    }
    if res.notes:
        envelope["analysis_notes"] = res.notes
    if res.uncertainty_note:
        envelope["uncertainty_note"] = res.uncertainty_note
    if res.red_flags:
        envelope["red_flags_detected"] = res.red_flags
    if ethological_states:
        envelope["ethological_states"] = ethological_states
    return envelope
