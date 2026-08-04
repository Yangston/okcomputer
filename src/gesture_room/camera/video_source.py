from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from gesture_room.camera.base import Frame
from gesture_room.clock import Clock, MonotonicClock
from gesture_room.errors import CameraError
from gesture_room.models import FrameMetadata
from gesture_room.utilities.rate import RateMeter


class VideoSource:
    def __init__(self, path: Path, mirror: bool = False, clock: Clock | None = None) -> None:
        self.path, self.mirror = path, mirror
        self.clock = clock or MonotonicClock()
        self.capture: Any | None = None
        self.frame_id = 0
        self.rate = RateMeter()

    def open(self) -> None:
        import cv2

        self.capture = cv2.VideoCapture(str(self.path))
        if not self.capture.isOpened():
            self.capture.release()
            self.capture = None
            raise CameraError(f"could not open video: {self.path}")

    def read(self) -> Frame | None:
        import cv2

        if self.capture is None:
            raise CameraError("video source is not open")
        ok, image = self.capture.read()
        if not ok:
            return None
        if self.mirror:
            image = cv2.flip(image, 1)
        now = self.clock.now()
        self.frame_id += 1
        height, width = image.shape[:2]
        return Frame(image, FrameMetadata(self.frame_id, now, width, height, self.rate.update(now)))

    def close(self) -> None:
        if self.capture is not None:
            self.capture.release()
            self.capture = None
        time.sleep(0)

    def __enter__(self) -> VideoSource:
        self.open()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
