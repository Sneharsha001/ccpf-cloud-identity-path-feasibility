# LLM Decision Logging — Independent Review and Correction Report

**Review date:** 2026-11-01  
**Reviewed archive:** `ARF-RT-TEMPORAL-LLM-decision-logging.zip`  
**Review disposition:** **ACCEPT WITH CORRECTIONS**  
**Scope:** Priority 1 — LLM decision logging, budget enforcement, proposal validation, CLI summary, tests, and compatibility with the passive CCPF integration.

## 1. Executive result

The archive contains a useful provider-agnostic LLM proposal adapter, structured JSONL decision logging, call/token-reservation accounting, a fail-closed action-envelope guard, a decision-log CLI, and a dedicated test module.

The original implementation was not ready for unconditional acceptance. Inspection identified several correctness and safety issues. The reviewed copy has been corrected in the relevant modules and expanded with regression tests.

The current reviewed implementation:

- Keeps LLM proposals separate from ARF-RT engine execution; the adapter does not import or invoke the search engine, CCPF evaluator, or `search_top_k`.
- Requires an explicit caller-supplied token reservation before making an LLM call.
- Makes budget acquisition atomic within a process and returns an unambiguous call-budget or token-budget rejection reason.
- Continues decision IDs from an existing JSONL file after restart and rejects duplicate IDs/indexes while reading.
- Deep-copies stored and returned audit entries so nested caller mutations cannot rewrite in-memory history.
- Redacts common secret-bearing field names and several common token formats in serialized log content.
- Restricts the default action allowlist to advisory labels and does not allow `prune`, `skip`, `select`, `rank`, `stop`, or `terminate` by default.
- Rejects non-JSON values, non-finite floats, and over-depth action arguments.
- Tracks persistence failures in memory instead of silently losing that fact.

**Disposition is ACCEPT WITH CORRECTIONS rather than unconditional ACCEPT** because the full Hypothesis-dependent suite could not be run in this review environment, the archive does not include packaging/dependency metadata, and the adapter is not wired to a concrete application/gateway call site in this repository.

## 2. Files inspected

Primary implementation:

- `arf_rt/temporal/decision_log.py`
- `arf_rt/temporal/budget.py`
- `arf_rt/temporal/guard.py`
- `arf_rt/adapters/llm.py`
- `runtime_cli.py`
- `arf_rt/temporal/__init__.py`

Tests:

- `tests/unit/test_decision_log.py`

Integration-boundary checks:

- `arf_rt/ccpf_bridge.py`
- `research/ccpf/rdce.py`
- Repository references to `LLMDecisionRuntime`, `LLMBudget`, `LLMDecisionLog`, and `decision-log`.

Also inspected `.gitignore`, `pytest.ini`, `.github/workflows/ci.yml`, README installation instructions, archive paths, and a limited credential-pattern scan.

The original pre-feature ZIP was not supplied, so a byte-for-byte comparison against the original project could not be performed. The review identifies the relevant feature files and repository call sites present in the supplied archive; it does not claim a complete before/after diff.

## 3. Findings in the received implementation and corrections made

### 3.1 Token-budget bypass when the estimate was omitted

**Original finding:** `LLMDecisionRuntime.propose(..., tokens=0)` defaulted to zero token usage. A caller could omit the argument and make repeated calls without consuming the configured token budget.

**Correction:** `tokens` now defaults to `None`. A call without an explicit token reservation is rejected as `TOKEN_ESTIMATE_REQUIRED` before invoking the LLM client. The caller must provide a reservation for each request.

**Important limitation:** This is an estimate/reservation supplied by the caller. The adapter does not obtain actual provider-reported token usage or independently tokenize the prompt/response. A caller can still under-estimate unless a trustworthy provider-specific estimator or usage reconciliation is supplied.

### 3.2 Budget concurrency race

**Original finding:** `LLMBudget` mutated counters without synchronization. Concurrent requests sharing a budget could race and exceed the configured call or token limits. The runtime also checked call availability separately from acquiring the budget, creating a race in rejection-reason selection.

**Correction:** Budget operations now use a reentrant lock. `acquire_with_reason()` atomically charges the call first, then the token reservation, and returns a stable reason code. The runtime uses this atomic operation directly.

### 3.3 Decision IDs restarted when an existing log was reopened

**Original finding:** A new `LLMDecisionLog(path)` started with an empty in-memory list even if the JSONL file already contained records. Subsequent writes could reuse `decision-000001` and `call_index=1`.

**Correction:** An existing regular JSONL file is read at initialization. New IDs use the greatest existing call index plus one. The reader rejects duplicate IDs/indexes, unsupported schema versions, invalid field types, and malformed records.

**Concurrency limitation:** The implementation supports a single writer per JSONL path. Cross-process concurrent writers are not coordinated and should not share one file until a file-locking/coordination mechanism is added.

### 3.4 Nested audit-entry mutation

**Original finding:** Frozen dataclasses did not make nested lists/dictionaries immutable. The `entries` property and `record()` return values could expose references to the internal data, allowing later mutation of the in-memory audit record.

