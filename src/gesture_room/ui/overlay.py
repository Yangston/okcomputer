from __future__ import annotations

from typing import Any

from gesture_room.config import TargetConfig
from gesture_room.models import HandObservation, PointingObservation, RuntimeStatus
from gesture_room.ui import colors
from gesture_room.utilities.geometry import normalized_to_pixel, ray_to_boundary

CONTROLS = (
    "q quit | space enable | esc cancel | r reset | l logging | s screenshot | h help | c calibrate"
)


class OverlayRenderer:
    def __init__(self, show_help: bool = True) -> None:
        self.show_help = show_help

    def draw(
        self,
        image: Any,
        status: RuntimeStatus,
        targets: dict[str, TargetConfig],
        hand: HandObservation | None = None,
        pointing: PointingObservation | None = None,
    ) -> Any:
        import cv2
        import numpy as np

        height, width = image.shape[:2]
        for name, target in targets.items():
            polygon = np.array(
                [normalized_to_pixel(point, width, height) for point in target.polygon], np.int32
            )
            color = colors.MUTED
            if status.candidate and status.candidate.target == name:
                color = colors.CANDIDATE
            if status.selected and status.selected.target == name:
                color = colors.SELECTED
            cv2.polylines(image, [polygon], True, color, 2)
            x, y = polygon[0]
            cv2.putText(
                image,
                target.display_name,
                (int(x), max(18, int(y) - 5)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                1,
            )
        if pointing and pointing.valid:
            end = ray_to_boundary(pointing.origin, pointing.direction)
            cv2.line(
                image,
                normalized_to_pixel(pointing.origin, width, height),
                normalized_to_pixel(end, width, height),
                colors.RAY,
                2,
            )
        if hand:
            for point in hand.landmarks.points:
                cv2.circle(
                    image,
                    normalized_to_pixel((point.x, point.y), width, height),
                    2,
                    colors.SAFE,
                    -1,
                )
        enabled_text = "ENABLED" if status.enabled else "DISABLED"
        target_text = status.selected.target if status.selected else "-"
        recording_text = "on" if status.recording else "off"
        command_text = status.last_command.command if status.last_command else "-"
        ack_text = status.last_ack.status if status.last_ack else "-"
        lines = [
            f"STATE {status.state.value.upper()} | {enabled_text} | {status.fps:.1f} FPS",
            (
                f"Hand: {status.diagnostics.get('primary_hand', 'none')} | "
                f"Gesture: {status.last_gesture.value} "
                f"({status.diagnostics.get('gesture_confidence', 0.0):.2f})"
            ),
            (
                f"Target: {target_text} | dwell "
                f"{status.diagnostics.get('candidate_progress', 0.0):.0%} | "
                f"wake {status.diagnostics.get('wake_progress', 0.0):.0%}"
            ),
            (
                f"Swipe dx/v: {status.diagnostics.get('swipe_displacement', 0.0):.3f} / "
                f"{status.diagnostics.get('swipe_velocity', 0.0):.3f} | "
                f"cooldown {status.diagnostics.get('cooldown_remaining', 0.0):.1f}s"
            ),
            f"Transport: {status.diagnostics.get('transport', '-')} | Recording: {recording_text}",
            (
                f"Last command: {command_text} | ACK: {ack_text} | "
                f"latency {status.diagnostics.get('latency_ms', '-')} ms"
            ),
            f"Frame time: {status.diagnostics.get('frame_timestamp', 0.0):.3f}",
        ]
        if status.warning:
            lines.append(f"Warning: {status.warning}")
        if self.show_help:
            lines.append(CONTROLS)
        panel_height = 24 * len(lines) + 10
        cv2.rectangle(image, (0, 0), (width, panel_height), colors.BACKGROUND, -1)
        for index, line in enumerate(lines):
            cv2.putText(
                image,
                line,
                (10, 23 + index * 24),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                colors.TEXT,
                1,
                cv2.LINE_AA,
            )
        return image
