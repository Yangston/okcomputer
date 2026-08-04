from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from gesture_room.models import FrameMetadata


@dataclass(frozen=True)
class Frame:
    image: Any
    metadata: FrameMetadata


class FrameSource(Protocol):
    def open(self) -> None: ...

    def read(self) -> Frame | None: ...

    def close(self) -> None: ...
