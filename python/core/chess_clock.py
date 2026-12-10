import time


class ChessClock:
    # годинник як у шахах де кожен гравець має загальний запас часу на всю партію
    def __init__(self, limit_seconds, now=None):
        if limit_seconds <= 0:
            raise ValueError("Time limit must be positive")
        if now is None:
            now = time.monotonic
        self._limit = limit_seconds
        self._now = now
        self._left = {"red": float(limit_seconds), "blue": float(limit_seconds)}
        self._running = None
        self._started_at = 0.0

    def limit(self):
        return self._limit

    def running(self):
        return self._running

    def start(self, color):
        self.stop()
        self._running = color
        self._started_at = self._now()

    def stop(self):
        if self._running is not None:
            spent = self._now() - self._started_at
            left = self._left[self._running] - spent
            if left < 0:
                left = 0.0
            self._left[self._running] = left
            self._running = None

    def remaining(self, color):
        left = self._left[color]
        if self._running == color:
            left = left - (self._now() - self._started_at)
        if left < 0:
            left = 0.0
        return left

    def expired(self):
        if self._running is not None and self.remaining(self._running) <= 0:
            return self._running
        return None

    def set_remaining(self, red, blue):
        self.stop()
        self._left["red"] = float(red)
        self._left["blue"] = float(blue)
