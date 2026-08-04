from pathlib import Path

import pytest

from gesture_room.config import ConfigError, load_app_config, load_commands, load_targets


def test_example_configuration_loads(example_config, example_targets, example_commands):
    assert example_config.camera.width == 1280
    assert example_targets["lamp"].enabled
    assert example_commands["fan"]["swipe_right"] == "FAN_UP"


def test_environment_overrides(monkeypatch):
    monkeypatch.setenv("GESTURE_ROOM_SERIAL_PORT", "COM77")
    monkeypatch.setenv("GESTURE_ROOM_LOG_LEVEL", "DEBUG")
    config = load_app_config(Path("configs/app.example.yaml"))
    assert (config.serial.port, config.logging.level) == ("COM77", "DEBUG")


def test_invalid_field_is_named(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("camera:\n  width: -1\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="camera.width"):
        load_app_config(path)


def test_enabled_target_needs_command(tmp_path, example_targets):
    path = tmp_path / "commands.yaml"
    path.write_text("targets: {}\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="lamp"):
        load_commands(path, example_targets)


def test_bad_polygon_rejected(tmp_path):
    path = tmp_path / "targets.yaml"
    path.write_text("targets:\n  x:\n    polygon: [[0, 0], [1, 0]]\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="three vertices"):
        load_targets(path)
