# FaunaTalk Behavioral Taxonomy — v0

Two-layer scheme. Layer 1 (triage) is the MVP training/eval target.
Layer 2 (full ethological states) is the Phase 3 target once confidence
calibration and annotator-agreement protocols are validated.

## Layer 1 — Triage (MVP)

| Label | Definition | Output behavior |
|---|---|---|
| `normal` | Within individual baseline; no cross-modal deviation | Routine guidance only |
| `needs_attention` | Deviation warranting non-urgent caretaker action (feed check, cooling, enrichment) | Context-aware care protocol |
| `emergency` | Red-flag indicators (labored respiration, severe lethargy, non-weight-bearing lameness, prolonged feed/water refusal, acute distress vocalization) | Escalation advisory lock; veterinary contact recommended |
| `ambiguous` | Sensor data insufficient or cross-modal disagreement | Uncertainty statement; no best-guess label |

## Layer 2 — Ethological states (Phase 3, canine vocabulary)

- Playful / attention-seeking
- Alert / territorial / vigilant
- Anxious / fearful / phobic
- Discomfort / acute somatic pain
- Hungry / resource-seeking / restless
- Resting / contentment (baseline anchor)

Each state carries a confidence score derived from cross-modal congruence
(audio + posture + baseline deviation) and is always accompanied by a triage
layer-1 label; layer-2 detail is suppressed whenever triage = `ambiguous`
or `emergency`.

## Species binding

Vocabularies are strictly species-bound. The canine vocabulary above must not
be reused for felines or poultry. Poultry Layer-2 vocabulary (draft):

- Contentment / food-associated calling
- Alarm / predator-response
- Distress / fear
- Heat-stress (panting + reduced call rate)
- Laying/oviposition-associated vocalization

`schemas/` enforces the species field at every output boundary; a missing or
unregistered species fails validation rather than falling back to a default.