**Correction:** The log now deep-copies entries on storage and when returning snapshots or record results. A regression test exercises mutation through both the original input and returned/exposed objects.

### 3.5 Sensitive fields in proposed action arguments

**Original finding:** Prompts and raw model responses were excluded, but arbitrary proposed-action arguments could still persist values under fields such as `password`, `aws_secret_access_key`, or `authorization`.

**Correction:** Structured serialization now redacts common secret-bearing key names and common bearer/AWS/GitHub/OpenAI token patterns.

**Security limitation:** This is targeted redaction, not complete secret discovery or DLP. Arbitrary secrets placed in unrecognized fields or free-form text may still be logged. Callers must avoid placing credentials or sensitive personal data in `input_refs`, action metadata, or custom fields. The JSONL file is not encrypted or cryptographically tamper-evident by this implementation.

### 3.6 Action validation and Mode B boundary

**Original finding:** The original default allowlist included path-control labels such as `prune`, `skip`, `select`, `rank`, `stop`, and `terminate`. Although the adapter did not execute actions, accepting those labels by default made the boundary less clear while Mode B was not authorized. The guard also made only a shallow copy of nested action arguments.

**Correction:** The default allowlist now contains only advisory-oriented labels: `annotate`, `classify`, `summarize`, `noop`, and `no_op`. Nested values are validated as bounded-depth JSON-compatible values and deep-copied before return. Path-control action names are not accepted by default.

A caller can still explicitly supply a custom action allowlist. A custom allowlist must not be used to enable Mode B or execute path pruning without the separate formal gates and researcher authorization.

### 3.7 Runtime response-validation failure handling

**Original finding:** LLM invocation exceptions were contained, but exceptions raised while extracting/parsing/validating an unusual response object could escape the runtime wrapper.

**Correction:** Response extraction and guard evaluation are now contained and recorded as `ACTION_VALIDATION_FAILED`.

### 3.8 Persistence failure transparency

**Original finding:** Persistence errors were swallowed by design and not counted.

**Correction:** Recording remains non-throwing, but the log exposes an in-memory `persistence_failures` counter. This counter is not durable when the log itself cannot be persisted; the caller should monitor it and surface it through its operational telemetry.

## 4. Current implementation behavior

### Decision logging

- JSONL schema version: `1.0`.
- Prompts and raw model responses are not serialized by the adapter.
- Structured proposals, metadata, rejection codes, fallback state, model label, and input references are recorded subject to key/pattern redaction.
- Existing log files are loaded at construction so single-process restart IDs continue.
- CLI summary is read-only; `runtime_cli.py decision-log` summarizes an existing JSONL file in human or JSON form.

### Budget behavior

- Default limits: 50 calls and 100,000 reserved tokens.
- Call charge occurs before token-reservation validation, as documented.
- A token-reservation rejection consumes one call but does not consume tokens.
- No-token-estimate calls are rejected before call acquisition.
- Token limits enforce supplied reservations, not actual provider billing usage.

### Action behavior

- Canonical envelope: exactly `{"action": <string>, "args": <object>}`.
- Unknown/malformed action envelopes are rejected.
- Default accepted labels are advisory-only.
- The guard returns a proposal; it does not execute the proposal.
- No CCPF or ARF-RT search/evaluator execution path was found invoking this adapter in the supplied repository. This is a reusable adapter component, not evidence of a fully wired OmniNode or cloud-model gateway integration.

## 5. CCPF/ARF-RT compatibility

The adapter module imports the budget, decision log, and rejection guard. It does not import `arf_rt.engine`, does not reference `TemporalEvaluator`, does not call `search_top_k`, and does not call `evaluator.evaluate`.

Repository-wide references found the adapter, package exports, decision-log CLI, and tests, but no engine/CCPF production call site. Therefore:

- The supplied feature does not itself mutate ARF-RT or CCPF engine results.
- The reviewed implementation does not activate Mode B.
- A future integration caller must treat returned values as untrusted proposals and must not execute path-control actions under the current authorization state.
- Baseline-versus-Mode-A invariance remains a separate test obligation; this review did not prove all CCPF invariants from the decision-log tests alone.

## 6. Test results in this review environment

Environment:

- Python `3.13.5`
- pytest `9.0.2`

Results:

| Command | Result |
|---|---:|
| `python -m pytest tests/unit/test_decision_log.py -q` | **34 passed** |
| `python -m pytest tests/ --ignore=tests/research/test_rdce_property_based.py -q` | **676 passed** |
| `python -m compileall -q arf_rt research runtime_cli.py tests` | Passed |
| `python -m pytest tests/ -q` | **Could not collect**: `hypothesis` is not installed in this environment |

An attempt to install `hypothesis==6.170.12` failed because package-index DNS/network access was unavailable. Therefore, the full Hypothesis-dependent suite has not been independently rerun in this review environment.

