"""Fail-closed validation for canonical LLM action proposals."""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

# These defaults are advisory-only labels. There is deliberately no default
# path-control action such as prune/skip/terminate; accepting a proposal never
# grants authority to execute it.
DEFAULT_ALLOWED_ACTIONS = frozenset(
    {
        "annotate",
        "classify",
        "summarize",
        "noop",
        "no_op",
    }
)
MAX_ACTION_DEPTH = 32


def _is_json_value(value: Any, depth: int = 0) -> bool:
    if depth > MAX_ACTION_DEPTH:
        return False
    if value is None or isinstance(value, (str, bool, int)):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(_is_json_value(item, depth + 1) for item in value)
    if isinstance(value, dict):
        return all(
            isinstance(key, str) and _is_json_value(item, depth + 1)
            for key, item in value.items()
        )
    return False


@dataclass(frozen=True)
class GuardResult:
    accepted: bool
    action: dict[str, Any] | None = None
    reason_code: str | None = None


class LLMRejectionGuard:
    """Validate action envelopes without calling or modifying an evaluator.

    A canonical proposal is exactly ``{"action": str, "args": dict}``. Unknown
    action names, extra or missing envelope keys, and non-JSON arguments are
    rejected. Validation returns a deep copy; no action is executed here.
    """

    def __init__(self, allowed_actions: Iterable[str] | None = None) -> None:
        actions = DEFAULT_ALLOWED_ACTIONS if allowed_actions is None else allowed_actions
        normalized = frozenset(actions)
        if any(not isinstance(action, str) or not action.strip() for action in normalized):
            raise ValueError("allowed_actions must contain non-empty strings")
        self.allowed_actions = normalized

    def check(self, proposed_action: Any) -> GuardResult:
        if not isinstance(proposed_action, Mapping):
            return GuardResult(False, reason_code="INVALID_ACTION")
        if set(proposed_action) != {"action", "args"}:
            return GuardResult(False, reason_code="MALFORMED_ACTION")

        action_name = proposed_action.get("action")
        args = proposed_action.get("args")
        if not isinstance(action_name, str) or not action_name.strip():
            return GuardResult(False, reason_code="INVALID_ACTION")
        if not isinstance(args, dict):
            return GuardResult(False, reason_code="INVALID_ARGS")
        if action_name not in self.allowed_actions:
            return GuardResult(False, reason_code="UNKNOWN_ACTION")
        if not _is_json_value(args):
            return GuardResult(False, reason_code="INVALID_ARGS")

        # Deep-copy nested values so caller mutation cannot rewrite a validated
        # proposal after the guard returns.
        return GuardResult(
            True,
            action={"action": action_name, "args": copy.deepcopy(args)},
        )

    def validate(self, proposed_action: Any) -> dict[str, Any] | None:
        """Return a detached canonical action, or ``None`` when rejected."""
        return self.check(proposed_action).action

    def rejection_reason(self, proposed_action: Any) -> str | None:
        return self.check(proposed_action).reason_code


__all__ = ["DEFAULT_ALLOWED_ACTIONS", "GuardResult", "LLMRejectionGuard"]
