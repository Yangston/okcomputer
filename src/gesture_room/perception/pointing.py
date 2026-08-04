from __future__ import annotations

import math

from gesture_room.models import HandObservation, PointingObservation
from gesture_room.perception.landmarks import INDEX_MCP, INDEX_TIP


def compute_pointing(hand: HandObservation) -> PointingObservation:
    origin_point, tip_point = hand.landmarks[INDEX_MCP], hand.landmarks[INDEX_TIP]
    direction = (tip_point.x - origin_point.x, tip_point.y - origin_point.y)
    length = math.hypot(*direction)
    valid = length >= hand.palm_scale * 0.45
    normalized = (direction[0] / length, direction[1] / length) if length else (0.0, 0.0)
    return PointingObservation(
        frame_id=hand.frame_id,
        timestamp=hand.timestamp,
        origin=(origin_point.x, origin_point.y),
        direction=normalized,
        tip=(tip_point.x, tip_point.y),
        valid=valid,
        diagnostics={"index_ray_length_palm_units": length / max(hand.palm_scale, 1e-6)},
    )
