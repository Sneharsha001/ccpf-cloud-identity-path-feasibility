# CCPF Phase 4: RESET Limitations

**Version:** 1.0  
**Date:** 2026-11-04

---

## Overview

This document catalogs the known limitations, unsupported features, and unresolved ambiguities in the Phase 4.1 RESET implementation.

---

## 1. Explicitly Unsupported Features

### 1.1 `aws:CurrentTime` — Not Implemented

| Aspect | Status |
|---|---|
| Registry Entry | Not in RESET_REGISTRY |
| Initializer Source | Not defined |
| System Clock Integration | Not implemented |
| DateTime Operators | Not implemented (`DateGreaterThan`, `DateLessThan`) |
| Inferred Time Initialization | Not implemented |

**Rationale**: `aws:CurrentTime` requires system clock access and DateTime comparison operators which are out of scope for Phase 4.1. The evaluator operates on static context constraints without temporal reasoning.

**Workaround**: Use static time bounds via `aws:CurrentTime` in caller CONFIG or policy conditions with static timestamps.

**Future**: Phase 4.3+ may add system clock integration and DateTime operators.

---

### 1.2 SCOPE-Level RESET Limitations

| Scope | Supported | Missing |
|---|---|---|
| SESSION | ✅ `aws:SessionTag/*`, `aws:SessionIssuer` | — |
| REQUEST | ✅ `aws:UserAgent` | — |
| PRINCIPAL | ⚠️ `aws:PrincipalArn` only | `aws:PrincipalTag/*` no RESET initializer |
| CONFIG | ❌ | `sts:ExternalId` uses SET/CLEAR only |

**Principal Scope Gap**: `aws:PrincipalTag/*` exists in TIER2_REGISTRY with StringEquals/Null but has no RESET initializer in RESET_REGISTRY. SCOPE-level RESET on `principal` returns UNKNOWN.

**CONFIG Scope Gap**: `sts:ExternalId` supports SET/CLEAR only; no RESET initializer defined.

---

## 2. Unsupported Initializer Sources

| Initializer Source | Status | Affected Keys |
|---|---|---|
| `NEW_SESSION_ATTRIBUTES` | ✅ Implemented | `aws:SessionTag/*`, `aws:SessionIssuer` |
| `TARGET_ROLE_ATTRIBUTES` | ✅ Implemented | `aws:PrincipalArn` |
| `NETWORK_EXECUTION_ORIGIN` | ✅ Implemented | `aws:UserAgent` |
| `SYSTEM_CLOCK` | ❌ Not implemented | `aws:CurrentTime` |
| `POLICY_EVALUATION_TIME` | ❌ Not implemented | — |

---

## 3. Unsupported Operators for RESET

| Operator | Supported for RESET? |
|---|---|
| StringEquals | ✅ |
| StringLike | ❌ (wildcards not supported) |
| IpAddress | ❌ |
| NotIpAddress | ❌ |
| Bool | ❌ (Bool has no RESET initializer) |
| Null | ❌ (Null has no RESET initializer) |
| NumericEquals | ❌ (not in safe fragment) |
| DateGreaterThan | ❌ (requires CurrentTime) |
| DateLessThan | ❌ (requires CurrentTime) |

**Note**: RESET only initializes keys; constraint evaluation uses existing operators.

---

## 4. Unresolved Ambiguities

### 4.1 Principal Scope Tag RESET

| Issue | Details |
|---|---|
| **Key** | `aws:PrincipalTag/*` |
| **Current Support** | StringEquals, Null in TIER2_REGISTRY |
| **Missing** | RESET initializer in RESET_REGISTRY |
| **Impact** | SCOPE-level RESET on `principal` fails; KEY-level RESET on `aws:PrincipalTag/*` returns UNKNOWN |
| **Resolution** | Add `TARGET_ROLE_ATTRIBUTES` initializer for `aws:PrincipalTag/*` in Phase 4.2 |

### 4.2 CurrentTime RESET

