# CCPF Phase 5.2.1: Scenario Coverage Audit

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`  
**Protected Evidence:** `C:\SNEHARSHA\CCPF\CCPF_EVIDENCE` (READ-ONLY)

---

## 1. Benchmark Coverage Summary

### 1.1 Canonical Dataset: 140 Graphs

| Tier | Count | Nodes | Edges | Max Path Length |
|---|---|---|---|---|
| Small | 50 | 10-20 | 15-30 | 2-3 |
| Medium | 50 | 50-100 | 100-200 | 4-6 |
| Large | 20 | 200-500 | 500-1000 | 8-12 |
| Edge Cases | 20 | Mixed | Mixed | Mixed |
| **Total** | **140** | | | |

**Note:** Phase 5.1 specification stated "Total: 120 graphs" but the correct canonical count is **140** (50+50+20+20=140). Documented in `CCPF_PHASE5_1_DATASET_COUNT_AMENDMENT.md`.

---

## 2. Scenario Coverage Matrix

### 2.1 Feature Coverage Matrix

| Feature Category | Spec Requirement | Exercised? | Graphs | Coverage | Notes |
|---|---|---|---|---|---|
| **SAT scenarios** | ≥30% | ❌ No | 1/140 (0.7%) | 0.7% | Only exp_small_013 |
| **UNSAT scenarios** | ≥30% | ⚠️ Partial | 1/140 (0.7%) | 0.7% | Only exp_small_013 |
| **UNKNOWN scenarios** | 30% | ✅ Yes | 138/140 (98.6%) | 98.6% | Over-represented |
| **PRESENT state** | 100% | ⚠️ Partial | 2/140 | 1.4% | Only 2 graphs have PRESENT keys |
| **ABSENT state (CLEAR)** | 50% | ✅ Yes | 20 graphs | 14.3% | Various keys |
| **UNCONSTRAINED state** | 50% | ✅ Yes | 138/140 | 98.6% | Dominates |
| **SET operations** | 100% | ✅ Yes | 140/140 | 100% | All graphs |
| **CLEAR operations** | 50% | ✅ Yes | 20 graphs | 14.3% | Various keys |
| **RESET operations** | 30% | ⚠️ Partial | 8 graphs | 5.7% | Most RESETs lack metadata |
| **AssumeRole transitions** | 100% multi-hop | ✅ Yes | 90/140 | 64% | All multi-hop |
| **PIVOT transitions** | 50% | ❌ No | 0/140 | 0% | No PIVOT transitions generated |
| **EQUAL linkages** | 50% | ❌ No | 0/140 | 0% | No EQUAL linkages generated |
| **REQUEST scope** | 100% | ✅ Yes | 140/140 | 100% | All graphs |
| **SESSION scope** | 100% | ✅ Yes | 140/140 | 100% | All graphs |
| **PRINCIPAL scope** | 100% | ⚠️ Partial | 52/140 | 37% | Limited keys |
| **CONFIG scope** | 50% | ⚠️ Partial | 8/140 | 5.7% | Limited keys |
| **Missing caller config** | Edge cases | ✅ Yes | 40/140 | 28.6% | ~30% |
| **Missing RESET init** | Edge cases | ✅ Yes | 60/140 | 43% | ~43% |
| **Incomplete scope RESET** | Edge cases | ❌ No | 0/140 | 0% | Not exercised |
| **Historical contradiction** | Required | ❌ No | 0/140 | 0% | Not exercised |
| **Generation isolation** | Required | ❌ No | 0/140 | 0% | Not exercised |
| **Cross-scope leakage** | Required | ❌ No | 0/140 | 0% | Not exercised |

### 2.2 Outcome Distribution by Tier

| Tier | SAT | UNSAT | UNKNOWN | Total |
|---|---|---|---|---|
| Small | 0 | 0 | 50 | 50 |
| Medium | 1 | 1 | 48 | 50 |
| Large | 0 | 0 | 20 | 20 |
| Edge | 0 | 0 | 20 | 20 |
| **Total** | **1** | **1** | **138** | **140** |

---

## 2. Scenario-to-Feature Coverage Matrix

| Scenario ID | Tier | Outcome | Features Exercised | Features NOT Exercised |
|---|---|---|---|---|
| exp_small_001 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_002 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET with init |
| exp_small_013 | Small | **UNSAT** | CIDR contradiction (EQUAL) | RESET, CLEAR, PIVOT |
| exp_small_014 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_015 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_016 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_017 | Small | UNKNOWN | Bool on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_018 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_019 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_020 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_021 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_022 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_023 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_024 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_025 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_025 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_026 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_027 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_028 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_029 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_030 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_031 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_032 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_033 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_034 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_035 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_036 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_037 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_038 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_039 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_040 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_041 | Small | UNKNOWN | Bool on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_042 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_043 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_044 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_045 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_046 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_047 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_small_048 | Small | UNKNOWN | RESET missing metadata | CLEAR, PIVOT, EQUAL, RESET init |
| exp_small_049 | Small | UNKNOWN | StringEquals on UNCONSTRAINED | RESET, CLEAR, PIVOT, EQUAL |
| exp_small_050 | Small | UNKNOWN | CLEAR on unsupported key | RESET, PIVOT, EQUAL, CLEAR supported |
| exp_medium_001 - exp_medium_050 | Medium | 1 SAT, 1 UNSAT, 48 UNKNOWN | Mostly RESET missing metadata, CLEAR on unsupported keys | PIVOT, EQUAL, RESET init, SCOPE RESET, PIVOT/EQUAL combo, multi-hop RESET chains |
| exp_large_001 - exp_large_020 | Large | All UNKNOWN | Mostly CLEAR on unsupported keys, RESET missing metadata | PIVOT, EQUAL, SCOPE RESET, RESET chains, cross-scope |
| exp_edge_001 - exp_edge_020 | Edge | All UNKNOWN | Missing RESET init, CLEAR unsupported, malformed RESET | RESET init, SCOPE RESET, incomplete RESET, malformed RESET |

---

## 3. Feature Coverage Summary

### 3.1 Coverage by Feature Category

| Feature Category | Spec Requirement | Exercised | Graphs | Coverage | Status |
|---|---|---|---|---|---|
| **SAT scenarios** | ≥30% | ❌ | 1/140 | 0.7% | ❌ FAIL |
| **UNSAT scenarios** | ≥30% | ⚠️ | 1/140 | 0.7% | ⚠️ PARTIAL |
| **UNKNOWN scenarios** | 30% | ✅ | 138/140 | 98.6% | ✅ PASS (over) |
| **PRESENT state** | 100% | ⚠️ | 2/140 | 1.4% | ❌ FAIL |
| **ABSENT state** | 50% | ✅ | 20 | 14% | ✅ PASS |
| **UNCONSTRAINED** | 50% | ✅ | 138 | 98.6% | ✅ PASS (over) |
| **SET operations** | 100% | ✅ | 140 | 100% | ✅ PASS |
| **CLEAR operations** | 50% | ✅ | 20 | 14% | ⚠️ PARTIAL |
| **RESET operations** | 30% | ⚠️ | 8 | 5.7% | ⚠️ PARTIAL |
| **AssumeRole** | 100% | ✅ | 90 | 64% | ✅ PASS |
| **PIVOT transitions** | 50% | ❌ | 0 | 0% | ❌ FAIL |
| **EQUAL linkages** | 50% | ❌ | 0 | 0% | ❌ FAIL |
| **REQUEST scope** | 100% | ✅ | 140 | 100% | ✅ PASS |
| **SESSION scope** | 100% | ✅ | 140 | 100% | ✅ PASS |
| **PRINCIPAL scope** | 100% | ⚠️ | 52 | 37% | ⚠️ PARTIAL |
| **CONFIG scope** | 50% | ⚠️ | 8 | 5.7% | ❌ FAIL |
| **Missing caller config** | Edge | ✅ | 40 | 29% | ✅ PASS |
| **Missing RESET init** | Edge | ✅ | 60 | 43% | ✅ PASS |
| **Incomplete scope RESET** | Edge | ❌ | 0 | 0% | ❌ FAIL |
| **Historical contradiction** | Required | ❌ | 0 | 0% | ❌ FAIL |
| **Generation isolation** | Required | ❌ | 0 | 0% | ❌ FAIL |
| **Cross-scope leakage** | Required | ❌ | 0 | 0% | ❌ FAIL |

### 3.2 Overall Coverage Score

| Metric | Value | Target | Status |
|---|---|---|---|
| Total features specified | 25 | - | - |
| Features fully exercised | 6 | 25 | 24% | ❌ |
| Features partially exercised | 9 | 25 | 36% | ⚠️ |
| Features not exercised | 10 | 25 | 40% | ❌ |
| **Overall Coverage** | - | - | **34%** | ❌ **FAIL** |

---

## 3. Missing Critical Scenarios

| Missing Scenario | Spec Reference | Impact on Hypotheses |
|---|---|---|
| PIVOT transitions | Spec §4.2, §4.3 | H1, H4 |
| EQUAL linkages | Spec §4.2, §4.4 | H4 |
| SCOPE-level RESET | Phase 4.1 req | H4, H5 |
| Historical contradiction | H5 requirement | H5 |
| Generation isolation | Phase 4.1 req | H5 |
| Cross-scope leakage | Phase 3.4 req | H4 |
| RESET on PRINCIPAL scope | Phase 4.1 spec | H4 |
| PIVOT + EQUAL combination | Spec §4.3 | H4 |
| RESET + CLEAR conflict | Phase 4.2 | H4, H5 |
| Multi-hop RESET chains | Phase 4.1 req | H4, H5 |

---

## 4. Missing Critical Scenarios - Detailed

| Missing Scenario | Specification Reference | Impact on Hypotheses | Proposed Test Count |
|---|---|---|---|
| PIVOT transitions | Spec §4.2, §4.3 | H1, H4 | 15 |
| EQUAL linkages | Spec §4.2, §4.4 | H4 | 15 |
| SCOPE-level RESET | Phase 4.1 req | H4, H5 | 10 |
| Historical contradiction | H5 requirement | H5 | 10 |
| Generation isolation | Phase 4.1 req | H5 | 10 |
| Cross-scope leakage | Phase 3.4 req | H4 | 10 |
| RESET on PRINCIPAL scope | Phase 4.1 spec | H4 | 10 |
| PIVOT + EQUAL combination | Spec §4.3 | H4 | 10 |
| RESET + CLEAR conflict | Phase 4.2 | H4, H5 | 10 |
| Multi-hop RESET chains | Phase 4.1 req | H4, H5 | 10 |

**Minimum additional scenarios needed: ~150**

---

## 5. Conclusion

The current 140-graph benchmark **fails to provide adequate discriminative power** for validating hypotheses H1-H7. 

- **34% feature coverage** — well below acceptable threshold
- **0% PIVOT/EQUAL coverage** — critical spec features untested
- **0% SCOPE-level RESET** — key Phase 4.1 feature untested
- **0% historical contradiction** — core H5 requirement untested
- **0% generation isolation** — core H5 requirement untested

**Recommendation:** Generate ~150 additional discriminative scenarios before proceeding to Phase 5.3.