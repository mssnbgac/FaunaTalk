"""Individual baseline and longitudinal deviation tracking.

Maintains a rolling history of triage labels and confidences per animal and
computes deviation of the current evidence against the individual baseline,
which feeds the fusion stage as a modality score.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass


@dataclass
class BaselineTracker:
    profile_id: str
    history: deque[tuple[str, float]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.history is None:
            self.history = deque(maxlen=500)

    def record(self, triage: str, confidence: float) -> None:
        self.history.append((triage, confidence))

    def deviation(self, current_triage: str, current_confidence: float) -> float:
        """Deviation in [0, 1] against the recent baseline.

        Empty history means no baseline: deviation is 0.5 (neutral unknown),
        which keeps the fusion stage from over-trusting a cold start.
        """
        if not self.history:
            return 0.5
        recent = list(self.history)[-100:]
        normal_ratio = sum(1 for t, _ in recent if t == "normal") / len(recent)
        recent_conf = sum(c for _, c in recent) / len(recent)
        if current_triage == "normal":
            return max(0.0, 1.0 - normal_ratio) * 0.5
        deviation = (1.0 - normal_ratio) * 0.5 + abs(current_confidence - recent_conf) * 0.5
        return min(deviation, 1.0)
