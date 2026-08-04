from __future__ import annotations

from dataclasses import dataclass

from gesture_room.models import Gesture, GestureObservation, HandObservation
from gesture_room.perception.landmarks import (
    INDEX_DIP,
    INDEX_MCP,
    INDEX_PIP,
    INDEX_TIP,
    MIDDLE_DIP,
    MIDDLE_MCP,
    MIDDLE_PIP,
    MIDDLE_TIP,
    PINKY_DIP,
    PINKY_MCP,
    PINKY_PIP,
    PINKY_TIP,
    RING_DIP,
    RING_MCP,
    RING_PIP,
    RING_TIP,
    THUMB_TIP,
    distance,
)


@dataclass(frozen=True)
class ClassifierThresholds:
    minimum_confidence: float = 0.72
    extension_ratio: float = 1.12
    curl_ratio: float = 0.95
    pinch_ratio: float = 0.38


class GestureClassifier:
    """Transparent geometric classifier; scores are heuristic, not probabilities."""

    fingers = (
        (INDEX_MCP, INDEX_PIP, INDEX_DIP, INDEX_TIP),
        (MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP),
        (RING_MCP, RING_PIP, RING_DIP, RING_TIP),
        (PINKY_MCP, PINKY_PIP, PINKY_DIP, PINKY_TIP),
    )

    def __init__(self, thresholds: ClassifierThresholds | None = None) -> None:
        self.thresholds = thresholds or ClassifierThresholds()

    def classify(self, hand: HandObservation) -> GestureObservation:
        scale = max(hand.palm_scale, 1e-6)
        extended = 0
        curled = 0
        ratios: list[float] = []
        for mcp, pip, _dip, tip in self.fingers:
            straight = distance(hand.landmarks, mcp, tip) / max(
                distance(hand.landmarks, mcp, pip), 1e-6
            )
            ratios.append(straight)
            if (
                straight >= self.thresholds.extension_ratio
                and hand.landmarks[tip].y < hand.landmarks[pip].y
            ):
                extended += 1
            if (
                straight <= self.thresholds.curl_ratio
                or hand.landmarks[tip].y > hand.landmarks[pip].y
            ):
                curled += 1
        pinch_distance = distance(hand.landmarks, THUMB_TIP, INDEX_TIP) / scale
        if pinch_distance <= self.thresholds.pinch_ratio:
            gesture, score = (
                Gesture.PINCH,
                min(1.0, 1.0 - pinch_distance / self.thresholds.pinch_ratio * 0.25),
            )
        elif extended == 4:
            gesture, score = Gesture.OPEN_PALM, min(1.0, 0.72 + 0.07 * extended)
        elif curled >= 4:
            gesture, score = Gesture.FIST, min(1.0, 0.70 + 0.075 * curled)
        elif extended == 1 and curled >= 2:
            gesture, score = Gesture.NEUTRAL, 0.82
        else:
            gesture, score = Gesture.NEUTRAL, 0.55 + 0.04 * max(extended, curled)
        if (
            min(point.visibility for point in hand.landmarks.points) < 0.4
            or hand.palm_scale < 0.015
        ):
            gesture, score = Gesture.UNKNOWN, min(score, 0.4)
        if score < self.thresholds.minimum_confidence and gesture not in {
            Gesture.NEUTRAL,
            Gesture.UNKNOWN,
        }:
            gesture = Gesture.UNKNOWN
        return GestureObservation(
            frame_id=hand.frame_id,
            timestamp=hand.timestamp,
            gesture=gesture,
            confidence=score,
            diagnostics={
                "extended_fingers": float(extended),
                "curled_fingers": float(curled),
                "pinch_ratio": pinch_distance,
                "mean_extension_ratio": sum(ratios) / len(ratios),
            },
        )
