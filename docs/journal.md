# FaunaTalk — Engineering & Research Log

Multimodal AI Agent for Domestic Animal Communication & Behavioral Interpretation
M.Taheer003 Computer Tech and Solutions Ltd

---

Entry #001 — December 7, 2026

**Focus Area / Sprint Goal:** Project Initialization & Core Architecture Definition.

**Progress & Technical Decisions:**
- Formalized the FaunaTalk system concept, prioritizing grounded behavioral and somatic interpretation over anthropomorphic translation.
- Specified the four-tier blueprint: Multimodal Signal Intake, Context & Baseline Memory, Reasoning & State Classification Engine, Human-Facing Action & Safety Layer.
- Formulated non-negotiable core guardrails: species-level model isolation, clinical red-flag escalation, edge-first model quantization.

**Challenges & Blockers:**
- High cross-breed variability in facial morphology (brachycephalic vs. dolichocephalic canines) complicates generalized pose estimation.
- Acoustic capture in active barns/households suffers severe SNR degradation.

**Next Steps:**
- Select primary target species for the Phase 1 MVP.
- Define data ingestion protocols and baseline acoustic taxonomy.

---

Entry #002 — December 8, 2026

**Focus Area / Sprint Goal:** MVP Species Selection, Data Strategy, and Repository Foundation.

**Progress & Technical Decisions:**

- **MVP species locked: domestic dog (Canis familiaris)** as the Phase 1 primary target, with **poultry (Gallus gallus domesticus)** as the parallel farm-track target for barn pilots. Rationale:
  - Canine: largest body of labeled audio/video datasets (bark corpora, canine pose/keypoint sets), mature ethological literature, largest paying caretaker audience, lowest per-animal data acquisition cost.
  - Poultry: distress vs. contentment vocalizations are well characterized; flock-level monitoring can start with a single overhead microphone array; strong farm-welfare pilot demand.
  - Felines and caprines deferred to Phase 2 wave. Feline affective signaling is subtler (tail, ear, pupil), and public datasets are thinner. Caprine baseline work requires on-farm collection partnerships.
- **Label scheme for MVP: triage-first.** Full multi-label ethological taxonomy (playful / alert / anxious / discomfort / resource-seeking) is retained as the Phase 3 target, but MVP training and evaluation use a three-tier triage output:
  1. `normal` — within individual baseline
  2. `needs_attention` — deviation warranting non-urgent caretaker action
  3. `emergency` — red-flag lock, veterinary escalation
  This sidesteps the inter-rater disagreement problem in fine-grained affect labels while keeping the safety layer intact. Triage labels expand into the full taxonomy once confidence calibration is validated.
- **Repository scaffold established** with strict species isolation at the package level (`src/profiles/species/canine`, `.../avian`), JSON schemas for profile/session/output envelopes, and a curated-vs-raw data split with license verification as a curation gate.
- **Dataset licensing made a blocking curation gate.** No dataset enters `data/curated` without recorded license, source, and permitted-use annotation. Research-only corpora may inform methodology but may not seed commercial training weights.
- **Regulatory/legal review item opened:** positioning language ("behavioral monitoring aid", "not a veterinary diagnostic") to be reviewed before any field trial with external users.

**Challenges & Blockers:**

- Brachycephalic canine facial morphology remains the top CV risk; mitigation for MVP is per-breed-clip normalization (brachy / meso / dolicho buckets) rather than a single unified facial model.
- Barn SNR: poultry-track MVP will rely on call-class models robust to -5 dB SNR plus a denoising front-end; benchmark against farm-noise augmentation, not clean lab audio.
- Inter-rater variability in affect labeling: mitigated by triage scheme (above); full taxonomy deferred until annotator agreement protocols exist (planned Krippendorff's alpha ≥ 0.6 gate).

**Next Steps:**

- Execute `docs/phase1-dataset-plan.md`: assemble and license-verify the canine triage dataset; begin poultry distress/contentment corpus collection.
- Stand up `schemas/` validation and ingestion stubs; define SNR-floor rejection thresholds in `src/ingestion`.
- Target: first triage-classifier baseline (canine audio-only) within the next two sprints.

---

## Reusable Log Entry Template

```
Entry #XXX — [Date]

Focus Area / Sprint Goal: [Sprint objective or milestone focus]

Progress & Technical Decisions:
- [Technical milestone reached or architecture updated]
- [Component implementation, dataset acquisition, or parameter refinement]
- [Reviewer or engineering sign-off]

Challenges & Blockers:
- [Identified perception, hardware, or taxonomic discrepancies]
- [Environmental and acoustic noise constraints]

Next Steps:
- [Immediate milestone tasks for subsequent sprint]
- [Associated benchmark event or target date]
```
