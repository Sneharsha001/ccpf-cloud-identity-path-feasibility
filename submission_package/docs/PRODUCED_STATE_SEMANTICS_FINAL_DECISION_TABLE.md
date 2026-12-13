# ProducedStateModification — Final Decision Table (Post-Conflict-Resolution)

**Date:** 2026-11-02  
**Source:** Researcher Decision Table + Conflict Resolution (2026-11-02)  
**Status:** AWAITING FINAL APPROVAL  

---

## Compact Decision Summary

| # | Decision Point | Final Status | Key Resolution |
|---|----------------|--------------|----------------|
| 1 | SET semantics | ✅ **APPROVED** | Post-transition, explicit scope, key-local. No change. |
| 2 | CLEAR = ABSENT marker | ✅ **APPROVED** | Key-local, explicit absence. No change. |
| 3 | CLEAR + Null | ✅ **APPROVED** | ABSENT+Null=true→SAT; ABSENT+Null=false→UNSAT; others→UNKNOWN. No change. |
| 4 | RESET = generation boundary | ✅ **RESOLVED** | **Historical constraints preserved:** RESET never erases earlier contradiction or makes UNSAT prefix SAT. Pre-reset constraints remain binding on pre-reset history. |
| 5 | RESET target: KEY vs SCOPE | ✅ **RESOLVED** | **Explicit registry coverage:** SCOPE reset affects exactly the registered keys in that scope. Unmodeled keys never silently affected. |
| 6 | RESET initializer mandatory | ✅ **APPROVED** | Every RESET requires `attributes.initializer` from closed enum. Missing/invalid → UNKNOWN. |
| 7 | Explicit `scope` field required | ✅ **APPROVED** | Mandatory `scope: ContextScope` field added to schema. Missing/invalid → UNKNOWN. |
| 8 | Key restrictions per scope | ✅ **RESOLVED** | **Two-tier registry + corrected scopes:** `aws:RequestTag/*` → REQUEST (was SESSION). Closed `(scope, key, operator)` registry. Cross-scope → UNKNOWN. **REQUEST `aws:RequestTag/*` + `StringEquals` classified as intentional Safe Fragment extension (Option A) — requires contract amendment.** |
| 9 | ABSENT vs UNCONSTRAINED | ✅ **RESOLVED** | **Three states distinct, Null semantics fixed:** PRESENT, ABSENT (CLEARed), UNCONSTRAINED (never mentioned). Null(true) on UNCONSTRAINED → UNKNOWN; Null(false) on UNCONSTRAINED → UNKNOWN. ABSENT: Null(true)→SAT, Null(false)→UNSAT. Other operators → UNKNOWN on both. |
| 10 | Post-transition evaluation order | ✅ **APPROVED** | Transition → check requirements → apply produced atomically. SET does not affect current hop's requirements. |
| 11 | RESET initializer sources | ✅ **RESOLVED** | **Closed typed enum + CONFIG RESET removed:** `NEW_SESSION_ATTRIBUTES`, `TARGET_ROLE_ATTRIBUTES`, `NETWORK_EXECUTION_ORIGIN`. `CALLER_SUPPLIED_PARAMETER` removed. CONFIG RESET → UNKNOWN. |
| 12 | Built-in boundaries vs explicit RESET | ✅ **RESOLVED** | **Contract boundaries preserved:** AssumeRole → SESSION+PRINCIPAL reset; PIVOT_TRANSITION → REQUEST SourceIp reset. Explicit RESET on built-in boundary → UNKNOWN. IDENTITY_DERIVATION no boundary; no automatic REQUEST persistence; transfers specific value `Σ_{h+1}[V] := Produced(h)[V]`; REQUEST carry per StaticOrigin/PIVOT only. |
| 13 | Duplicate write conflict | ✅ **RESOLVED** | **Idempotent SET defined, no SET+RESET exception:** Identical SET idempotent; conflicting SET → UNKNOWN. SET+RESET → UNKNOWN (no exception). Multiple CLEAR idempotent. Multiple RESET → UNKNOWN. |
| 14 | CLEAR/RESET carry behavior | ✅ **RESOLVED** | **Strict O2 lifecycle per key:** ABSENT carries STD/PIVOT; cleared at AssumeRole/IDENTITY_DERIVATION (scope reset). RESET generation persists until next RESET or built-in boundary. CONFIG never carries. |
| 15 | RESET blocks EQUAL/static-origin | ✅ **RESOLVED** | **Generation boundary severs linkage, scenario assumptions respected:** EQUAL/static-origin cannot link across RESET. Generic RESET cannot override `static_origin_assumption`; only PIVOT_TRANSITION with `NETWORK_EXECUTION_ORIGIN` may. |
| 16 | CONFIG RESET = UNKNOWN | ✅ **APPROVED** | CONFIG hop-local, no generations. RESET(CONFIG, ...) → UNKNOWN. `CALLER_SUPPLIED_PARAMETER` removed. **Caller-supplied CONFIG modeled as hop-local per-hop input, not post-transition SET. Evaluation sequence: incoming state → load caller CONFIG → apply transition → merge caller CONFIG → evaluate requirements → apply produced.** |
| 17 | Witness construction | ✅ **RESOLVED** | **Structured schema + explicit ABSENT + generation identity:** ABSENT marked `{"__state":"ABSENT"}`. RESET shows post-reset with `gen`/`initializer`. Pre+post when needed. Structured array schema. |
| 18 | CONFIG Input Semantics | ✅ **RESOLVED** | **Separate typed per-hop caller-input representation:** Distinguishes expected values (ContextPredicate.values) from actual caller-supplied values (HopCallerInputs). Evaluation sequence: incoming state → load caller CONFIG → apply transition → merge caller CONFIG → evaluate requirements → apply produced. |
| 19 | IDENTITY_DERIVATION REQUEST Lifecycle | ✅ **RESOLVED** | **No scope boundary; no automatic REQUEST persistence:** StaticOrigin/PIVOT rules preserved; explicit value transfers only. |
| 20 | REQUEST StringEquals Extension | ✅ **CLASSIFIED (Option A)** | **Intentional Safe Fragment extension:** `REQUEST` + `aws:RequestTag/*` + `StringEquals` added to Tier 2. Requires normative contract amendment and new O1/O2 regression validation. |

