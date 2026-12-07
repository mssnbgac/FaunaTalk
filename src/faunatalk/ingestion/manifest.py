"""Curated-data manifest: the license and split-integrity gate.

Every clip that enters data/curated must pass build_manifest_entry, and the
manifest as a whole must pass validate_splits: no animal may appear in more
than one train/val/test split.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path

VALID_TRIAGE = {"normal", "needs_attention", "emergency", "ambiguous"}
VALID_SPLITS = {"train", "val", "test", "holdout"}


@dataclass
class ClipEntry:
    clip_id: str
    species: str
    animal_id: str
    checksum: str
    triage: str
    annotator_id: str
    split: str
    license_ref: str  # must exist in data/curated/LICENSES.md
    source: str = ""
    snr_db: float = 0.0
    morphology_bucket: str = "n/a"
    justification: str = ""  # mandatory for emergency labels

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.clip_id or not self.animal_id:
            errors.append("clip_id and animal_id are required")
        if not self.checksum:
            errors.append("checksum is required")
        if self.triage not in VALID_TRIAGE:
            errors.append(f"invalid triage label: {self.triage}")
        if self.split not in VALID_SPLITS:
            errors.append(f"invalid split: {self.split}")
        if not self.license_ref:
            errors.append("license_ref missing: clip cannot enter training pool")
        if not self.annotator_id:
            errors.append("annotator_id missing")
        if self.triage == "emergency" and not self.justification:
            errors.append("emergency label requires a justification")
        return errors


def validate_splits(entries: list[ClipEntry]) -> list[str]:
    """Animal-disjoint splits: an animal appearing in two splits is leakage."""
    errors: list[str] = []
    animal_splits: dict[str, set[str]] = {}
    for e in entries:
        animal_splits.setdefault(e.animal_id, set()).add(e.split)
    for animal, splits in animal_splits.items():
        if len(splits) > 1:
            errors.append(
                f"animal {animal} appears in multiple splits: {sorted(splits)}"
            )
    return errors


def write_manifest(entries: list[ClipEntry], path: Path) -> None:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": 1, "clips": [asdict(e) for e in entries]}
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
