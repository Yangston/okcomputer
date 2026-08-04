from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def analyze_false_activations(path: Path) -> dict[str, Any]:
    events = [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    duration_seconds = max(
        (float(event.get("monotonic_elapsed", 0)) for event in events), default=0.0
    )
    transitions = [event for event in events if event.get("event_type") == "state_transition"]
    false_wakes = sum(event.get("payload", {}).get("after") == "wake_hold" for event in transitions)
    false_actions = sum(event.get("payload", {}).get("after") == "action" for event in transitions)
    per_ten = (false_wakes + false_actions) / duration_seconds * 600 if duration_seconds else 0.0
    return {
        "duration_seconds": duration_seconds,
        "false_wake_events": false_wakes,
        "false_action_events": false_actions,
        "false_activations_per_ten_minutes": per_ten,
        "real_command_transmission": False,
    }
