# Phase 1 — Dataset Curation Plan

Goal: assemble license-verified, labeled, multi-condition audio (and, where
available, video) corpora for the canine MVP and the poultry farm track,
sufficient to train a first triage classifier (`normal / needs_attention /
emergency`).

## 1. Canine track (primary MVP)

### 1.1 Target composition

| Slice | Minimum target | Notes |
|---|---|---|
| Bark classes (alert/territorial, play, distress/whine, separation) | ≥ 3,000 labeled clips | ≥ 6 breeds across morphology buckets |
| Whine / whimper / howl | ≥ 1,500 clips | |
| Non-vocal environmental negatives (traffic, TV, human speech) | ≥ 2,000 clips | Hard-negative training for the detector |
| Pain/distress vocalizations | ≥ 500 clips | Scarce; augment via vet-partnered collection |
| Video: posture/keypoint clips (tail, stance, gait) | ≥ 1,500 clips | Any resolution ≥ 480p, 25 fps min |

Breed morphology buckets for normalization: brachycephalic, mesaticephalic,
dolichocephalic. Each model checkpoint must report per-bucket metrics, not just
aggregate.

### 1.2 Candidate sources (verify license before use)

- Public research corpora (e.g., bark-classification sets on Kaggle/zenodo,
  ChicksOnSet is poultry — not canine). Many are research-only; record
  license + permitted use per file in `data/curated/LICENSES.md`.
- Self-collection: owner-contributed clips via a consent-driven collection
  app (Phase 4 precursor); each clip signed with a collection consent token.
- Veterinary clinic partnerships for pain/distress audio — ethically
  reviewed, owner-consented, anonymized.

### 1.3 Capture specification

- Audio: 48 kHz, 16-bit mono minimum (headroom for feline/ultrasonic-adjacent
  content later), WAV or FLAC. No lossy-only originals into `raw/`.
- Video: ≥ 480p, ≥ 25 fps, ≥ 20 s per clip where possible.
- Metadata (mandatory per clip): species, breed, morphology bucket, age band,
  sex/neuter status where known, indoor/outdoor, approximate SNR band, device,
  consent/license reference.

## 2. Poultry track (farm pilot)

### 2.1 Target composition

| Slice | Minimum target | Notes |
|---|---|---|
| Contentment calls (food calls, gentle clucks) | ≥ 2,000 clips | Barn conditions |
| Distress / alarm / fear calls | ≥ 1,500 clips | Includes heat-stress panting context |
| Environmental negatives (fans, machinery, human barn noise) | ≥ 2,000 clips | Recorded in target barns |
| Continuous flock audio | ≥ 100 hours | For circadian baseline modeling |

### 2.2 Capture specification

- Overhead or feed-line mounted mics, 16–48 kHz; array geometry recorded.
- Pair every audio session with ambient register: temperature, humidity, THI,
  lighting state, feed/water event log.

## 3. Curation pipeline (gate order)

1. **Ingest** → `data/raw/<species>/`, checksummed, immutable.
2. **License gate** → source, license text, permitted use recorded in
   `data/curated/LICENSES.md`. No license ⇒ methodology-only, never training.
3. **Dedup & split** → perceptual-hash dedup (audio fingerprinting), 
   speaker/animal-disjoint train/val/test splits (no animal appears in two splits).
4. **Label** → triage labels for MVP; disagreement resolved by senior annotator;
   track per-clip annotator ID.
5. **Quality gate** → SNR floor (reject < -5 dB for poultry track, < 0 dB for
   canine unless labeled as hard), clipping check, duration normalization.
6. **Register** → every curated clip listed in a manifest with checksum, label,
   license ref, split assignment.

## 4. Annotation protocol

- Triage labels: `normal`, `needs_attention`, `emergency` — plus
  `ambiguous` (excluded from training, retained for calibration analysis).
- Inter-annotator agreement gate: Krippendorff's alpha ≥ 0.6 on a 10% overlap
  sample before a batch is accepted.
- Every `emergency` label requires a recorded justification field.

## 5. Exit criteria for Phase 1

- [ ] Canine audio triage dataset: ≥ 5,000 curated clips, license-clean.
- [ ] Poultry corpus: ≥ 5,500 clips + 100 h flock audio.
- [ ] Manifests generated and schema-validated.
- [ ] First triage-classifier baseline trained (canine, audio-only) and
      reported with per-morphology-bucket metrics.
- [ ] Legal review sign-off on positioning language.

## 6. Risks

| Risk | Mitigation |
|---|---|
| Research-only licenses on public corpora | License gate before ingestion into training pool; prioritize self-collection |
| Pain/distress data scarcity | Vet-clinic partnerships; synthetic augmentation as secondary only |
| Barn SNR < -5 dB | Robust call-class models + denoising front-end; benchmark with farm-noise augmentation |
| Annotation disagreement | Triage scheme; alpha gate; `ambiguous` bucket |
| Data leakage via same-animal splits | Animal-disjoint splits enforced in manifest |
