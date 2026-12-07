# FaunaTalk

Multimodal AI agent for domestic animal communication and behavioral interpretation.
Lead: Muhammad Auwal Murtala — M.Taheer003 Computer Tech and Solutions Ltd.

FaunaTalk synthesizes bioacoustic events, kinetic postures, and ambient
environmental data into calibrated, actionable guidance for caretakers. It does
not provide veterinary diagnoses or anthropomorphic "translations."

## Core guardrails (non-negotiable)

1. **Species isolation.** All inference models, feature extractors, and label
   vocabularies are isolated per species. No cross-species feature sharing at
   the inference layer.
2. **Confidence transparency.** Ambiguous sensor data yields explicitly
   uncertain output, never a best-guess label presented as fact.
3. **Clinical red-flag escalation.** Indicators of labored respiration, severe
   lethargy, non-weight-bearing lameness, or prolonged feed/water refusal lock
   the primary output to a veterinary-escalation advisory.
4. **Offline-first.** Edge-quantized models handle primary monitoring and
   emergency alerts without cloud dependency.

## Repository layout

```
docs/
  journal.md              # Engineering & research log
  phase1-dataset-plan.md  # Dataset curation & licensing plan
  taxonomy.md             # Multi-species behavioral taxonomy (v0)
src/
  ingestion/              # Audio/video capture, preprocessing, SNR floors
  profiles/                # Per-species model & feature isolation
    species/canine/
    species/feline/
    species/avian/        # poultry (Gallus gallus domesticus)
  memory/                 # Baseline & longitudinal deviation tracking
  reasoning/               # Fusion, classification, confidence scoring
  safety/                 # Red-flag engine, escalation matrix
  edge/                   # Quantization, on-device deployment
schemas/                  # JSON schemas (profile, session, output envelope)
data/
  raw/                    # Unprocessed captures (gitignored)
  curated/                # Labeled, deduplicated, license-verified
tests/
```

## Status

Phase 1 (scope & dataset curation) in progress. See `docs/journal.md`.

**Not a medical device.** FaunaTalk is a caretaking aid, not a veterinary
diagnostic tool. Escalation advisories direct users to professional care.
