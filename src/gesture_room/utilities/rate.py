from collections import deque


class RateMeter:
    def __init__(self, window: int = 30) -> None:
        self.timestamps: deque[float] = deque(maxlen=window)

    def update(self, timestamp: float) -> float:
        self.timestamps.append(timestamp)
        if len(self.timestamps) < 2:
            return 0.0
        elapsed = self.timestamps[-1] - self.timestamps[0]
        return (len(self.timestamps) - 1) / elapsed if elapsed > 0 else 0.0
