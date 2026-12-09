"""Live /api/analyze upload test: synthesizes clips and POSTs them as multipart."""
from __future__ import annotations

import json
import sys
import tempfile
import urllib.request
import uuid
from pathlib import Path

import numpy as np
import soundfile as sf

BASE = "http://127.0.0.1:8000"
SR = 16_000


def whine() -> np.ndarray:
    t = np.arange(int(SR * 6)) / SR
    vib = 1 + 0.06 * np.sin(2 * np.pi * 1.5 * t)
    return 0.05 * np.sin(2 * np.pi * 700 * vib * t)


def distress() -> np.ndarray:
    t = np.arange(int(SR * 8)) / SR
    return 0.3 * np.sin(2 * np.pi * 1000 * t)


def upload(x: np.ndarray, species: str, name: str) -> dict:
    wav = Path(tempfile.gettempdir()) / f"ft_up_{name}.wav"
    sf.write(str(wav), x.astype(np.float32), SR)
    boundary = uuid.uuid4().hex
    body = b""
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"species\"\r\n\r\n{species}\r\n").encode()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"profile_id\"\r\n\r\nupload-test\r\n").encode()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}.wav\"\r\n"
             f"Content-Type: audio/wav\r\n\r\n").encode()
    body += wav.read_bytes() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        BASE + "/api/analyze", data=body, method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    return json.loads(urllib.request.urlopen(req, timeout=60).read().decode())


env = upload(whine(), "canine", "whine")
labels = [s["label"] for s in env.get("ethological_states", [])]
assert env["triage"] == "needs_attention", env["triage"]
assert "hungry_resource_seeking_restless" in labels, labels
print("PASS upload whine ->", env["triage"], labels)

env = upload(distress(), "canine", "distress")
assert env["triage"] == "emergency", env
assert "acute_distress_vocalization" in env["red_flags_detected"]
print("PASS upload distress -> emergency via multipart upload")

print("UPLOAD SMOKE: ALL PASSED")
