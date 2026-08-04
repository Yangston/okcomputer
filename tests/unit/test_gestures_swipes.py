import json
from pathlib import Path

import pytest

from gesture_room.models import Gesture, HandLandmarks, HandObservation, Landmark
from gesture_room.perception.gesture_classifier import GestureClassifier
from gesture_room.perception.landmarks import palm_center, palm_scale
from gesture_room.perception.swipe_detector import SwipeDetector


@pytest.mark.parametrize("name", ["open_palm", "fist", "pinch", "neutral"])
def test_landmark_gesture_fixtures(name):
    data = json.loads((Path("tests/fixtures/landmark_sequences") / f"{name}.json").read_text())
    landmarks = HandLandmarks(tuple(Landmark(x, y) for x, y in data["points"]))
    hand = HandObservation(
        1, 0.0, landmarks, "right", 0.9, palm_center(landmarks), palm_scale(landmarks)
    )
    assert GestureClassifier().classify(hand).gesture == Gesture(data["gesture"])


@pytest.mark.parametrize("dx,expected", [(0.2, Gesture.SWIPE_RIGHT), (-0.2, Gesture.SWIPE_LEFT)])
def test_swipe_directions(dx, expected):
    detector = SwipeDetector(minimum_displacement=0.15, minimum_velocity=0.5)
    detector.update(0.0, (0.5, 0.5))
    assert detector.update(0.2, (0.5 + dx, 0.5)).gesture == expected
    assert not detector.history


def test_slow_and_vertical_motion_rejected():
    slow = SwipeDetector(history_seconds=1, minimum_displacement=0.15, minimum_velocity=0.5)
    slow.update(0, (0.2, 0.5))
    assert slow.update(0.8, (0.4, 0.5)).gesture == Gesture.NEUTRAL
    vertical = SwipeDetector(maximum_vertical=0.1)
    vertical.update(0, (0.2, 0.2))
    assert vertical.update(0.2, (0.4, 0.5)).gesture == Gesture.NEUTRAL


def test_history_resets_on_hand_loss():
    detector = SwipeDetector()
    detector.update(0, (0.2, 0.2))
    detector.update(0.1, None)
    assert not detector.history
