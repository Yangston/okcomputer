from __future__ import annotations

from dataclasses import dataclass

from gesture_room.config import TargetConfig
from gesture_room.models import PointingObservation, SelectedTarget, TargetCandidate
from gesture_room.utilities.geometry import (
    distance_from_ray,
    point_in_polygon,
    polygon_center,
    ray_polygon_intersection,
)


@dataclass(frozen=True)
class SelectionResult:
    candidate: TargetCandidate | None
    selected: SelectedTarget | None
    ambiguous: bool = False
    progress: float = 0.0


class TargetSelector:
    def __init__(
        self,
        targets: dict[str, TargetConfig],
        dwell_seconds: float,
        loss_grace_seconds: float,
        mode: str = "ray",
        ambiguity_margin: float = 0.08,
    ) -> None:
        self.targets = targets
        self.dwell_seconds = dwell_seconds
        self.loss_grace_seconds = loss_grace_seconds
        self.mode = mode
        self.ambiguity_margin = ambiguity_margin
        self.candidate: TargetCandidate | None = None
        self.last_seen: float | None = None

    def reset(self) -> None:
        self.candidate = None
        self.last_seen = None

    def score(self, pointing: PointingObservation) -> list[tuple[str, float]]:
        if not pointing.valid:
            return []
        scored: list[tuple[str, float]] = []
        for name, target in self.targets.items():
            if not target.enabled:
                continue
            if self.mode == "zone":
                if point_in_polygon(pointing.tip, target.polygon):
                    scored.append((name, 1.0))
            else:
                hit = ray_polygon_intersection(pointing.origin, pointing.direction, target.polygon)
                if hit:
                    center_distance = distance_from_ray(
                        pointing.origin, pointing.direction, polygon_center(target.polygon)
                    )
                    scored.append((name, max(0.0, 1.0 - hit[1] * 0.25 - center_distance)))
        return sorted(scored, key=lambda item: item[1], reverse=True)

    def update(self, pointing: PointingObservation) -> SelectionResult:
        scores = self.score(pointing)
        ambiguous = len(scores) > 1 and scores[0][1] - scores[1][1] < self.ambiguity_margin
        if not scores or ambiguous:
            if (
                self.last_seen is None
                or pointing.timestamp - self.last_seen > self.loss_grace_seconds
            ):
                self.reset()
            return SelectionResult(self.candidate, None, ambiguous)
        name, score = scores[0]
        self.last_seen = pointing.timestamp
        if self.candidate is None or self.candidate.target != name:
            self.candidate = TargetCandidate(name, score, pointing.timestamp)
        else:
            self.candidate = TargetCandidate(name, score, self.candidate.since)
        elapsed = pointing.timestamp - self.candidate.since
        progress = min(1.0, elapsed / self.dwell_seconds) if self.dwell_seconds > 0 else 1.0
        selected = SelectedTarget(name, score, pointing.timestamp) if progress >= 1.0 else None
        return SelectionResult(self.candidate, selected, False, progress)
