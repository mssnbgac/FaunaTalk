"""FaunaTalk web demo — run with:  py -3 web/main.py

Serves a browser UI at http://127.0.0.1:8000: classify simulated evidence,
or upload an audio/video clip of the animal for acoustic analysis.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fastapi import FastAPI, File, Form, UploadFile  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from faunatalk.reasoning.audio_analysis import analyze_clip  # noqa: E402
from faunatalk.reasoning.envelope import build_envelope  # noqa: E402
from faunatalk.reasoning.triage import ModalityScores, classify  # noqa: E402
from faunatalk.safety.red_flags import RedFlag  # noqa: E402

app = FastAPI(title="FaunaTalk", version="0.1.0")

WEB_DIR = Path(__file__).parent
UPLOAD_DIR = Path(tempfile.gettempdir()) / "faunatalk_uploads"
MAX_UPLOAD_BYTES = 50 * 1024 * 1024


class TriageRequest(BaseModel):
    profile_id: str = "rex-01"
    species: str = "canine"
    audio: float = Field(0.2, ge=0, le=1, description="audio modality score")
    posture: float = Field(0.2, ge=0, le=1, description="posture modality score")
    baseline_deviation: float = Field(0.2, ge=0, le=1, description="deviation from individual baseline")
    congruence: float = Field(0.8, ge=0, le=1, description="cross-modal congruence")
    red_flags: list[str] = Field(default_factory=list)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/red-flags")
def red_flag_list() -> list[dict]:
    return [{"id": f.value, "label": f.value.replace("_", " ")} for f in RedFlag]


@app.post("/api/triage")
def triage(req: TriageRequest) -> dict:
    flags = []
    for name in req.red_flags:
        try:
            flags.append(RedFlag(name))
        except ValueError:
            pass  # unknown flag names are ignored, never guessed
    res = classify(
        req.profile_id,
        req.species,
        ModalityScores(audio=req.audio, posture=req.posture,
                       baseline_deviation=req.baseline_deviation),
        congruence=req.congruence,
        red_flags=flags,
    )
    return build_envelope(res)


@app.post("/api/analyze")
async def analyze(
    file: UploadFile = File(...),
    species: str = Form("canine"),
    profile_id: str = Form("unknown"),
) -> dict:
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        return {"error": "file too large: 50 MB limit"}
    if not data:
        return {"error": "empty upload"}

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "clip.bin").suffix.lower()
    dest = Path(tempfile.gettempdir()) / f"faunatalk_uploads/upload_{next(_counter)}{suffix}"
    dest.write_bytes(data)
    try:
        envelope = analyze_clip(dest, species, profile_id or "unknown")
    except Exception as e:  # never leak a stack trace to the browser
        return {"error": f"analysis failed: {e}"}
    finally:
        dest.unlink(missing_ok=True)

    envelope.setdefault("features", {})
    envelope["uploaded_filename"] = file.filename
    return envelope


def _counter_gen():
    n = 0
    while True:
        n += 1
        yield n


_counter = _counter_gen()


if __name__ == "__main__":
    import uvicorn

    print("FaunaTalk running at http://127.0.0.1:8000  (Ctrl+C to stop)")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