| Aspect | Status |
|---|---|
| Registry Entry | Not in RESET_REGISTRY |
| Initializer Source | Not defined (`SYSTEM_CLOCK`?) |
| Operators | Requires `DateGreaterThan`, `DateLessThan` |
| Dependencies | System clock access; DateTime operators |
| Blockers | No system clock access in evaluator; no DateTime operators |

### 4.3 SCOPE-Level RESET for CONFIG Scope

| Aspect | Status |
|---|---|
| **Scope** | CONFIG |
| **Keys** | `sts:ExternalId` only |
| **Current Support** | SET, CLEAR only |
| **RESET Support** | Not implemented |
| **Use Case** | Reset ExternalId across role assumptions |

---

## 5. Deferred to Phase 4.2+

| Feature | Blocker |
|---|---|
| Structured RESET witness generation | Requires witness format extension |
| Property-based RESET tests | Requires Hypothesis strategies for RESET metadata |
| Generation isolation property tests | Requires test infrastructure |
| Atomicity property tests | Requires test infrastructure |
| SCOPE RESET for `principal` with `aws:PrincipalTag/*` | Missing initializer |
| `aws:CurrentTime` RESET | System clock + DateTime operators |
| RESET interaction with PIVOT transitions | Complex state interaction |
| RESET interaction with EQUAL linkage | Complex state interaction |
| RESET witness provenance format | Format specification needed |

---

## 6. Known Behavioral Edge Cases

| Scenario | Current Behavior | Spec Compliance |
|---|---|---|
| RESET on UNCONSTRAINED key with valid provenance | Returns PRESENT (generation++) | ✅ Correct |
| RESET on ABSENT key with valid provenance | Returns PRESENT (generation++) | ✅ Correct |
| RESET on PRESENT key | Increments generation, updates value | ✅ Correct |
| RESET with missing provenance value | Returns UNKNOWN | ✅ Correct |
| RESET with mismatched initializer | Returns UNKNOWN | ✅ Correct |
| RESET on unsupported key | Returns UNKNOWN | ✅ Correct |
| SCOPE RESET with incomplete provenance | Returns UNKNOWN | ✅ Correct |
| RESET + SET conflict | UNKNOWN (no partial state) | ✅ Correct |
| RESET + CLEAR conflict | UNKNOWN | ✅ Correct |
| RESET + RESET conflict | UNKNOWN | ✅ Correct |
| RESET across AssumeRole boundary | Carries session keys | ✅ Implemented |
| RESET generation at AssumeRole | Increments on RESET, carries over | ✅ Implemented |
| Non-RESET session keys at AssumeRole | Cleared | ✅ Existing behavior |

---

## 7. Performance Considerations

| Aspect | Current | Target |
|---|---|---|
| RESET validation overhead | O(1) per RESET | O(1) |
| SCOPE-level RESET matching | O(K×P) where K=patterns, P=provenance keys | O(K+P) with indexing |
| AssumeRole carry-over | O(R) where R=RESET session keys | O(R) |
| Memory overhead | O(H×K) where H=hops, K=keys | O(H×K) |

---

## 8. Migration Notes

### From Phase 3 (CLEAR only) to Phase 4.1 (RESET)

| Change | Impact |
|---|---|
| New `ProducedStateModification.operation = "RESET"` | New enum value |
| New `ProducedStateModification.attributes["reset_metadata"]` | Required for RESET |
| New `reset_session_keys` tracking | Internal state |
| New `reset_session_keys` carry-over at AssumeRole | Automatic |
| New conflict detection | RESET conflicts with SET/CLEAR/RESET |

### Breaking Changes

None — RESET is additive; existing SET/CLEAR behavior unchanged.

---

## 9. Future Work Priority

| Priority | Feature | Effort |
|---|---|---|
| HIGH | `aws:PrincipalTag/*` RESET initializer | Medium |
| HIGH | Property-based RESET tests | High |
| HIGH | Structured RESET witness | Medium |
| MEDIUM | `aws:CurrentTime` support | High |
| MEDIUM | DateTime operators | High |
| LOW | SCOPE RESET for CONFIG scope | Low |
| LOW | RESET witness provenance format standardization | Low |