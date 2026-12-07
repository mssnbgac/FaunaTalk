"""Browser-UI smoke test: exercises / and /api/triage including guardrail locks."""
import json
import urllib.request

BASE = "http://127.0.0.1:8000"


def post(path, payload):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return json.loads(urllib.request.urlopen(req).read().decode())


# UI page served
html = urllib.request.urlopen(BASE + "/").read().decode()
assert "Triage Console" in html, "index page missing"
print("PASS index page served")

# Normal case
env = post("/api/triage", {
    "profile_id": "rex-01", "species": "canine",
    "audio": 0.2, "posture": 0.2, "baseline_deviation": 0.2,
    "congruence": 0.9, "red_flags": [],
})
assert env["triage"] in ("normal", "needs_attention")
print("PASS normal triage:", env["triage"], env["advisory"]["kind"])

# Ambiguity lock
env = post("/api/triage", {
    "profile_id": "rex-01", "species": "canine",
    "audio": 0.5, "posture": 0.2, "baseline_deviation": 0.1,
    "congruence": 0.3, "red_flags": [],
})
assert env["triage"] == "ambiguous" and env["uncertainty_note"]
print("PASS ambiguity lock:", env["advisory"]["kind"])

# Emergency lock
env = post("/api/triage", {
    "profile_id": "rex-01", "species": "canine",
    "audio": 0.5, "posture": 0.5, "baseline_deviation": 0.5,
    "congruence": 0.2, "red_flags": ["labored_respiration"],
})
assert env["triage"] == "emergency"
assert env["advisory"]["kind"] == "veterinary_escalation"
assert "labored_respiration" in env["red_flags_detected"]
print("PASS emergency lock:", env["advisory"]["text"])

print("API SMOKE: ALL PASSED")
