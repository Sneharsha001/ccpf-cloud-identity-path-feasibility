"""Deterministic, fail-safe audit logging for LLM decision proposals.

The log records metadata and structured proposed actions only. It never stores
prompts or raw model responses, redacts common secret-bearing fields, and never
gives a logged action any authority.
"""

from __future__ import annotations

import copy
import json
import re
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping

SCHEMA_VERSION = "1.0"
_REDACTED = "<redacted>"
_SENSITIVE_KEYS = frozenset(
    {
        "password", "passwd", "secret", "clientsecret", "secretaccesskey",
        "awssecretaccesskey", "apikey", "accesstoken", "refreshtoken",
        "sessiontoken", "authorization", "bearer", "credential",
        "credentials", "privatekey", "privatekeypem", "clienttoken",
    }
)
_SECRET_PATTERNS = (
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
)


def _is_sensitive_key(key: Any) -> bool:
    normalized = re.sub(r"[^a-z0-9]", "", str(key).lower())
    return normalized in _SENSITIVE_KEYS


def _sanitize_string(value: str) -> str:
    sanitized = value
    for pattern in _SECRET_PATTERNS:
        sanitized = pattern.sub(_REDACTED, sanitized)
    return sanitized


def _stable_value(value: Any, depth: int = 0, key: Any = None) -> Any:
    """Convert values to deterministic JSON values and redact known secrets."""
    if key is not None and _is_sensitive_key(key):
        return _REDACTED
    if depth > 12:
        return "<max-depth>"
    if value is None or isinstance(value, bool) or isinstance(value, int):
        return value
    if isinstance(value, str):
        return _sanitize_string(value)
    if isinstance(value, float):
        return value if value == value and abs(value) != float("inf") else str(value)
    if isinstance(value, Mapping):
        items = sorted(value.items(), key=lambda item: str(item[0]))
        return {
            str(map_key): _stable_value(item, depth + 1, map_key)
            for map_key, item in items
        }
    if isinstance(value, (list, tuple)):
        return [_stable_value(item, depth + 1) for item in value]
    if isinstance(value, (set, frozenset)):
        normalized = [_stable_value(item, depth + 1) for item in value]
        return sorted(normalized, key=lambda item: _json(item))
    # Avoid repr(): it can contain memory addresses and non-deterministic text.
    return f"<{type(value).__module__}.{type(value).__qualname__}>"


def _json(value: Any) -> str:
    return json.dumps(
        _stable_value(value),
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )


