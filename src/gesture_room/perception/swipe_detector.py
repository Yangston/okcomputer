from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from gesture_room.models import Gesture


@dataclass(frozen=True)
class SwipeResult:
    gesture: Gesture
    displacement_x: float = 0.0
    displacement_y: float = 0.0
    velocity: float = 0.0
    history_age: float = 0.0


class SwipeDetector:
    def __init__(
        self,
        history_seconds: float = 0.35,
        minimum_displacement: float = 0.16,
        minimum_velocity: float = 0.65,
        maximum_vertical: float = 0.12,
        refractory_seconds: float = 0.6,
    ) -> None:
        self.history_seconds = history_seconds
        self.minimum_displacement = minimum_displacement
        self.minimum_velocity = minimum_velocity
        self.maximum_vertical = maximum_vertical
        self.refractory_seconds = refractory_seconds
        self.history: deque[tuple[float, float, float]] = deque()
        self.last_swipe = float("-inf")

    def reset(self) -> None:
        self.history.clear()

    def update(self, timestamp: float, center: tuple[float, float] | None) -> SwipeResult:
        if center is None:
            self.reset()
            return SwipeResult(Gesture.NEUTRAL)
        self.history.append((timestamp, center[0], center[1]))
        while self.history and timestamp - self.history[0][0] > self.history_seconds:
            self.history.popleft()
        if len(self.history) < 2 or timestamp - self.last_swipe < self.refractory_seconds:
            return SwipeResult(Gesture.NEUTRAL)
        start, end = self.history[0], self.history[-1]
        age = end[0] - start[0]
        dx, dy = end[1] - start[1], end[2] - start[2]
        velocity = abs(dx) / age if age > 0 else 0.0
        gesture = Gesture.NEUTRAL
        if (
            abs(dx) >= self.minimum_displacement
            and velocity >= self.minimum_velocity
            and abs(dy) <= self.maximum_vertical
        ):
            gesture = Gesture.SWIPE_RIGHT if dx > 0 else Gesture.SWIPE_LEFT
            self.last_swipe = timestamp
            self.reset()
        return SwipeResult(gesture, dx, dy, velocity, age)
