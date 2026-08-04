from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from gesture_room.camera.base import Frame
from gesture_room.clock import Clock, FakeClock
from gesture_room.models import FrameMetadata, Gesture


@dataclass(frozen=True)
class SyntheticObservation:
    timestamp: float
    gesture: Gesture
    target: str | None = None
    confidence: float = 0.95


DEFAULT_SCRIPT = (
    SyntheticObservation(0.0, Gesture.NEUTRAL),
    SyntheticObservation(0.1, Gesture.OPEN_PALM),
    SyntheticObservation(1.0, Gesture.OPEN_PALM),
    SyntheticObservation(1.1, Gesture.NEUTRAL),
    SyntheticObservation(1.2, Gesture.NEUTRAL, "lamp"),
    SyntheticObservation(1.3, Gesture.NEUTRAL),
    SyntheticObservation(1.4, Gesture.NEUTRAL),
    SyntheticObservation(1.5, Gesture.NEUTRAL),
    SyntheticObservation(1.6, Gesture.NEUTRAL),
    SyntheticObservation(1.7, Gesture.FIST),
    SyntheticObservation(1.8, Gesture.FIST),
    SyntheticObservation(1.9, Gesture.NEUTRAL),
    SyntheticObservation(3.2, Gesture.NEUTRAL),
)


class SyntheticSource:
    def __init__(
        self, clock: Clock | None = None, script: tuple[SyntheticObservation, ...] = DEFAULT_SCRIPT
    ) -> None:
        self.clock = clock or FakeClock()
        self.script = script
        self.index = 0
        self.is_open = False

    def open(self) -> None:
        self.index = 0
        self.is_open = True

    def next_observation(self) -> SyntheticObservation | None:
        if not self.is_open or self.index >= len(self.script):
            return None
        observation = self.script[self.index]
        self.index += 1
        if isinstance(self.clock, FakeClock):
            self.clock.value = observation.timestamp
        return observation

    def read(self) -> Frame | None:
        observation = self.next_observation()
        if observation is None:
            return None
        image = np.zeros((360, 640, 3), dtype=np.uint8)
        return Frame(image, FrameMetadata(self.index, observation.timestamp, 640, 360, 10.0))

    def close(self) -> None:
        self.is_open = False

    def __enter__(self) -> SyntheticSource:
        self.open()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
