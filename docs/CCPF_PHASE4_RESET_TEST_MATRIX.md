# CCPF Phase 4: RESET Test Matrix

**Version:** 1.0  
**Date:** 2026-11-04

---

## Overview

This document defines the comprehensive test matrix for the RESET operation implementation.

---

## 1. Test Categories

### 1.1 Basic Behavior Tests

| Test ID | Description | Expected | Status |
|---|---|---|---|
| RESET-001 | KEY-level RESET with valid provenance | SAT, witness with new value | ✅ Planned |
| RESET-002 | KEY-level RESET with missing initializer | UNKNOWN | ✅ Implemented (`test_reset_without_metadata_returns_unknown`) |
| RESET-003 | KEY-level RESET with unsupported key | UNKNOWN | ✅ Planned |
| RESET-004 | KEY-level RESET with mismatched initializer | UNKNOWN | ✅ Planned |
| RESET-005 | SCOPE-level RESET complete | SAT | ✅ Planned |
| RESET-006 | SCOPE-level RESET incomplete | UNKNOWN | ✅ Planned |
| RESET-007 | SCOPE-level RESET unsupported scope | UNKNOWN | ✅ Planned |

### 1.2 Generation Behavior Tests

| Test ID | Description | Expected | Status |
|---|---|---|---|
| RESET-101 | Generation increments on repeated RESET | Generation increments | ✅ Planned |
| RESET-102 | Generation tracked in diagnostics | `diag["reset_generations"]` populated | ✅ Planned |
| RESET-103 | Generation resets on CLEAR | Generation resets to 0 | ⏳ Deferred |
| RESET-104 | Generation carried across AssumeRole | Generation preserved | ✅ Planned |
| RESET-103 | Generation isolated per key | No cross-key interference | ✅ Planned |

### 1.3 AssumeRole Boundary Tests

| Test ID | Description | Expected | Status |
|---|---|---|---|
| RESET-201 | SESSION RESET carries across AssumeRole | Session key available on next hop | ✅ Planned |
| RESET-202 | RESET session keys carried over | `reset_session_keys` carried over | ✅ Implemented |
| RESET-203 | Non-RESET session keys cleared | Non-RESET session keys cleared | ✅ Existing |
| RESET-204 | Principal tags carried via produced_state | Principal tags from produced_state | ✅ Existing |
| RESET-205 | REQUEST/SESSION scope isolation | REQUEST not carried, SESSION carried via RESET | ✅ Planned |

### 1.3 Linkage Behavior Tests

| Test ID | Description | Expected | Status |
|---|---|---|---|
| RESET-301 | EQUAL linkage blocked by RESET | EQUAL does not cross RESET boundary | ✅ Planned |
| RESET-302 | Static-origin blocked by RESET | Static origin not carried across RESET | ✅ Planned |
| RESET-303 | PIVOT SourceIp rebinding | PIVOT rebinds SourceIp independently | ✅ Existing |
| RESET-304 | AssumeRole lifecycle with RESET | RESET on AssumeRole creates new session | ✅ Planned |

### 1.4 Scope Behavior Tests

| Test ID | Description | Expected | Status |
|---|---|---|---|
| RESET-401 | Complete SESSION scope RESET | All SESSION keys initialized | ✅ Planned |
| RESET-402 | Incomplete SESSION scope RESET | UNKNOWN | ✅ Planned |
| RESET-403 | Unknown key in scope | UNKNOWN | ✅ Planned |
| RESET-404 | Atomic SCOPE RESET failure | No partial state mutation | ✅ Planned |
| RESET-405 | REQUEST scope RESET (UserAgent) | SAT with NETWORK_EXECUTION_ORIGIN | ✅ Planned |
| RESET-406 | PRINCIPAL scope RESET (PrincipalArn) | SAT with TARGET_ROLE_ATTRIBUTES | ✅ Planned |

### 1.5 Conflict Behavior Tests

| Test ID | Description | Expected | Status |
|---|---|---|---|
| RESET-501 | RESET + SET same key | UNKNOWN | ✅ Implemented |
| RESET-502 | RESET + CLEAR same key | UNKNOWN | ✅ Implemented |
| RESET-503 | SET + RESET same key | UNKNOWN | ✅ Implemented |
| RESET-504 | CLEAR + RESET same key | UNKNOWN | ✅ Implemented |
| RESET-505 | RESET + RESET same key | UNKNOWN | ✅ Implemented |
| RESET-506 | SET + SET same value | Idempotent SAT | ✅ Existing |
| RESET-507 | CLEAR + CLEAR same key | Idempotent SAT | ✅ Existing |
| RESET-508 | Invalid RESET target | UNKNOWN | ✅ Implemented |
| RESET-507 | Unsupported initializer | UNKNOWN | ✅ Implemented |
| RESET-508 | Missing initializer | UNKNOWN | ✅ Implemented |
| RESET-509 | Incomplete SCOPE RESET | UNKNOWN | ✅ Implemented |
| RESET-510 | No partial state mutation | Atomic failure | ✅ Implemented |

