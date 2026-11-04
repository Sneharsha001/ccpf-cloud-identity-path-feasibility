"""LLM call-site integration for deterministic decision audit logging.

The adapter only returns validated proposals. It does not execute actions,
mutate engine results, or treat a model response as authorization.
"""

from __future__ import annotations

import json
from typing import Any, Iterable, Mapping

from arf_rt.temporal.budget import LLMBudget
from arf_rt.temporal.decision_log import LLMDecisionLog
from arf_rt.temporal.guard import LLMRejectionGuard


def _invoke(client: Any, prompt: str) -> Any:
    if callable(client):
        return client(prompt)
    for method_name in ("complete", "generate", "invoke", "call"):
        method = getattr(client, method_name, None)
        if callable(method):
            return method(prompt)
    raise TypeError("LLM client must be callable or expose complete/generate/invoke/call")


def _response_action(response: Any) -> Any:
    if isinstance(response, Mapping) or isinstance(response, str):
        value = response
    else:
        value = getattr(response, "content", getattr(response, "text", response))
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
    return value


class LLMDecisionRuntime:
    """Wrap one advisory LLM call with budget, guard, and decision logging."""

    def __init__(
        self,
        client: Any,
        *,
        decision_log: LLMDecisionLog | None = None,
        budget: LLMBudget | None = None,
        guard: LLMRejectionGuard | None = None,
        model: str | None = None,
    ) -> None:
        self.client = client
        self.decision_log = decision_log if decision_log is not None else LLMDecisionLog()
        self.budget = budget or LLMBudget()
        self.guard = guard or LLMRejectionGuard()
        self.model = model

    def propose(
        self,
        prompt: str,
        *,
        input_refs: Iterable[str] | None = None,
        actor: str = "llm",
        action_type: str = "proposal",
        constraint_flags: Iterable[str] | None = None,
        tokens: int | None = None,
    ) -> dict[str, Any] | None:
        """Return a canonical proposal or ``None`` for deterministic fallback.

        ``tokens`` is a caller-supplied reservation covering the expected request
        and response. It must be supplied explicitly; it is not measured provider
        billing usage. Prompts and raw responses are excluded from audit records.
        """
        metadata = {
            "actor": actor,
            "action_type": action_type,
            "input_refs": input_refs,
            "constraint_flags": constraint_flags,
            "model": self.model,
        }
        if tokens is None:
            self.decision_log.reject("TOKEN_ESTIMATE_REQUIRED", **metadata)
            return None

        acquired, budget_reason = self.budget.acquire_with_reason(tokens)
        if not acquired:
            self.decision_log.reject(budget_reason or "BUDGET_REJECTED", **metadata)
            return None

        try:
            response = _invoke(self.client, prompt)
        except Exception:
            self.decision_log.reject("LLM_CALL_FAILED", **metadata)
            return None

        try:
            proposed = _response_action(response)
            result = self.guard.check(proposed)
        except Exception:
            self.decision_log.reject("ACTION_VALIDATION_FAILED", **metadata)
            return None
        logged_action = proposed if isinstance(proposed, Mapping) else None
        if not result.accepted:
            self.decision_log.reject(
                result.reason_code or "INVALID_ACTION",
                proposed_action=logged_action,
                **metadata,
            )
            return None

        self.decision_log.record(proposed_action=result.action, **metadata)
        return result.action

    decide = propose
    call = propose


# A descriptive alias for callers that prefer the adapter's role over its scope.
LoggedLLM = LLMDecisionRuntime


__all__ = ["LLMDecisionRuntime", "LoggedLLM"]
