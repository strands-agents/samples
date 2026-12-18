"""Deterministic simulation clock and the single shared provider-call quota."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field


class SimClock:
    """Simulated time in seconds. Advanced only by the application; nothing sleeps."""

    def __init__(self) -> None:
        self.now = 0.0

    def set(self, now: float) -> None:
        if now < self.now:
            raise ValueError("simulated time cannot go backwards")
        self.now = now


@dataclass
class QuotaGate:
    """A fixed-window call quota shared by every request in a run.

    ``charge`` is called exactly once per attempted provider invocation, at the provider
    boundary. A call is admitted while the current window has capacity and throttled
    otherwise. There is one gate per run: incident traffic and unrelated traffic draw
    from the same budget, which is the contention this sample is about.
    """

    clock: SimClock
    calls_per_window: int
    window_seconds: float
    admitted: Counter[str] = field(default_factory=Counter)
    throttled: Counter[str] = field(default_factory=Counter)
    _window: int = -1
    _used: int = 0
    # Label for per-class reporting. Set by the application before each request; it has
    # no effect on admission.
    current_class: str = "unlabelled"

    def charge(self) -> bool:
        window = int(self.clock.now // self.window_seconds)
        if window != self._window:
            self._window, self._used = window, 0
        if self._used < self.calls_per_window:
            self._used += 1
            self.admitted[self.current_class] += 1
            return True
        self.throttled[self.current_class] += 1
        return False
