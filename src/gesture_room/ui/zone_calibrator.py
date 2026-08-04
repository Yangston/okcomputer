from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path

import yaml

from gesture_room.camera.opencv_camera import OpenCVCamera
from gesture_room.config import CameraConfig, load_targets
from gesture_room.errors import GestureRoomError
from gesture_room.utilities.geometry import normalized_to_pixel, pixel_to_normalized


def calibrate_zones(camera_config: CameraConfig, output: Path, names: list[str]) -> None:
    import cv2
    import numpy as np

    polygons: dict[str, list[tuple[float, float]]] = {}
    if output.exists():
        polygons.update(
            {name: list(target.polygon) for name, target in load_targets(output).items()}
        )
    current: list[tuple[int, int]] = []
    name_index = 0

    def mouse(event: int, x: int, y: int, _flags: int, _data: object) -> None:
        if event == cv2.EVENT_LBUTTONDOWN:
            current.append((x, y))
        elif event == cv2.EVENT_RBUTTONDOWN and current:
            current.pop()

    window = "Zone calibration"
    cv2.namedWindow(window)
    cv2.setMouseCallback(window, mouse)
    cancelled = False
    try:
        with OpenCVCamera(
            camera_config.index,
            camera_config.width,
            camera_config.height,
            camera_config.fps,
            camera_config.mirror,
        ) as source:
            while name_index < len(names):
                frame = source.read()
                if frame is None:
                    continue
                image = frame.image.copy()
                height, width = image.shape[:2]
                for target_name, polygon in polygons.items():
                    points = np.array(
                        [normalized_to_pixel(point, width, height) for point in polygon], np.int32
                    )
                    cv2.polylines(image, [points], True, (80, 220, 80), 2)
                    cv2.putText(
                        image,
                        target_name,
                        tuple(points[0]),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (80, 220, 80),
                        2,
                    )
                if current:
                    cv2.polylines(image, [np.array(current, np.int32)], False, (0, 220, 255), 2)
                cv2.putText(
                    image,
                    f"Drawing {names[name_index]} | left:add right/u:undo enter:finish esc:cancel",
                    (10, 28),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    2,
                )
                cv2.imshow(window, image)
                key = cv2.waitKey(1) & 0xFF
                if key == 27:
                    cancelled = True
                    break
                if key in (ord("u"), 8) and current:
                    current.pop()
                if key in (13, 10) and len(current) >= 3:
                    polygons[names[name_index]] = [
                        pixel_to_normalized(point, width, height) for point in current
                    ]
                    current.clear()
                    name_index += 1
    finally:
        cv2.destroyAllWindows()
    if cancelled:
        return
    if name_index < len(names):
        raise GestureRoomError("calibration ended before all target polygons were completed")
    if output.exists():
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        shutil.copy2(output, output.with_suffix(f".{stamp}.bak.yaml"))
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "targets": {
            name: {
                "display_name": name.replace("_", " ").title(),
                "polygon": polygon,
                "enabled": True,
            }
            for name, polygon in polygons.items()
        }
    }
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    load_targets(temporary)
    temporary.replace(output)
