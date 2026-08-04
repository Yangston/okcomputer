from dataclasses import dataclass


@dataclass
class Cooldown:
    duration: float
    started_at: float | None = None

    def start(self, timestamp: float) -> None:
        self.started_at = timestamp

    def remaining(self, timestamp: float) -> float:
        if self.started_at is None:
            return 0.0
        return max(0.0, self.duration - (timestamp - self.started_at))

    def expired(self, timestamp: float) -> bool:
        return self.remaining(timestamp) <= 0
