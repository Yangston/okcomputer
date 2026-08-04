from __future__ import annotations

from pathlib import Path

import pytest

from gesture_room.config import load_app_config, load_commands, load_targets


@pytest.fixture
def example_config():
    return load_app_config(Path("configs/app.example.yaml"))


@pytest.fixture
def example_targets():
    return load_targets(Path("configs/targets.example.yaml"))


@pytest.fixture
def example_commands(example_targets):
    return load_commands(Path("configs/commands.example.yaml"), example_targets)
