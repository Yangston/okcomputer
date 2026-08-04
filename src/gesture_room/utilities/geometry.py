from __future__ import annotations

import math
from collections.abc import Sequence

Point = tuple[float, float]


def normalized_to_pixel(point: Point, width: int, height: int) -> tuple[int, int]:
    return round(point[0] * width), round(point[1] * height)


def pixel_to_normalized(point: tuple[int, int], width: int, height: int) -> Point:
    if width <= 0 or height <= 0:
        raise ValueError("image dimensions must be positive")
    return point[0] / width, point[1] / height


def cross(a: Point, b: Point) -> float:
    return a[0] * b[1] - a[1] * b[0]


def segment_intersection(a: Point, b: Point, c: Point, d: Point) -> Point | None:
    r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
    denominator = cross(r, s)
    if abs(denominator) < 1e-9:
        return None
    delta = (c[0] - a[0], c[1] - a[1])
    t, u = cross(delta, s) / denominator, cross(delta, r) / denominator
    if 0 <= t <= 1 and 0 <= u <= 1:
        return a[0] + t * r[0], a[1] + t * r[1]
    return None


def point_in_polygon(point: Point, polygon: Sequence[Point]) -> bool:
    inside = False
    j = len(polygon) - 1
    for i, current in enumerate(polygon):
        previous = polygon[j]
        if ((current[1] > point[1]) != (previous[1] > point[1])) and point[0] < (
            (previous[0] - current[0])
            * (point[1] - current[1])
            / (previous[1] - current[1] + 1e-15)
            + current[0]
        ):
            inside = not inside
        j = i
    return inside


def ray_polygon_intersection(
    origin: Point, direction: Point, polygon: Sequence[Point]
) -> tuple[Point, float] | None:
    magnitude = math.hypot(*direction)
    if magnitude < 1e-9:
        return None
    ray = (direction[0] / magnitude, direction[1] / magnitude)
    best: tuple[Point, float] | None = None
    for index, start in enumerate(polygon):
        end = polygon[(index + 1) % len(polygon)]
        edge = (end[0] - start[0], end[1] - start[1])
        denominator = cross(ray, edge)
        if abs(denominator) < 1e-9:
            continue
        delta = (start[0] - origin[0], start[1] - origin[1])
        distance = cross(delta, edge) / denominator
        edge_position = cross(delta, ray) / denominator
        if distance >= 0 and 0 <= edge_position <= 1:
            hit = (origin[0] + distance * ray[0], origin[1] + distance * ray[1])
            if best is None or distance < best[1]:
                best = hit, distance
    return best


def polygon_center(polygon: Sequence[Point]) -> Point:
    return sum(p[0] for p in polygon) / len(polygon), sum(p[1] for p in polygon) / len(polygon)


def distance_from_ray(origin: Point, direction: Point, point: Point) -> float:
    magnitude = math.hypot(*direction)
    if magnitude < 1e-9:
        return math.inf
    unit = (direction[0] / magnitude, direction[1] / magnitude)
    relative = (point[0] - origin[0], point[1] - origin[1])
    projection = max(0.0, relative[0] * unit[0] + relative[1] * unit[1])
    closest = (origin[0] + projection * unit[0], origin[1] + projection * unit[1])
    return math.dist(closest, point)


def ray_to_boundary(origin: Point, direction: Point) -> Point:
    candidates: list[float] = []
    if direction[0] > 0:
        candidates.append((1 - origin[0]) / direction[0])
    elif direction[0] < 0:
        candidates.append(-origin[0] / direction[0])
    if direction[1] > 0:
        candidates.append((1 - origin[1]) / direction[1])
    elif direction[1] < 0:
        candidates.append(-origin[1] / direction[1])
    positive = [value for value in candidates if value >= 0]
    scale = min(positive) if positive else 0.0
    return origin[0] + direction[0] * scale, origin[1] + direction[1] * scale
