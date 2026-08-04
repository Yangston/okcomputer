from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from gesture_room.errors import ConfigError
from gesture_room.models import FrameMetadata, HandLandmarks, HandObservation, Landmark
from gesture_room.perception.landmarks import palm_center, palm_scale


class HandTracker(Protocol):
    def process(self, image: Any, metadata: FrameMetadata) -> list[HandObservation]: ...

    def close(self) -> None: ...


class MediaPipeHandTracker:
    """Adapter for the maintained MediaPipe Tasks Hand Landmarker API.

    MediaPipe exposes a handedness classification score but no per-frame landmark
    tracking probability, so that score is used as the documented confidence proxy.
    """

    def __init__(
        self,
        max_hands: int = 2,
        detection_confidence: float = 0.6,
        tracking_confidence: float = 0.6,
        preferred_hand: str = "either",
        model_path: Path = Path("data/models/hand_landmarker.task"),
    ) -> None:
        import mediapipe as mp

        if not model_path.is_file():
            raise ConfigError(
                f"tracking.model_path: model not found at {model_path}; "
                "download it with scripts/download_hand_model.ps1"
            )
        self.preferred_hand = preferred_hand.lower()
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self._landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
        self._last_timestamp_ms = -1

    def process(self, image: Any, metadata: FrameMetadata) -> list[HandObservation]:
        import cv2
        import mediapipe as mp

        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        media_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = max(self._last_timestamp_ms + 1, round(metadata.timestamp * 1000))
        self._last_timestamp_ms = timestamp_ms
        result = self._landmarker.detect_for_video(media_image, timestamp_ms)
        observations: list[HandObservation] = []
        for index, raw_landmarks in enumerate(result.hand_landmarks):
            points = HandLandmarks(
                tuple(
                    Landmark(
                        float(point.x),
                        float(point.y),
                        float(point.z),
                        float(getattr(point, "visibility", 1.0) or 1.0),
                    )
                    for point in raw_landmarks
                )
            )
            categories = result.handedness[index] if index < len(result.handedness) else []
            classification = categories[0] if categories else None
            handedness = str(classification.category_name).lower() if classification else "unknown"
            confidence = float(classification.score) if classification else 0.5
            observations.append(
                HandObservation(
                    metadata.frame_id,
                    metadata.timestamp,
                    points,
                    handedness,
                    confidence,
                    palm_center(points),
                    palm_scale(points),
                )
            )
        return sorted(
            observations,
            key=lambda hand: (
                hand.handedness == self.preferred_hand if self.preferred_hand != "either" else True,
                hand.confidence,
                hand.palm_scale,
            ),
            reverse=True,
        )

    def close(self) -> None:
        self._landmarker.close()

    def __enter__(self) -> MediaPipeHandTracker:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
