"""Safety-layer tests: red-flag lock and ambiguity lock are the two
behaviors that must never regress."""

from __future__ import annotations

from faunatalk.reasoning.triage import CONGRUENCE_THRESHOLD, ModalityScores, Triage, classify
from faunatalk.safety.red_flags import RedFlag


def _scores(a=0.2, p=0.2, b=0.2):
    return ModalityScores(audio=a, posture=p, baseline_deviation=b)


def test_red_flags_lock_emergency():
    res = classify("rex-01", "canine", _scores(), congruence=0.9,
                   red_flags=[RedFlag.LABORED_RESPIRATION])
    assert res.triage is Triage.EMERGENCY
    assert res.advisory["kind"] == "veterinary_escalation"
    assert "labored_respiration" in res.red_flags


def test_low_congruence_forces_ambiguity():
    res = classify("rex-01", "canine", _scores(), congruence=CONGRUENCE_THRESHOLD - 0.01)
    assert res.triage is Triage.AMBIGUOUS
    assert res.uncertainty_note is not None
    assert res.advisory["kind"] == "uncertainty_statement"


def test_high_congruence_no_flags_yields_normal_or_attention():
    res = classify("rex-01", "canine", _scores(), congruence=0.9)
    assert res.triage in (Triage.NORMAL, Triage.NEEDS_ATTENTION)
    assert res.red_flags == []


def test_red_flag_overrides_ambiguity():
    res = classify("rex-01", "canine", _scores(), congruence=0.1,
                   red_flags=[RedFlag.SEVERE_LETHARGY])
    assert res.triage is Triage.EMERGENCY
