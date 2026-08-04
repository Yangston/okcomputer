from __future__ import annotations

import re
from dataclasses import dataclass

from gesture_room.config import TargetConfig
from gesture_room.models import Gesture, RoutedCommand

COMMAND_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")


@dataclass(frozen=True)
class RouteRejection:
    code: str
    reason: str


class CommandRouter:
    def __init__(
        self,
        targets: dict[str, TargetConfig],
        mappings: dict[str, dict[str, str]],
        minimum_confidence: float = 0.72,
    ) -> None:
        self.targets = targets
        self.mappings = mappings
        self.minimum_confidence = minimum_confidence
        self.next_id = 1
        self.in_flight: int | None = None

    def route(
        self, target: str, gesture: Gesture, confidence: float, timestamp: float, enabled: bool
    ) -> RoutedCommand | RouteRejection:
        target_config = self.targets.get(target)
        if target_config is None or not target_config.enabled:
            return RouteRejection("unknown_target", f"target {target!r} is missing or disabled")
        if not enabled:
            return RouteRejection("disabled", "command transmission is disabled")
        if confidence < self.minimum_confidence:
            return RouteRejection("low_confidence", "gesture confidence is below threshold")
        if self.in_flight is not None:
            return RouteRejection("in_flight", "another command is awaiting acknowledgement")
        command_name = self.mappings.get(target, {}).get(gesture.value)
        if command_name is None:
            return RouteRejection("unmapped_gesture", "gesture has no mapping for target")
        if not COMMAND_PATTERN.fullmatch(command_name):
            return RouteRejection("invalid_command", "command must be uppercase ASCII identifier")
        command = RoutedCommand(self.next_id, target, command_name, gesture, confidence, timestamp)
        self.next_id += 1
        self.in_flight = command.id
        return command

    def complete(self, command_id: int) -> bool:
        if self.in_flight != command_id:
            return False
        self.in_flight = None
        return True

    def reset(self) -> None:
        self.in_flight = None
