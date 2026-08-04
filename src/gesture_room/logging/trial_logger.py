from __future__ import annotations

import csv
from dataclasses import asdict
from pathlib import Path
from typing import TextIO

from gesture_room.logging.schemas import TRIAL_FIELDS
from gesture_room.models import TrialRecord


class TrialLogger:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.file: TextIO | None = None
        self.writer: csv.DictWriter[str] | None = None

    def open(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        existed = self.path.exists() and self.path.stat().st_size > 0
        self.file = self.path.open("a", newline="", encoding="utf-8", buffering=1)
        self.writer = csv.DictWriter(self.file, fieldnames=TRIAL_FIELDS)
        if not existed:
            self.writer.writeheader()

    def write(self, record: TrialRecord) -> None:
        if self.writer is None or self.file is None:
            raise RuntimeError("trial logger is not open")
        self.writer.writerow(asdict(record))
        self.file.flush()

    def close(self) -> None:
        if self.file is not None:
            self.file.flush()
            self.file.close()
            self.file = None
            self.writer = None

    def __enter__(self) -> TrialLogger:
        self.open()
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