---

## Schema Change Summary

| Change | Location | Impact |
|--------|----------|--------|
| Add `scope: ContextScope` | `ProducedStateModification` | Mandatory field |
| Add `attributes.initializer` (enum) | RESET only | Mandatory for RESET |
| Add `attributes.target` (enum) | RESET only | Mandatory for RESET |
| `value` ignored for CLEAR/RESET | Schema | Non-empty → UNKNOWN |
| Two-tier `(scope, key, operator)` registry | New artifact | Validates all operations |

---

## Compatibility Notes

| Existing Behavior | New Specification | Compatibility |
|-------------------|-------------------|---------------|
| SET implemented | Unchanged | ✅ Fully compatible |
| CLEAR/RESET return UNKNOWN | Now have semantics | ✅ Backward compatible (was UNKNOWN, now defined) |
| No scope field | Now mandatory | ⚠️ **Breaking** — fixtures must add `scope` |
| `aws:RequestTag/*` in SESSION | Now in REQUEST | ⚠️ **Fix** — was incorrect |
| No ABSENT state | Formal ABSENT state | ✅ New formal concept |
| No generation concept | RESET = generation | ✅ New formal concept |
| Witness = flat dict | Structured array + `__state`/`gen` markers | ⚠️ **Extended** — backward readable |

---

## Test Coverage Required Before Implementation

