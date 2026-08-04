from __future__ import annotations

from typing import Protocol

from gesture_room.models import RoutedCommand, TransportAcknowledgement


class CommandTransport(Protocol):
    name: str

    def open(self) -> None: ...

    def send(self, command: RoutedCommand) -> None: ...

    def poll(self) -> list[TransportAcknowledgement]: ...

    def close(self) -> None: ...

    def __enter__(self) -> CommandTransport:
        self.open()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
