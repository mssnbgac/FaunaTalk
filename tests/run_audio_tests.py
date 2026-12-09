"""Audio pipeline tests: synthetic vocalizations through the full
feature extraction + canine heuristic + triage stack.

Run:  py -3 tests\run_audio_tests.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

SR = 16_000
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

from faunatalk.reasoning.audio_analysis import analyze_clip  # noqa: E402


def _t(dur: float) -> np.ndarray:
    return np.arange(int(SR * dur)) / SR


def whine() -> np.ndarray:
    """6 s, ~700 Hz with vibrato, moderate level."""
    t = _t(6.0)
    vib = 1 + 0.06 * np.sin(2 * np.pi * 1.5 * t)
    x = 0.08 * np.sin(2 * np.pi * 700 * vib * t)
    return (x * np.hanning(len(x)) * 4).clip(-1, 1) * 0.8 + x * 0.5


def bark_bursts() -> np.ndarray:
    """8 short bursts of a 300 Hz rich tone, spaced ~0.7 s."""
    out = np.zeros(int(SR * 6.5))
    t = _t(0.15)
    tone = (np.sin(2 * np.pi * 300 * t)
            + 0.5 * np.sin(2 * np.pi * 600 * t)
            + 0.3 * np.sin(2 * np.pi * 900 * t)) * np.hanning(len(t)) * 0.35
    for i in range(8):
        s = int(i * 0.75 * SR)
        out[s:s + len(tone)] += tone
    return out.clip(-1, 1)


def distress() -> np.ndarray:
    """8 s, loud continuous ~1000 Hz."""
    t = _t(8.0)
    x = 0.3 * np.sin(2 * np.pi * 1000 * t) + 0.05 * np.sin(2 * np.pi * 2000 * t)
    return x


def quiet_room() -> np.ndarray:
    """5 s of faint room noise."""
    rng = np.random.default_rng(7)
    return 0.001 * rng.standard_normal(int(SR * 5))


def write_wav(x: np.ndarray, name: str) -> Path:
    p = Path(tempfile.gettempdir()) / f"ft_{name}.wav"
    sf.write(str(p), x.astype(np.float32), SR)
    return p


def states_of(env: dict) -> list[str]:
    return [s["label"] for s in env.get("ethological_states", [])]


def test_whine_suggests_hunger_or_attention():
    env = analyze_clip(write_wav(whine(), "whine"), "canine", "rex-01")
    labels = states_of(env)
    assert env["triage"] in ("needs_attention", "ambiguous"), env
    assert "hungry_resource_seeking_restless" in labels, labels
    print("PASS whine ->", env["triage"], labels)


def test_bark_bursts_alert():
    env = analyze_clip(write_wav(bark_bursts(), "barks"), "canine", "rex-01")
    labels = states_of(env)
    assert "alert_territorial_vigilant" in labels, labels
    assert env["triage"] != "emergency", env
    print("PASS bark ->", env["triage"], labels)


def test_loud_sustained_calling_triggers_emergency():
    env = analyze_clip(write_wav(distress(), "distress"), "canine", "rex-01")
    assert env["triage"] == "emergency", env
    assert "acute_distress_vocalization" in env["red_flags_detected"], env
    assert env["advisory"]["kind"] == "veterinary_escalation"
    print("PASS distress -> emergency, red flag set")


def test_quiet_clip_is_not_overinterpreted():
    env = analyze_clip(write_wav(quiet_room(), "quiet"), "canine", "rex-01")
    assert env["triage"] in ("ambiguous", "normal"), env
    print("PASS quiet ->", env["triage"], env.get("analysis_notes"))


def test_unsupported_species_refuses_to_guess():
    env = analyze_clip(write_wav(whine(), "cat"), "feline", "kitty-01")
    assert env["triage"] == "ambiguous", env
    assert "not yet available" in env.get("uncertainty_note", "") or \
           any("not yet available" in n for n in env.get("analysis_notes", [])), env
    print("PASS unsupported species -> ambiguous, no borrowing")


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  ({name}: PASS)")
            except AssertionError as e:
                failures += 1
                print(f"  ({name}: FAIL: {e})")
            except Exception as e:
                failures += 1
                print(f"  ({name}: ERROR: {type(e).__name__}: {e})")
    print("AUDIO TESTS: FAILED" if failures else "AUDIO TESTS: ALL PASSED")
    sys.exit(1 if failures else 0)