| Category | Tests |
|----------|-------|
| SET | Existing 69,560 O2 instances + existing regression tests |
| CLEAR + Null | CLEAR+Null=true→SAT; CLEAR+Null=false→UNSAT; CLEAR+StringEquals→UNKNOWN |
| CLEAR carry | ABSENT carries STD/PIVOT; cleared at AssumeRole/IDENTITY_DERIVATION |
| RESET initializer | Missing/invalid → UNKNOWN; valid enum → accepted |
| RESET target | SCOPE = registered keys only; KEY = single key |
| RESET boundary | Blocks EQUAL/static-origin; but PIVOT_TRANSITION permitted |
| RESET + SET same key | Conflicting → UNKNOWN (no exception) |
| Scope corrections | `aws:RequestTag/*` validated as REQUEST scope |
| ABSENT vs UNCONSTRAINED | Null(true) UNKNOWN on UNCONSTRAINED; Null(false) UNKNOWN on UNCONSTRAINED. ABSENT: Null(true)→SAT, Null(false)→UNSAT. |
| Witness format | Structured array + `__state`/`gen`/`initializer` markers |
| IDENTITY_DERIVATION | No scope boundary; transfers produced value; missing→UNKNOWN |
| CONFIG RESET | UNKNOWN; `CALLER_SUPPLIED_PARAMETER` removed |
| Duplicate writes | Identical SET idempotent; all conflicts→UNKNOWN |
| **CONFIG Input Semantics** | Actual matches→SAT; conflicts→UNSAT; missing→UNKNOWN; invalid→UNKNOWN; hop-local; no carry |
| **IDENTITY_DERIVATION REQUEST** | REQUEST follows StaticOrigin/PIVOT only; no auto-persistence |
| **REQUEST StringEquals Extension** | Tier 2: `REQUEST` + `aws:RequestTag/*` + `StringEquals` → SAT/UNSAT |

---

## Final Researcher Decisions on Previously Unresolved Questions

| # | Question | Researcher Decision | Implementation Status |
|---|----------|---------------------|----------------------|
| 1 | Empty `StringEquals` `[""]` | **Keep unsupported → UNKNOWN** | Implemented: empty value → UNKNOWN |
| 2 | `aws:UserAgent` `StringEquals` | **Tier 1 only → UNKNOWN** | Implemented: UserAgent → UNKNOWN in Tier 2 |
| 3 | `DateGreaterThan`/`DateLessThan` for `aws:CurrentTime` | **Keep unsupported → UNKNOWN** | Implemented: date operators → UNKNOWN |
| 4 | `aws:SessionDuration` in registry | **Keep outside registry → UNKNOWN** | Implemented: SessionDuration → UNKNOWN |
| 5 | Structured witness schema | **Versioned structured witness with flat compatibility** | Implemented: v1 structured array + flat dict compatibility layer |
| 6 | RESET(SCOPE) partial initialization | **Require complete initialization of all registered keys** | Implemented: partial → UNKNOWN |
| 7 | CONFIG Input Semantics | **Typed per-hop caller-input representation; evaluation sequence corrected** | Implemented: separate expected/actual values; missing/invalid→UNKNOWN |
| 8 | IDENTITY_DERIVATION REQUEST Lifecycle | **No scope boundary; no auto REQUEST persistence; StaticOrigin/PIVOT only** | Implemented: REQUEST follows StaticOrigin/PIVOT; explicit transfers only |
| 9 | REQUEST StringEquals Extension | **Intentional Safe Fragment extension (Option A)** | Implemented: Tier 2 registry updated; contract amendment required |

---

## Approval Request

**Please confirm FINAL APPROVAL of this decision table, the revised specification (`PRODUCED_STATE_SEMANTICS_REVISED_SPEC.md`), and the new `CCPF_CONFIG_INPUT_SEMANTICS.md`.**

**Final Gate Requirements Addressed:**
1. **CONFIG Input Semantics** — Separate typed per-hop caller-input representation with explicit evaluation sequence
2. **IDENTITY_DERIVATION REQUEST Lifecycle** — No scope boundary; no automatic REQUEST persistence; StaticOrigin/PIVOT preserved; explicit transfers only
3. **REQUEST StringEquals Extension** — Classified as **Option A: Intentional Safe Fragment extension** (requires contract amendment)

Upon your final approval:
1. I will update `CCPF_EVALUATOR_CONTRACT.md` with the revised semantics (including CONFIG input, IDENTITY_DERIVATION lifecycle, REQUEST StringEquals extension)
2. Implement CLEAR/RESET in RDCE with regression tests
3. Extend O1/O2/O3 validators
4. Re-run complete test suites
5. Keep Mode B DISABLED and NOT AUTHORIZED

**No production code changes until your explicit final approval.**

---

**Final Approval:** ☐ YES — Proceed with contract update and implementation  
**Signature/Date:** _________________________