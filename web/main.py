"""FaunaTalk web demo — run with:  py -3 web/main.py

Serves a browser UI at http://127.0.0.1:8000 that exercises the triage
engine and safety layer: set evidence values, toggle clinical red flags,
and see the locked output envelope.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fastapi import FastAPI  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from faunatalk.reasoning.envelope import build_envelope  # noqa: E402
from faunatalk.reasoning.triage import ModalityScores, classify  # noqa: E402
from faunatalk.safety.red_flags import RedFlag  # noqa: E402

app = FastAPI(title="FaunaTalk", version="0.1.0")

WEB_DIR = Path(__file__).parent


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


if __name__ == "__main__":
    import uvicorn

    print("FaunaTalk running at http://127.0.0.1:8000  (Ctrl+C to stop)")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
