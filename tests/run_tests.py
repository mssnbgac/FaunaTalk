"""Pytest-free test runner for environments without pip access."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from faunatalk.reasoning.triage import CONGRUENCE_THRESHOLD, ModalityScores, Triage, classify  # noqa: E402
from faunatalk.safety.red_flags import RedFlag  # noqa: E402


def scores(a=0.2, p=0.2, b=0.2):
    return ModalityScores(audio=a, posture=p, baseline_deviation=b)


def test_red_flags_lock_emergency():
    res = classify("rex-01", "canine", scores(), congruence=0.9,
                   red_flags=[RedFlag.LABORED_RESPIRATION])
    assert res.triage is Triage.EMERGENCY, res.triage
    assert res.advisory["kind"] == "veterinary_escalation"
    assert "labored_respiration" in res.red_flags


def test_low_congruence_forces_ambiguity():
    res = classify("rex-01", "canine", scores(), congruence=CONGRUENCE_THRESHOLD - 0.01)
    assert res.triage is Triage.AMBIGUOUS
    assert res.uncertainty_note is not None
    assert res.advisory["kind"] == "uncertainty_statement"


def test_high_congruence_no_flags():
    res = classify("rex-01", "canine", scores(), congruence=0.9)
    assert res.triage in (Triage.NORMAL, Triage.NEEDS_ATTENTION)
    assert res.red_flags == []


def test_red_flag_overrides_ambiguity():
    res = classify("rex-01", "canine", scores(), congruence=0.1,
                   red_flags=[RedFlag.SEVERE_LETHARGY])
    assert res.triage is Triage.EMERGENCY


def test_baseline_tracker():
    from faunatalk.memory.baseline import BaselineTracker
    t = BaselineTracker(profile_id="rex-01")
    assert t.deviation("normal", 0.8) == 0.5  # cold start neutral
    for _ in range(50):
        t.record("normal", 0.8)
    assert t.deviation("normal", 0.8) < 0.2
    # deviation driven by confidence gap: |0.95-0.8|*0.5 = 0.075
    assert t.deviation("needs_attention", 0.95) > 0.05
    # abnormal triage against an all-normal baseline adds the (1 - ratio) term
    assert t.deviation("needs_attention", 0.95) >= 0.075


def test_audio_gate():
    from faunatalk.ingestion.audio_gate import AudioMeta, check_audio
    ok, why = check_audio(AudioMeta("canine", 48000, 5.0, False))
    assert ok, why
    ok, why = check_audio(AudioMeta("canine", 48000, -1.0, False))
    assert not ok and "floor" in why
    ok, why = check_audio(AudioMeta("avian_gallus", 16000, -4.0, False))
    assert ok, why
    ok, why = check_audio(AudioMeta("unknown", 48000, 5.0, False))
    assert not ok and "species" in why


def test_species_isolation():
    import importlib
    canine = importlib.import_module("faunatalk.profiles.species.canine.config")
    avian = importlib.import_module("faunatalk.profiles.species.avian_gallus.config")
    assert "alarm_predator_response" in avian.ETHOLOGICAL_STATES
    assert "alarm_predator_response" not in canine.ETHOLOGICAL_STATES
    assert "playful_attention_seeking" in canine.ETHOLOGICAL_STATES
    assert "playful_attention_seeking" not in avian.ETHOLOGICAL_STATES


def test_envelope_constraints():
    from faunatalk.reasoning.envelope import build_envelope
    from faunatalk.reasoning.triage import ModalityScores, classify
    from faunatalk.safety.red_flags import RedFlag

    em = classify("rex-01", "canine", ModalityScores(0.2, 0.2, 0.2), congruence=0.9,
                  red_flags=[RedFlag.FEED_WATER_REFUSAL])
    env = build_envelope(em)
    assert env["triage"] == "emergency"
    assert env["advisory"]["kind"] == "veterinary_escalation"
    assert "feed_water_refusal" in env["red_flags_detected"]
    assert "ethological_states" not in env  # suppressed in emergency
    assert env["advisory"]["disclaimer"].startswith("FaunaTalk is a caretaking aid")

    amb = classify("rex-01", "canine", ModalityScores(0.2, 0.2, 0.2), congruence=0.3)
    env = build_envelope(amb)
    assert env["triage"] == "ambiguous"
    assert "uncertainty_note" in env
    assert env["advisory"]["kind"] == "uncertainty_statement"
    assert env["edge_only"] is True


def test_manifest_license_and_split_gates():
    from faunatalk.ingestion.manifest import ClipEntry, validate_splits

    good = ClipEntry(
        clip_id="c-001", species="canine", animal_id="rex-01", checksum="aa11",
        triage="normal", annotator_id="ann-1", split="train", license_ref="L1",
    )
    assert good.validate() == []

    no_license = ClipEntry(
        clip_id="c-002", species="canine", animal_id="rex-01", checksum="aa22",
        triage="normal", annotator_id="ann-1", split="val", license_ref="",
    )
    assert any("license_ref" in e for e in no_license.validate())

    emergency_no_justification = ClipEntry(
        clip_id="c-003", species="canine", animal_id="rex-01", checksum="aa33",
        triage="emergency", annotator_id="ann-1", split="train", license_ref="L1",
    )
    assert any("justification" in e for e in emergency_no_justification.validate())

    leak = [good, ClipEntry(
        clip_id="c-004", species="canine", animal_id="rex-01", checksum="aa44",
        triage="normal", annotator_id="ann-1", split="test", license_ref="L1",
    )]
    errors = validate_splits(leak)
    assert any("rex-01" in e for e in errors)

    disjoint = [good, ClipEntry(
        clip_id="c-005", species="canine", animal_id="bella-02", checksum="aa55",
        triage="normal", annotator_id="ann-1", split="test", license_ref="L1",
    )]
    assert validate_splits(disjoint) == []


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as e:
                failures += 1
                print(f"FAIL {name}: {e}")
            except Exception as e:
                failures += 1
                print(f"ERROR {name}: {e}")
    print("FAILED" if failures else "ALL PASSED")
    sys.exit(1 if failures else 0)
