from __future__ import annotations

import json
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TextIO

from gesture_room.clock import Clock, MonotonicClock
from gesture_room.logging.schemas import EVENT_SCHEMA_VERSION
from gesture_room.models import InteractionState


class EventLogger:
    def __init__(
        self, path: Path, clock: Clock | None = None, session_id: str | None = None
    ) -> None:
        self.path = path
        self.clock = clock or MonotonicClock()
        self.session_id = session_id or uuid.uuid4().hex
        self.started = self.clock.now()
        self.file: TextIO | None = None
        self.lock = threading.Lock()

    def open(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.file = self.path.open("a", encoding="utf-8", buffering=1)

    def log(
        self,
        event_type: str,
        state: InteractionState | str,
        payload: dict[str, Any] | None = None,
        frame_id: int | None = None,
    ) -> dict[str, Any]:
        now = self.clock.now()
        event = {
            "schema_version": EVENT_SCHEMA_VERSION,
            "session_id": self.session_id,
            "timestamp": datetime.now(UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "monotonic_elapsed": now - self.started,
            "event_type": event_type,
            "frame_id": frame_id,
            "state": str(state),
            "payload": payload or {},
        }
        if self.file is not None:
            with self.lock:
                self.file.write(json.dumps(event, separators=(",", ":")) + "\n")
        return event

    def close(self) -> None:
        if self.file is not None:
            self.file.flush()
            self.file.close()
            self.file = None

    def __enter__(self) -> EventLogger:
        self.open()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
