import logging
import sys
import threading
import time

logger = logging.getLogger("ai_text_analyzer.progress")


class ProgressBar:
    def __init__(
        self,
        total: int,
        desc: str = "",
        width: int = 30,
        enabled: bool = True,
    ) -> None:
        self.total = total
        self.desc = desc
        self.width = width
        self.enabled = enabled
        self._current = 0
        self._lock = threading.Lock()
        self._start = time.monotonic()
        self._done = False

    def update(self, n: int = 1) -> None:
        with self._lock:
            self._current += n
            if self.enabled:
                self._draw()

    def set(self, n: int) -> None:
        with self._lock:
            self._current = min(n, self.total)
            if self.enabled:
                self._draw()

    def _draw(self) -> None:
        pct = self._current / self.total if self.total > 0 else 0
        filled = int(self.width * pct)
        bar = "█" * filled + "░" * (self.width - filled)
        elapsed = time.monotonic() - self._start
        rate = self._current / elapsed if elapsed > 0 else 0
        eta = (self.total - self._current) / rate if rate > 0 else 0
        label = f"{self.desc} " if self.desc else ""
        sys.stderr.write(
            f"\r{label}|{bar}| {self._current}/{self.total} "
            f"({pct * 100:.1f}%) "
            f"[{elapsed:.1f}s<{eta:.1f}s]  "
        )

    def finish(self) -> None:
        if self._done:
            return
        self._done = True
        with self._lock:
            self._current = self.total
            if self.enabled:
                self._draw()
        if self.enabled:
            sys.stderr.write("\n")
            sys.stderr.flush()
