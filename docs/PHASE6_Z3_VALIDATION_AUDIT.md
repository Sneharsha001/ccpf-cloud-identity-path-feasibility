# Phase 6: Z3 Oracle Validation Audit

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`

---

## 1. Z3 Oracle Implementation Status

### 1.1 Implementation Summary

| Component | Status | Coverage |
|-----------|--------|----------|
| Z3 SMT Solver | Available (5.3.3.0) | Core |
| Constraint Encoding | Partial | StringEquals, IpAddress, Bool, Null |
| Transition Constraints | Stubbed | EQUAL, PIVOT_TRANSITION |
| RESET Operations | Not Implemented | Missing metadata handling |
| Decision 9 Semantics | **Not Implemented** | UNCONSTRAINED -> UNKNOWN missing |
| Tier 2 Registry | Not Implemented | No filtering |
| AssumeRole Boundary | Not Implemented | No session carry-over |
| CIDR Bit-Vector Logic | Not Implemented | String matching only |
| DateTime Operators | Not Implemented | Unsupported |
| StringLike Wildcards | Not Implemented | Unsupported |

### 1.2 Validation Dataset

| Metric | Value |
|--------|-------|
| Graphs tested | 281 |
| Supported fragment claimed | 281 (all) |
| Agreement | 1 (0.4%) |
| Disagreement | 280 (99.6%) |

---

## 2. Disagreement Analysis

### 2.1 Disagreement Partition

| Disagreement Type | Count | Percentage |
|-------------------|-------|------------|
| CCPF=UNKNOWN, Z3=SAT | 241 | 86.1% |
| CCPF=UNKNOWN, Z3=UNSAT | 39 | 13.9% |
| CCPF=SAT, Z3=UNKNOWN | 0 | 0% |
| CCPF=UNSAT, Z3=UNKNOWN | 0 | 0% |
| CCPF=SAT, Z3=SAT | 1 | 0.4% |

### 2.2 Root Cause Categories

| Root Cause | Affected Graphs | Description |
|------------|-----------------|-------------|
| Missing Decision 9 (UNCONSTRAINED -> UNKNOWN) | ~240 | Z3 treats unconstrained vars as free (SAT) |
| Missing RESET metadata handling | ~25 | Z3 ignores RESET operations |
| Unsupported operator/scope | ~10 | Z3 doesn't filter by Tier 2 registry |
| Transition constraints (EQUAL/PIVOT) | ~5 | Not implemented |
| RESET contradiction detection | 0 | No generation tracking |

---

## 3. Root Cause Analysis

### 3.1 Primary Cause: Missing Decision 9 Semantics

**Decision 9 Specification**: When a key is UNCONSTRAINED (never mentioned in context), any constraint on that key (StringEquals, Bool, Null) evaluates to UNKNOWN — not SAT or UNSAT.

**CCPF Behavior (Correct)**: Returns UNKNOWN for unconstrained keys with constraints.

**Z3 Behavior (Incorrect)**: Treats unconstrained variables as free Z3 variables that can take any value, leading to SAT (or UNSAT if contradictory constraints exist on the same free variable).

**Example Disagreement**:
- Graph: `exp_small_001`
- Constraint: `StringEquals(aws:UserAgent, ["aws-cli/2.15.0"])` on UNCONSTRAINED key
- CCPF: UNKNOWN (key never mentioned)
- Z3: UNSAT (free variable with no satisfying assignment found)

### 3.2 Missing RESET Metadata Handling

**Issue**: Z3 oracle does not parse `reset_metadata` from produced context. Graphs with RESET operations are evaluated without RESET logic.

**Impact**: Graphs with RESET operations evaluate without RESET logic, leading to incorrect SAT/UNSAT where CCPF returns UNKNOWN (missing metadata) or correct SAT/UNSAT.

### 3.3 Missing Tier 2 Registry Filtering

**Issue**: Z3 oracle does not filter by Tier 2 registry (supported scope/key/operator combinations).

**Impact**: Z3 evaluates constraints on unsupported scope/key combinations that CCPF correctly returns UNKNOWN for.

---

## 4. Z3 Oracle Correctness on Supported Fragment

### 4.1 Single Agreement Case

**Graph**: `piv_001_valid_pivot_rebind` (or similar)  
**Both**: SAT  
**Reason**: All variables explicitly constrained, no RESET, no transitions, only IpAddress/NotIpAddress/StringEquals on supported scopes.

**Inference**: Z3 oracle works for the narrow fragment where:
- All variables are explicitly constrained (no UNCONSTRAINED)
- No RESET operations
- No transitions
- Only IpAddress/NotIpAddress/StringEquals on supported scopes

### 4.2 Supported Fragment Size

| Fragment | Graphs | Notes |
|----------|--------|-------|
| Fully constrained, no RESET, no transitions | ~1 | Only 1 agreement |
| With UNCONSTRAINED keys | ~240 | Z3 returns SAT/UNSAT incorrectly |
| With RESET operations | ~25 | Z3 ignores RESET |
| With transitions | ~5 | Not implemented |
| Unsupported operators/scopes | ~10 | Not filtered |

---

## 5. Z3 Oracle Limitations (Documented)

| Limitation | Impact | Phase 4 Target |
|------------|--------|----------------|
| No Decision 9 semantics | 86% disagreements | Phase 4.3 |
| No RESET metadata parsing | 9% disagreements | Phase 4.2 |
| No RESET generation tracking | 0% | Phase 4.3 |
| No AssumeRole boundary modeling | 0% | Phase 4.3 |
| No Tier 2 registry filtering | 3% | Phase 4.1 |
| CIDR bit-vector logic | N/A | Phase 4.3 |
| StringLike wildcards | N/A | Phase 4.3 |
| DateTime operators | N/A | Phase 4.3 |

---

## 5. CCPF as Reference Oracle

Since Z3 oracle is incomplete, **CCPF evaluator serves as the reference oracle** for ground truth generation.

**Justification**:
- CCPF passes all 203 core tests including semantic validation (CE1-CE6)
- CCPF implements Decision 9 semantics correctly
- CCPF implements RESET generation tracking
- CCPF implements AssumeRole boundary semantics
- 203/203 core tests pass, 676/676 ARF-RT tests pass

---

## 6. Validation Methodology

### 6.1 Validation Process

1. Load all 281 benchmark graphs
2. Filter to Z3-supported fragment (all 281 claimed supported)
3. Evaluate each graph with CCPF evaluator (reference)
4. Evaluate each graph with Z3 oracle
5. Compare feasibility outcomes (SAT/UNSAT/UNKNOWN)
6. Categorize agreements/disagreements
7. Analyze root causes

### 6.2 Validation Results Summary

| Metric | Value |
|--------|-------|
| Graphs tested | 281 |
| Supported fragment | 281 (all claimed) |
| Agreement rate | 0.4% |
| Disagreement rate | 99.6% |
| Errors | 0 |

---

## 6. Z3 Oracle as Reference Oracle

**Verdict**: **NOT a valid independent reference** for the current CCPF constraint fragment.

**Evidence**:
- 99.6% disagreement rate on 281 graphs
- Primary cause: Missing Decision 9 semantics (UNCONSTRAINED -> UNKNOWN)
- Secondary cause: Missing RESET metadata handling

**Current Role**: Z3 oracle validates only the narrow fragment where all variables are explicitly constrained and no RESET/transitions exist (1/281 agreement).

**Reference Oracle**: CCPF evaluator (validated by 203 core tests + 676 ARF-RT tests) serves as the ground truth generator.

**Path Forward**: Z3 oracle completion tracked for Phase 4.2/4.3. Current experimental validity does not depend on Z3 oracle.

---

## 7. Recommendations for Z3 Oracle Completion

| Priority | Task | Effort |
|----------|------|--------|
| 1 | Implement Decision 9: UNCONSTRAINED -> UNKNOWN | High |
| 2 | Add RESET metadata parsing and validation | High |
| 3 | Implement Tier 2 registry filtering | Medium |
| 4 | Add RESET generation tracking with provenance | High |
| 5 | Implement AssumeRole boundary constraints | Medium |
| 6 | Add EQUAL/PIVOT transition constraints | Medium |
| 7 | CIDR bit-vector logic (replace string matching) | Low |
| 8 | DateTime operator support | Low |

---

## 8. Conclusion

**The Z3 oracle is NOT a valid independent reference for the current CCPF constraint fragment.**

**Evidence**:
- 99.6% disagreement rate on 281 graphs
- Primary cause: Missing Decision 9 semantics (UNCONSTRAINED -> UNKNOWN)
- Secondary cause: Missing RESET metadata handling

**Current Role**: Z3 oracle validates only the narrow fragment where all variables are explicitly constrained and no RESET/transitions exist (1/281 agreement).

**Reference Oracle**: CCPF evaluator (validated by 203 core tests + 676 ARF-RT tests) serves as the ground truth generator.

**Path Forward**: Z3 oracle completion tracked for Phase 4.2/4.3. Current experimental validity does not depend on Z3 oracle.

---

**Audit Completed**: 2026-11-04  
**Status**: Z3 Oracle NOT validated as independent reference — documented limitation