@dataclass(frozen=True)
class DecisionEntry:
    """One LLM call or rejected proposal; this is an audit record, not authority."""

    schema_version: str
    decision_id: str
    call_index: int
    actor: str
    action_type: str
    input_refs: list[str] = field(default_factory=list)
    proposed_action: dict[str, Any] | None = None
    constraint_flags: list[str] = field(default_factory=list)
    outcome: str = "recorded"
    fallback_used: bool = False
    reason_code: str | None = None
    model: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return _stable_value(asdict(self))

    def to_json(self) -> str:
        return _json(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DecisionEntry":
        required = {
            "schema_version", "decision_id", "call_index", "actor", "action_type",
            "input_refs", "proposed_action", "constraint_flags", "outcome",
            "fallback_used", "reason_code", "model",
        }
        if not isinstance(data, Mapping):
            raise ValueError("Decision entry must be an object")
        missing = required.difference(data)
        if missing:
            raise ValueError(f"Missing decision fields: {', '.join(sorted(missing))}")
        if set(data) != required:
            raise ValueError("Unknown decision fields")
        if data["schema_version"] != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema version: {data['schema_version']!r}")
        if not isinstance(data["decision_id"], str) or not data["decision_id"]:
            raise ValueError("decision_id must be a non-empty string")
        if (
            isinstance(data["call_index"], bool)
            or not isinstance(data["call_index"], int)
            or data["call_index"] < 1
        ):
            raise ValueError("call_index must be a positive integer")
        for name in ("actor", "action_type"):
            if not isinstance(data[name], str) or not data[name]:
                raise ValueError(f"{name} must be a non-empty string")
        for name in ("input_refs", "constraint_flags"):
            if not isinstance(data[name], list) or any(
                not isinstance(item, str) for item in data[name]
            ):
                raise ValueError(f"{name} must be a list of strings")
        action = data["proposed_action"]
        if action is not None and not isinstance(action, dict):
            raise ValueError("proposed_action must be an object or null")
        if data["outcome"] not in {"recorded", "rejected"}:
            raise ValueError("outcome must be 'recorded' or 'rejected'")
        if not isinstance(data["fallback_used"], bool):
            raise ValueError("fallback_used must be a boolean")
        for name in ("reason_code", "model"):
            if data[name] is not None and not isinstance(data[name], str):
                raise ValueError(f"{name} must be a string or null")
        if data["decision_id"] != f"decision-{data['call_index']:06d}":
            raise ValueError("decision_id does not match call_index")
        return cls(
            schema_version=data["schema_version"],
            decision_id=data["decision_id"],
            call_index=data["call_index"],
            actor=data["actor"],
            action_type=data["action_type"],
            input_refs=list(data["input_refs"]),
            proposed_action=copy.deepcopy(action),
            constraint_flags=list(data["constraint_flags"]),
            outcome=data["outcome"],
            fallback_used=data["fallback_used"],
            reason_code=data["reason_code"],
            model=data["model"],
        )


class LLMDecisionLog:
    """Append-only in-memory log with optional deterministic JSONL persistence.

    Recording is fail-safe: normalization and persistence errors are contained
    so they cannot interrupt an engine decision. When a persisted file already
    exists, its entries are loaded so decision IDs continue across restarts.
    Use one writer per file; cross-process concurrent writers are not supported.
    """

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else None
        self._entries: list[DecisionEntry] = []
        self._lock = threading.RLock()
        self._persistence_failures = 0
        if self.path is not None and self.path.is_file():
            self._entries = self.read_jsonl(self.path)

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def __iter__(self) -> Iterator[DecisionEntry]:
        return iter(self.entries)

    @property
    def entries(self) -> list[DecisionEntry]:
        with self._lock:
            return copy.deepcopy(self._entries)

    @property
    def persistence_failures(self) -> int:
        with self._lock:
            return self._persistence_failures

    def _next_identity(self) -> tuple[int, str]:
        call_index = max((entry.call_index for entry in self._entries), default=0) + 1
        return call_index, f"decision-{call_index:06d}"

    def _append(self, entry: DecisionEntry) -> DecisionEntry:
        stored = copy.deepcopy(entry)
        self._entries.append(stored)
        if self.path is not None:
            try:
                with self.path.open("a", encoding="utf-8", newline="\n") as stream:
                    stream.write(stored.to_json() + "\n")
            except Exception:
                self._persistence_failures += 1
        return copy.deepcopy(stored)

    def record(
        self,
        *,
        actor: str = "llm",
        action_type: str = "proposal",
        input_refs: Iterable[str] | None = None,
        proposed_action: Mapping[str, Any] | None = None,
        constraint_flags: Iterable[str] | None = None,
        outcome: str = "recorded",
        fallback_used: bool = False,
        reason_code: str | None = None,
        model: str | None = None,
    ) -> DecisionEntry:
        """Record a call without raising normalization or persistence errors."""
        with self._lock:
            call_index, decision_id = self._next_identity()
            try:
                action = (
                    copy.deepcopy(dict(proposed_action))
                    if proposed_action is not None else None
                )
                entry = DecisionEntry(
                    schema_version=SCHEMA_VERSION,
                    decision_id=decision_id,
                    call_index=call_index,
                    actor=str(actor),
                    action_type=str(action_type),
                    input_refs=[str(ref) for ref in (input_refs or ())],
                    proposed_action=action,
                    constraint_flags=[str(flag) for flag in (constraint_flags or ())],
                    outcome=str(outcome),
                    fallback_used=fallback_used,
                    reason_code=reason_code,
                    model=model,
                )
                entry = DecisionEntry.from_dict(entry.to_dict())
            except Exception:
                entry = DecisionEntry(
                    schema_version=SCHEMA_VERSION,
                    decision_id=decision_id,
                    call_index=call_index,
                    actor="llm",
                    action_type="proposal",
                    outcome="recorded",
                    reason_code="LOG_NORMALIZATION_FALLBACK",
                )
            return self._append(entry)

    def reject(
        self,
        reason_code: str,
        *,
        proposed_action: Mapping[str, Any] | None = None,
        actor: str = "llm",
        action_type: str = "proposal",
        input_refs: Iterable[str] | None = None,
        constraint_flags: Iterable[str] | None = None,
        model: str | None = None,
    ) -> DecisionEntry:
        """Record a fail-closed rejection and deterministic fallback use."""
        return self.record(
            actor=actor,
            action_type=action_type,
            input_refs=input_refs,
            proposed_action=proposed_action,
            constraint_flags=constraint_flags,
            outcome="rejected",
            fallback_used=True,
            reason_code=str(reason_code),
            model=model,
        )

    def to_jsonl(self) -> str:
        with self._lock:
            snapshot = copy.deepcopy(self._entries)
        return "".join(entry.to_json() + "\n" for entry in snapshot)

    def write_jsonl(self, path: str | Path) -> None:
        """Write a snapshot; explicit export may report I/O errors."""
        Path(path).write_text(self.to_jsonl(), encoding="utf-8", newline="\n")

    @staticmethod
    def read_jsonl(path: str | Path) -> list[DecisionEntry]:
        entries: list[DecisionEntry] = []
        decision_ids: set[str] = set()
        call_indices: set[int] = set()
        with Path(path).open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                    if not isinstance(value, dict):
                        raise ValueError("Entry must be a JSON object")
                    entry = DecisionEntry.from_dict(value)
                    if entry.decision_id in decision_ids:
                        raise ValueError("Duplicate decision_id")
                    if entry.call_index in call_indices:
                        raise ValueError("Duplicate call_index")
                    decision_ids.add(entry.decision_id)
                    call_indices.add(entry.call_index)
                    entries.append(entry)
                except (ValueError, TypeError, json.JSONDecodeError) as exc:
                    raise ValueError(f"Invalid decision log at line {line_number}: {exc}") from exc
        return entries

    load = read_jsonl

    def summary(self) -> dict[str, Any]:
        return summarize_entries(self.entries)


def summarize_entries(entries: Iterable[DecisionEntry]) -> dict[str, Any]:
    """Return a stable, JSON-serializable summary for CLI and automation."""
    materialized = list(entries)
    reasons: dict[str, int] = {}
    action_types: dict[str, int] = {}
    models: dict[str, int] = {}
    for entry in materialized:
        if entry.reason_code is not None:
            reasons[entry.reason_code] = reasons.get(entry.reason_code, 0) + 1
        action_types[entry.action_type] = action_types.get(entry.action_type, 0) + 1
        model = entry.model or "unspecified"
        models[model] = models.get(model, 0) + 1
    rejected = sum(entry.outcome == "rejected" for entry in materialized)
    return {
        "schema_version": SCHEMA_VERSION,
        "total": len(materialized),
        "recorded": len(materialized) - rejected,
        "rejected": rejected,
        "fallback_used": sum(entry.fallback_used for entry in materialized),
        "by_reason_code": dict(sorted(reasons.items())),
        "by_action_type": dict(sorted(action_types.items())),
        "by_model": dict(sorted(models.items())),
    }


__all__ = [
    "SCHEMA_VERSION",
    "DecisionEntry",
    "LLMDecisionLog",
    "summarize_entries",
]
