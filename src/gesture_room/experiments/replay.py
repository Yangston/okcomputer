from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gesture_room.config import InteractionConfig
from gesture_room.interaction.state_machine import InteractionStateMachine
from gesture_room.models import Gesture, InteractionEvent


@dataclass(frozen=True)
class ReplaySummary:
    inputs: int
    transitions: int
    expected_transitions: int
    mismatches: tuple[str, ...]


def replay_session(path: Path, speed: float = 0.0, step: bool = False) -> ReplaySummary:
    """Replay recorded `fsm_input` events. Serial output is deliberately impossible here."""
    machine = InteractionStateMachine(InteractionConfig(), enabled=True)
    produced: list[str] = []
    expected: list[str] = []
    inputs = 0
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        raw: dict[str, Any] = json.loads(line)
        event_type = raw.get("event_type") or raw.get("type")
        payload = raw.get("payload", raw)
        if event_type == "state_transition":
            expected.append(f"{payload['before']}->{payload['after']}")
        if event_type not in {"fsm_input", "observation"}:
            continue
        inputs += 1
        timestamp = float(payload.get("timestamp", raw.get("monotonic_elapsed", inputs * 0.1)))
        result = machine.step(
            InteractionEvent(
                timestamp=timestamp,
                gesture=Gesture(payload.get("gesture", "neutral")),
                gesture_confidence=float(payload.get("confidence", 0.0)),
                target=payload.get("target"),
                hand_present=bool(payload.get("hand_present", True)),
                cancel=bool(payload.get("cancel", False)),
                enabled=bool(payload.get("enabled", True)),
            )
        )
        if result.transition:
            produced.append(f"{result.transition.before.value}->{result.transition.after.value}")
        if step:
            input(f"line {line_number}: {machine.state.value}; press Enter")
        elif speed > 0:
            import time

            time.sleep(min(0.25, 0.01 / speed))
    mismatches: list[str] = []
    for index in range(max(len(produced), len(expected))):
        actual = produced[index] if index < len(produced) else "<missing>"
        wanted = expected[index] if index < len(expected) else "<not recorded>"
        if expected and actual != wanted:
            mismatches.append(f"transition {index + 1}: expected {wanted}, got {actual}")
    return ReplaySummary(inputs, len(produced), len(expected), tuple(mismatches))