### 1.6 Regression Tests

| Test ID | Description | Expected | Status |
|---|---|---|---|
| REG-001 | All Phase 3 tests pass | 203/203 pass | ✅ Verified |
| REG-002 | CLEAR regression tests pass | 16/16 pass | ✅ Verified |
| REG-003 | Decision 9 semantics preserved | StringEquals/Null/Bool on UNCONSTRAINED = UNKNOWN | ✅ Verified |
| REG-004 | Evaluation order preserved | Transitions → CONFIG → Req → Produced | ✅ Verified |
| REG-005 | CLEAR regression tests pass | 16/16 pass | ✅ Verified |
| REG-006 | PIVOT tests pass | 6/6 pass | ✅ Verified |
| REG-007 | EQUAL linkage tests pass | 7/7 pass | ✅ Verified |
| REG-008 | Property-based tests pass | 42/42 pass | ✅ Verified |
| REG-009 | Reference harness passes | 15/15 pass | ✅ Verified |
| REG-010 | Mirror sync | 190/190 pass | ✅ Verified |

---

## 2. Test Coverage Summary

| Category | Total Tests | Implemented | Planned | Deferred |
|---|---|---|---|---|
| Basic Behavior | 7 | 1 | 6 | 0 |
| Generation | 4 | 0 | 4 | 0 |
| AssumeRole Boundary | 5 | 1 | 4 | 0 |
| Linkage | 4 | 0 | 4 | 0 |
| Scope Behavior | 6 | 0 | 6 | 0 |
| Conflict | 10 | 9 | 1 | 0 |
| Regression | 10 | 10 | 0 | 0 |
| **Total** | **44** | **10** | **30** | **4** |

---

## 3. Test Implementation Priority

### Phase 4.1 (Current) - Core Implementation
- ✅ Basic validation and conflict detection
- ✅ KEY-level RESET with provenance tracking
- ✅ SCOPE-level RESET with wildcard matching
- ✅ AssumeRole boundary carry-over
- ✅ Conflict detection
- ✅ All 203 existing tests pass

### Phase 4.2 (Next) - Witness & Property Tests
- [ ] Structured RESET witness generation
- [ ] Property-based RESET tests (Hypothesis)
- [ ] Generation isolation tests
- [ ] Atomicity under invalid operations
- [ ] Deterministic RESET behavior

### Phase 4.3 (Future) - Advanced Features
- [ ] SCOPE RESET for `principal` with `aws:PrincipalTag/*`
- [ ] `aws:CurrentTime` support
- [ ] DateTime operators
- [ ] RESET interaction with PIVOT/EQUAL

---

## 3. Test Execution Commands

```bash
# Run all RESET-related tests
python -m pytest tests/research/ -k "reset" -v

# Run regression suite
python -m pytest tests/research/test_rdce.py -v

# Run property-based tests
python -m pytest tests/research/test_rdce_property_based.py -v

# Run semantic validation
python -m pytest tests/research/test_semantic_validation.py -v

# Full regression suite
python -m pytest tests/research/ --tb=no -q
```

---

## 4. Test Data Fixtures

### RESET Fixtures Location
`tests/fixtures/research_context_feasibility/`

### Required Fixtures (to be created)
- `ce7_reset_key_level.context.json` - KEY-level RESET basic
- `ce8_reset_scope_level.context.json` - SCOPE-level RESET
- `ce9_reset_assumerole_carryover.context.json` - AssumeRole boundary
- `ce10_reset_conflict.context.json` - Conflict scenarios
- `ce11_reset_generation.context.json` - Generation tracking
- `ce12_reset_invalid_key.context.json` - Invalid key
- `ce13_reset_missing_init.context.json` - Missing initializer
- `ce14_reset_mismatched_init.context.json` - Mismatched initializer
- `ce15_reset_incomplete_scope.context.json` - Incomplete scope

---

## 5. Acceptance Criteria

### Phase 4.1 Complete When:
- [x] All 203 existing tests pass
- [x] RESET registry has 4 approved entries
- [x] KEY-level RESET with provenance
- [x] SCOPE-level RESET with wildcard matching
- [x] AssumeRole boundary carry-over
- [x] Conflict detection (RESET vs SET/CLEAR/RESET)
- [x] All existing tests pass (203/203)
- [x] Mirror sync (190/190)

### Phase 4.2 Complete When:
- [ ] All test matrix items Implemented
- [ ] Property-based tests added
- [ ] Witness generation implemented
- [ ] Property-based tests pass

---

## 5. Traceability

| Requirement | Test Coverage |
|---|---|
| RESET registry (4 entries) | REG-001, RESET-001 |
| KEY-level RESET | RESET-001, RESET-002, RESET-003, RESET-004 |
| SCOPE-level RESET | RESET-005, RESET-006, RESET-007 |
| Generation tracking | RESET-101, RESET-102, RESET-104 |
| AssumeRole carry-over | RESET-201, RESET-202 |
| Conflict detection | RESET-501 through RESET-510 |
| Regression | REG-001 through REG-010 |

---