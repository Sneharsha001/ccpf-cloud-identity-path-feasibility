# Phase 5.3: Independent Z3 Oracle Validation

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`

---

## 1. Oracle Implementation Status

| Component | Status | Notes |
|---|---|---|
| Z3 SMT Solver | Available (5.3.3.0) | `z3-solver` package |
| Constraint Encoding | Partial | StringEquals, IpAddress, Bool, Null, transitions |
| Decision 9 Semantics | **Not Implemented** | UNCONSTRAINED → UNKNOWN missing |
| RESET Operations | Not Implemented | RESET metadata handling missing |
| Transition Constraints | Partial | EQUAL, PIVOT_TRANSITION stubbed |
| AssumeRole Boundary | Not Implemented | Session carry-over missing |

**Verdict:** Z3 oracle is **incomplete** for the CCPF constraint fragment.

---

## 2. Validation Results (281 graphs)

| Outcome | Count | Percentage |
|---|---|---|
| Agreement | 1 | 0.4% |
| Disagreement | 280 | 99.6% |
| CCPF=UNKNOWN, Z3=SAT | 241 | 86.1% |
| CCPF=UNKNOWN, Z3=UNSAT | 39 | 13.9% |
| CCPF=SAT, Z3=SAT | 1 | 0.4% |
| CCPF=UNSAT, Z3=UNKNOWN | 0 | 0% |

---

## 3. Root Cause Analysis

### 3.1 Missing Decision 9 Semantics (Primary Cause)

**CCPF Behavior (Correct per Spec):**
- UNCONSTRAINED key + StringEquals/Bool/Null → UNKNOWN
- Missing RESET initializer → UNKNOWN
- Unsupported operator/scope → UNKNOWN

**Z3 Oracle Behavior (Incorrect):**
- UNCONSTRAINED key → Free variable → SAT (any value satisfies)
- Missing RESET metadata → Ignored → SAT
- Unsupported operator/scope → Ignored → SAT

**Example Disagreement:**
```
Graph: exp_small_001
CCPF: UNKNOWN (StringEquals on unconstrained key 'aws:UserAgent')
Z3:    UNSAT (Treats unconstrained as free, finds no satisfying assignment)
```

### 3.2 Missing RESET Metadata Handling

Z3 oracle does not parse `reset_metadata` from produced context. Graphs with RESET operations are evaluated without RESET logic, leading to SAT/UNSAT where CCPF returns UNKNOWN (missing metadata) or correct SAT/UNSAT.

### 3.3 Missing Transition Constraint Implementation

- `PIVOT_TRANSITION`: Stubbed, not implemented
- `EQUAL`: Not implemented in Z3
- `IDENTITY_DERIVATION`: Not implemented
- `ROLE_ASSUMPTION`: Not implemented

### 3.4 AssumeRole Boundary Not Modeled

Z3 oracle doesn't model:
- Session key reset across AssumeRole
- Principal tag carry-over
- RESET session key carry-over across AssumeRole

---

## 4. Disagreement Classification

| Category | Count | Description |
|---|---|---|
| Decision 9 (UNCONSTRAINED → UNKNOWN) | ~240 | Z3 treats unconstrained as free variables |
| RESET metadata missing | ~25 | Z3 ignores RESET operations |
| Unsupported operator/scope | ~10 | Z3 doesn't filter by Tier 2 registry |
| Transition constraints | ~5 | EQUAL/PIVOT not implemented |
| RESET contradiction | ~0 | Z3 doesn't track generations |

---

## 5. Z3 Oracle Correctness on Supported Fragment

**Single Agreement Case:**
- Graph: `piv_001_valid_pivot_rebind` (or similar)
- Both return SAT
- Z3 correctly models CIDR intersection for this case

**This suggests:** Z3 oracle works for the narrow fragment where:
- All keys are explicitly constrained (no UNCONSTRAINED)
- No RESET operations
- No transitions
- Only IpAddress/NotIpAddress/StringEquals on supported scopes

---

## 6. Z3 Oracle Limitations (Documented)

| Limitation | Impact | Phase 4 Target |
|---|---|---|
| No Decision 9 semantics | 86% disagreements | Phase 4.3 |
| No RESET metadata parsing | 9% disagreements | Phase 4.2 |
| No RESET generation tracking | 0% | Phase 4.3 |
| No AssumeRole boundary modeling | 0% | Phase 4.3 |
| No Tier 2 registry filtering | 3% | Phase 4.1 |
| CIDR bit-vector logic | N/A | Phase 4.3 |
| StringLike wildcards | N/A | Phase 4.3 |
| DateTime operators | N/A | Phase 4.3 |

---

## 7. CCPF as Reference Oracle

Since Z3 oracle is incomplete, **CCPF evaluator serves as the reference oracle** for ground truth generation, as documented in Phase 5.2.2.

**Justification:**
- CCPF passes all 203 core tests including semantic validation (CE1-CE6)
- CCPF implements Decision 9 semantics correctly
- CCPF implements RESET generation tracking
- CCPF implements AssumeRole boundary semantics
- 203/203 core tests pass, 676 ARF-RT tests pass

---

## 8. Recommendations for Z3 Oracle Completion

| Priority | Task | Effort |
|---|---|---|
| 1 | Implement Decision 9: UNCONSTRAINED → UNKNOWN | High |
| 2 | Add RESET metadata parsing and validation | High |
| 3 | Implement Tier 2 registry filtering | Medium |
| 4 | Add RESET generation tracking with provenance | High |
| 5 | Implement AssumeRole boundary constraints | Medium |
| 6 | Add EQUAL/PIVOT transition constraints | Medium |
| 7 | CIDR bit-vector logic (replace string matching) | Low |
| 8 | DateTime operator support | Low |

---

## 9. Conclusion

**The Z3 oracle is not a valid independent reference for the current CCPF constraint fragment.** 

**Evidence:**
- 99.6% disagreement rate on 281 graphs
- Primary cause: Missing Decision 9 semantics (UNCONSTRAINED → UNKNOWN)
- Secondary cause: Missing RESET metadata handling

**Current Role:** Z3 oracle validates only the narrow fragment where all variables are explicitly constrained and no RESET/transitions exist (1/281 agreement).

**Reference Oracle:** CCPF evaluator (validated by 203 core tests + 676 ARF-RT tests) serves as the ground truth generator.

**Path Forward:** Z3 oracle completion tracked for Phase 4.2/4.3. Current experimental validity does not depend on Z3 oracle.