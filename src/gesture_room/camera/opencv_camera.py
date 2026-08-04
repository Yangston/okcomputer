from __future__ import annotations

import time
from typing import Any

from gesture_room.camera.base import Frame
from gesture_room.clock import Clock, MonotonicClock
from gesture_room.errors import CameraError
from gesture_room.models import FrameMetadata
from gesture_room.utilities.rate import RateMeter


class OpenCVCamera:
    def __init__(
        self,
        index: int = 0,
        width: int = 1280,
        height: int = 720,
        fps: float = 30,
        mirror: bool = True,
        clock: Clock | None = None,
    ) -> None:
        self.index, self.width, self.height, self.fps, self.mirror = (
            index,
            width,
            height,
            fps,
            mirror,
        )
        self.clock = clock or MonotonicClock()
        self.capture: Any | None = None
        self.frame_id = 0
        self.rate = RateMeter()

    def open(self) -> None:
        import cv2

        self.capture = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.capture.set(cv2.CAP_PROP_FPS, self.fps)
        if not self.capture.isOpened():
            self.capture.release()
            self.capture = None
            raise CameraError(f"could not open camera index {self.index}")

    def read(self) -> Frame | None:
        import cv2

        if self.capture is None:
            raise CameraError("camera is not open")
        ok, image = self.capture.read()
        if not ok:
            time.sleep(0.02)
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

    def __enter__(self) -> OpenCVCamera:
        self.open()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
