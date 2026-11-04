"""Thread-safe independent call and token-reservation budgets for LLM calls."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field


@dataclass
class LLMBudget:
    """Mutable, thread-safe execution budget.

    Acquisition charges a call first and then the caller-supplied token
    reservation. A token rejection does not roll back the call charge. The
    reservation is an estimate supplied by the caller; it is not provider-
    reported billing usage.
    """

    max_calls: int = 50
    max_tokens: int = 100_000
    used_calls: int = 0
    used_tokens: int = 0
    _lock: threading.RLock = field(
        default_factory=threading.RLock, init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        for name in ("max_calls", "max_tokens", "used_calls", "used_tokens"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.used_calls > self.max_calls:
            raise ValueError("used_calls cannot exceed max_calls")
        if self.used_tokens > self.max_tokens:
            raise ValueError("used_tokens cannot exceed max_tokens")

    def remaining_calls(self) -> int:
        with self._lock:
            return max(0, self.max_calls - self.used_calls)

    def remaining_tokens(self) -> int:
        with self._lock:
            return max(0, self.max_tokens - self.used_tokens)

    def check_call(self) -> bool:
        with self._lock:
            return self.used_calls < self.max_calls

    def check_tokens(self, tokens: int = 0) -> bool:
        if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens < 0:
            return False
        with self._lock:
            return tokens <= max(0, self.max_tokens - self.used_tokens)

    def acquire_with_reason(self, tokens: int = 0) -> tuple[bool, str | None]:
        """Atomically charge a call and return a stable rejection reason."""
        with self._lock:
            if self.used_calls >= self.max_calls:
                return False, "CALL_BUDGET_EXCEEDED"
            self.used_calls += 1
            if (
                isinstance(tokens, bool)
                or not isinstance(tokens, int)
                or tokens < 0
                or tokens > max(0, self.max_tokens - self.used_tokens)
            ):
                return False, "TOKEN_BUDGET_EXCEEDED"
            self.used_tokens += tokens
            return True, None

    def try_acquire(self, tokens: int = 0) -> bool:
        """Atomically charge one call and then its token reservation."""
        acquired, _ = self.acquire_with_reason(tokens)
        return acquired

    acquire = try_acquire
    consume = try_acquire


__all__ = ["LLMBudget"]