The 676 passing count excludes `tests/research/test_rdce_property_based.py`; it must not be presented as the complete suite. The 34 decision-logging tests include the original tests plus 12 additional regression tests added during this review.

## 7. Security and archive checks

- No `.env`, `.pem`, private-key, or common credential-file path was present in the archive scan.
- A limited pattern scan found no AWS access-key IDs, common GitHub/OpenAI token formats, private-key headers, or generic quoted credential assignments.
- This is not a guarantee that every secret is absent. Review any user-provided action fields and references before storing real operational data.
- The archive included Python/pytest cache artifacts; the reviewed output archive excludes `__pycache__`, `.pytest_cache`, `.hypothesis`, and bytecode files.
- The implementation does not encrypt JSONL records or make them tamper-evident.

## 8. Integration and packaging gaps

1. No concrete OmniNode/OmniRoute gateway client setup or production call site is included. `LLMDecisionRuntime` accepts a generic callable/client exposing `complete`, `generate`, `invoke`, or `call`; a provider-specific adapter and application wiring remain separate work.
2. Token reservations must be supplied by the caller. No tokenizer or actual provider usage reconciliation is included.
3. One writer per decision-log file is supported; cross-process writers are not coordinated.
4. The archive has no `pyproject.toml`, `setup.py`, `setup.cfg`, or `requirements*.txt`, although the README and CI workflow refer to editable installation (`pip install -e .`). This packaging/dependency reproducibility discrepancy was not changed in this targeted feature review.
5. A hard-coded Windows path remains in `pytest.ini`; portable environments may need a relative `pythonpath` configuration. This was not changed because it is outside the decision-logging feature.

## 9. Files modified during this review

- `arf_rt/temporal/budget.py`
- `arf_rt/temporal/decision_log.py`
- `arf_rt/temporal/guard.py`
- `arf_rt/adapters/llm.py`
- `tests/unit/test_decision_log.py`
- `docs/LLM_DECISION_LOGGING_REVIEW.md`

No CCPF evaluator, search, scoring, ranking, path-ordering, or protected baseline code was modified.

## 10. Final recommendation

**ACCEPT WITH CORRECTIONS** for the standalone LLM decision-logging component in the reviewed archive.

Before integrating this archive into the primary research workspace:

1. Run the complete test suite in the intended Python 3.12 environment with Hypothesis installed.
2. Verify all CCPF/ARF-RT invariants against the primary workspace after integration.
3. Wire a concrete gateway client only if LLM calls are actually required; keep the returned action advisory and non-executable under the current Mode B authorization state.
4. Document the token estimator/reservation used by the gateway integration.
5. Keep decision logs free of credentials and sensitive free-form content.

This review does **not** establish O1–O8 formal proof completion, does not authorize Mode B, and does not independently certify production deployment. The remaining formal research work (O3 Claims 2–3, O2 induction, O6 admissibility, O7 C1–C5, and the applicable proof-review gates) can proceed independently in the research workspace.

---

## Addendum A — Full-suite verification in the continuation environment (2026-11-01)

The two limitations recorded in §6 of this review are now closed:

1. **Hypothesis-dependent suite executed.** The review environment could not install Hypothesis; the continuation environment (Linux, Python 3.12, pytest 9.2.0, Hypothesis 6.170.14) ran the complete suite:

   | Command | Result |
   |---|---|
   | `python -m pytest tests/ --collect-only -q` | **696 collected** (176 research, 506 unit, 13 golden, 1 integration) |
   | `python -m pytest tests/unit/test_decision_log.py -q` | **34 passed** |
   | `python -m pytest tests/ -q` | **696 passed, 0 failed** in ~26 s |

   The 696 total reconciles exactly: 662 pre-feature tests + 34 corrected decision-logging tests. See `docs/RESEARCH_CONTINUATION_BASELINE.md` §2 for the full reconciliation.

2. **Feature behavior re-confirmed against the live code.** Deterministic JSONL records with schema version `1.0`; stable `decision-{call_index:06d}` IDs continued across restarts; rejection logging with deterministic fallback; thread-safe atomic call-first budget charging; `TOKEN_ESTIMATE_REQUIRED` fail-closed rejection; secret redaction (key names and Bearer/AWS/GitHub/OpenAI patterns); deep-copy mutation protection of stored and returned entries; persistence-failure counter; read-only `runtime_cli.py decision-log` summaries.

3. **Non-interference re-confirmed.** The feature modules (`arf_rt/temporal/decision_log.py`, `budget.py`, `guard.py`, `arf_rt/adapters/llm.py`, `runtime_cli.py`) contain no import of the search engine, the CCPF evaluator, or `search_top_k`, and no code path that can alter CCPF verdicts, Bayesian scores, candidate ordering, path IDs, or tie-breaking. The default guard allowlist remains advisory-only. Mode B remains unimplemented and disabled.

The reviewed implementation was **not modified** during this continuation (project restriction 14). The open items in §8 (packaging metadata, single-writer limitation, caller-supplied token estimates) remain open and are unchanged.
