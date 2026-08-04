import pytest

from gesture_room.config import TargetConfig
from gesture_room.interaction.target_selector import TargetSelector
from gesture_room.models import PointingObservation
from gesture_room.utilities.geometry import (
    normalized_to_pixel,
    pixel_to_normalized,
    point_in_polygon,
    ray_polygon_intersection,
    segment_intersection,
)

SQUARE = ((0.2, 0.2), (0.4, 0.2), (0.4, 0.4), (0.2, 0.4))


def pointing(timestamp=0.0, tip=(0.3, 0.3)):
    return PointingObservation(1, timestamp, (0.0, 0.3), (1.0, 0.0), tip, True)


def test_coordinate_round_trip():
    assert normalized_to_pixel((0.5, 0.25), 100, 200) == (50, 50)
    assert pixel_to_normalized((50, 50), 100, 200) == (0.5, 0.25)


def test_intersections_and_inside():
    assert segment_intersection((0, 0), (1, 1), (0, 1), (1, 0)) == pytest.approx((0.5, 0.5))
    assert point_in_polygon((0.3, 0.3), SQUARE)
    assert not point_in_polygon((0.8, 0.8), SQUARE)
    assert ray_polygon_intersection((0, 0.3), (1, 0), SQUARE)[0] == pytest.approx((0.2, 0.3))


def test_dwell_selection_and_loss_grace():
    selector = TargetSelector({"one": TargetConfig("one", "One", SQUARE)}, 0.5, 0.2)
    assert selector.update(pointing(0.0)).selected is None
    assert selector.update(pointing(0.6)).selected.target == "one"
    missing = PointingObservation(2, 0.7, (0, 0), (0, 0), (0, 0), False)
    assert selector.update(missing).candidate is not None
    missing = PointingObservation(3, 0.9, (0, 0), (0, 0), (0, 0), False)
    assert selector.update(missing).candidate is None


def test_ambiguous_targets_are_rejected():
    targets = {
        "one": TargetConfig("one", "One", SQUARE),
        "two": TargetConfig("two", "Two", SQUARE),
    }
    result = TargetSelector(targets, 0.1, 0.1).update(pointing())
    assert result.ambiguous and result.selected is None


def test_zone_mode_uses_tip():
    selector = TargetSelector({"one": TargetConfig("one", "One", SQUARE)}, 0, 0, "zone")
    assert selector.update(pointing(tip=(0.3, 0.3))).selected.target == "one"
