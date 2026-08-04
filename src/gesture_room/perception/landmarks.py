from __future__ import annotations

import math

from gesture_room.models import HandLandmarks

WRIST = 0
THUMB_CMC, THUMB_MCP, THUMB_IP, THUMB_TIP = 1, 2, 3, 4
INDEX_MCP, INDEX_PIP, INDEX_DIP, INDEX_TIP = 5, 6, 7, 8
MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP = 9, 10, 11, 12
RING_MCP, RING_PIP, RING_DIP, RING_TIP = 13, 14, 15, 16
PINKY_MCP, PINKY_PIP, PINKY_DIP, PINKY_TIP = 17, 18, 19, 20


def distance(landmarks: HandLandmarks, first: int, second: int) -> float:
    a, b = landmarks[first], landmarks[second]
    return math.hypot(a.x - b.x, a.y - b.y)


def palm_center(landmarks: HandLandmarks) -> tuple[float, float]:
    indices = (WRIST, INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP)
    return (
        sum(landmarks[i].x for i in indices) / len(indices),
        sum(landmarks[i].y for i in indices) / len(indices),
    )


def palm_scale(landmarks: HandLandmarks) -> float:
    return max(distance(landmarks, WRIST, MIDDLE_MCP), 1e-6)
