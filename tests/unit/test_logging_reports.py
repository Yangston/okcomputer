import json

import pandas as pd

from gesture_room.clock import FakeClock
from gesture_room.experiments.gesture_evaluation import evaluate_gestures
from gesture_room.experiments.report_generator import generate_report
from gesture_room.logging.event_logger import EventLogger
from gesture_room.logging.trial_logger import TrialLogger
from gesture_room.models import InteractionState, TrialRecord


def test_event_and_trial_schemas(tmp_path):
    event_path = tmp_path / "events.jsonl"
    clock = FakeClock()
    with EventLogger(event_path, clock, "test") as logger:
        event = logger.log("session_start", InteractionState.IDLE, {"safe": True})
    assert set(event) == {
        "schema_version",
        "session_id",
        "timestamp",
        "monotonic_elapsed",
        "event_type",
        "frame_id",
        "state",
        "payload",
    }
    assert json.loads(event_path.read_text())["session_id"] == "test"
    trial_path = tmp_path / "trials.csv"
    with TrialLogger(trial_path) as logger:
        logger.write(TrialRecord("test", "1", "now"))
    assert pd.read_csv(trial_path).iloc[0]["trial_id"] == 1


def test_gesture_evaluation(tmp_path):
    path = tmp_path / "labels.csv"
    path.write_text(
        "expected,predicted,lighting_condition\nfist,fist,bright\nfist,neutral,dark\n",
        encoding="utf-8",
    )
    result = evaluate_gestures(path)
    assert result["overall_accuracy"] == 0.5
    assert result["sample_count"] == 2
    assert "accuracy_by_lighting" in result


def test_report_calculations(tmp_path):
    result = generate_report(
        __import__("pathlib").Path("tests/fixtures/sample_logs/session.jsonl"), tmp_path
    )
    assert result["commands_attempted"] == 1
    assert result["commands_acknowledged"] == 1
    assert result["latency"]["median_ms"] == 50.0
    assert (tmp_path / "report.md").exists()
