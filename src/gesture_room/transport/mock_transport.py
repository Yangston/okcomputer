from __future__ import annotations

import random
from dataclasses import dataclass

from gesture_room.clock import Clock, MonotonicClock
from gesture_room.errors import TransportError
from gesture_room.models import RoutedCommand, TransportAcknowledgement


@dataclass(frozen=True)
class PendingAck:
    due: float
    command: RoutedCommand
    scenario: str


class MockTransport:
    name = "mock"

    def __init__(
        self,
        delay_seconds: float = 0.05,
        scenario: str = "success",
        failure_rate: float = 0.0,
        seed: int = 1,
        clock: Clock | None = None,
    ) -> None:
        self.delay_seconds = delay_seconds
        self.scenario = scenario
        self.failure_rate = failure_rate
        self.random = random.Random(seed)
        self.clock = clock or MonotonicClock()
        self.is_open = False
        self.received: list[RoutedCommand] = []
        self.pending: list[PendingAck] = []

    def open(self) -> None:
        self.is_open = True

    def send(self, command: RoutedCommand) -> None:
        if not self.is_open:
            raise TransportError("mock transport is closed")
        if self.scenario == "disconnect":
            self.is_open = False
            raise TransportError("mock ESP32 disconnected")
        self.received.append(command)
        scenario = "reject" if self.random.random() < self.failure_rate else self.scenario
        if scenario != "timeout":
            self.pending.append(
                PendingAck(self.clock.now() + self.delay_seconds, command, scenario)
            )

    def poll(self) -> list[TransportAcknowledgement]:
        if not self.is_open:
            return []
        now = self.clock.now()
        ready = [pending for pending in self.pending if pending.due <= now]
        self.pending = [pending for pending in self.pending if pending.due > now]
        acknowledgements: list[TransportAcknowledgement] = []
        for pending in ready:
            if pending.scenario == "malformed":
                continue
            rejected = pending.scenario == "reject"
            acknowledgements.append(
                TransportAcknowledgement(
                    command_id=pending.command.id,
                    status="error" if rejected else "ok",
                    ir_sent=not rejected,
                    received_at=now,
                    duration_ms=28 if not rejected else None,
                    error="unknown_command" if rejected else None,
                )
            )
        return acknowledgements

    def close(self) -> None:
        self.is_open = False
        self.pending.clear()

    def __enter__(self) -> MockTransport:
        self.open()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
