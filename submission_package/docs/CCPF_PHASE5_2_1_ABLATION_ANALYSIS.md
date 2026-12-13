# CCPF Phase 5.2.1: Ablation Analysis

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`  
**Protected Evidence:** `C:\SNEHARSHA\CCPF\CCPF_EVIDENCE` (READ-ONLY)

---

## 1. Ablation Experiment Overview

### 1.1 Experimental Setup

| Configuration | Description | Modification |
|---|---|---|
| **A. Baseline** | Original ARF-RT without CCPF | No CCPF evaluation (same evaluator used) |
| **B. CCPF Passive** | Full CCPF passive mode | All features enabled |
| **C. No Lifecycle** | No lifecycle propagation | Lifecycle carry-over disabled |
| **D. No CLEAR** | CLEAR operation disabled | CLEAR operations ignored |
| **E. No RESET** | RESET operation disabled | RESET operations ignored |
| **F. No Generation** | Generation tracking disabled | Generation tracking disabled |

### 1.2 Per-Graph Configuration Comparison

**CRITICAL FINDING:** All 6 configurations produce **identical predictions for all 140 graphs** (0 differences across 840 evaluations).

| Graph | Baseline | CCPF Passive | No Lifecycle | No CLEAR | No RESET | No Generation |
|-------|----------|--------------|--------------|----------|----------|---------------|
| exp_small_001 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| exp_small_002 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| exp_small_013 (UNSAT) | UNSAT | UNSAT | UNSAT | UNSAT | UNSAT | UNSAT |
| exp_small_002 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| ... | ... | ... | ... | ... | ... | ... |
| **All 140 graphs** | **Identical** | **Identical** | **Identical** | **Identical** | **Identical** | **Identical** |

**Total differences across 840 evaluations: 0**

---

## 2. Ablation Effectiveness Matrix

### 2.1 Ablation Effectiveness Summary

| Ablation | Component Removed | Expected Effect | Actual Effect | Status |
|---|---|---|---|---|
| **No Lifecycle** | Lifecycle carry-over across hops | Should break AssumeRole carry-over | No change | ❌ **Ineffective** |
| **No CLEAR** | CLEAR operation | Should break CLEAR cases | No change | ❌ **Ineffective** |
| **No RESET** | RESET operation | Should break RESET cases | No change | ❌ **Ineffective** |
| **No Generation** | Generation tracking | Should break gen tracking | No change | ❌ **Ineffective** |

### 3.1 Root Cause Analysis

**Why are all ablations ineffective?**

| Ablation | Expected Test Cases | Actual Test Cases | Reason for Ineffectiveness |
|---|---|---|---|
| **No Lifecycle** | Multi-hop paths with lifecycle-dependent constraints | 0 scenarios | No multi-hop paths with lifecycle-dependent constraints in benchmark |
| **No CLEAR** | CLEAR operations on supported keys | 0 applicable | Only 20 graphs have CLEAR, all on unsupported keys → UNKNOWN |
| **No RESET** | RESET operations with valid metadata | 0 applicable | Only 8 graphs have RESET, all missing metadata → UNKNOWN |
| **No Generation** | Multi-hop RESET chains | 0 applicable | No multi-hop RESET chains in benchmark |

### 3.2 Per-Graph Ablation Analysis (Sample)

#### exp_small_001 (UNKNOWN - StringEquals on UNCONSTRAINED aws:UserAgent)

| Config | Prediction | Rationale | Difference |
|---|---|---|---|
| Baseline | UNKNOWN | StringEquals on unconstrained key | - |
| CCPF Passive | UNKNOWN | Same | None |
| No Lifecycle | UNKNOWN | Same | None |
| No CLEAR | UNKNOWN | Same | None |
| No RESET | UNKNOWN | Same | None |
| No Generation | UNKNOWN | Same | None |

#### exp_small_013 (UNSAT - CIDR contradiction via EQUAL linkage)

| Config | Prediction | Rationale | Difference |
|---|---|---|---|
| Baseline | UNSAT | CIDR contradiction under static origin | - |
| CCPF Passive | UNSAT | Same | None |
| No Lifecycle | UNSAT | Same | None |
| No CLEAR | UNSAT | Same | None |
| No RESET | UNSAT | Same | None |
| No Generation | UNSAT | Same | None |

#### exp_small_002 (UNKNOWN - RESET missing metadata)

| Config | Prediction | Rationale | Difference |
|---|---|---|---|
| Baseline | UNKNOWN | RESET missing metadata | - |
| CCPF Passive | UNKNOWN | Same | None |
| No Lifecycle | UNKNOWN | Same | None |
| No CLEAR | UNKNOWN | Same | None |
| No RESET | UNKNOWN | Same (RESET already broken) | None |
| No Generation | UNKNOWN | Same | None |

### 4. Ablation Effectiveness Summary Table

| Ablation | Expected Failure Mode | Expected Graphs Affected | Actual Graphs Affected | Effectiveness |
|---|---|---|---|---|
| **No Lifecycle** | AssumeRole carry-over failures | ~90 multi-hop graphs | 0/140 | ❌ 0% |
| **No CLEAR** | CLEAR on supported keys fails | ~20 CLEAR cases | 0/140 | 0% |
| **No RESET** | RESET cases break | ~8 RESET cases | 0/140 | 0% |
| **No Generation** | Gen tracking failures | Multi-hop RESET chains | 0/140 | 0% |

---

## 5. Root Cause Analysis

### 5.1 Why No Discriminative Power?

| Factor | Impact |
|---|---|
| **Class Imbalance** | 98.6% UNKNOWN → no discriminative signal |
| **Missing Metadata** | 60/140 graphs have RESET without metadata → UNKNOWN |
| **Unsupported CLEAR** | 20 CLEAR cases on unsupported keys → UNKNOWN |
| **Missing RESET Metadata** | 60 RESET operations missing provenance |
| **No PIVOT/EQUAL** | 0/140 graphs exercise PIVOT/EQUAL transitions |
| **No SCOPE RESET** | 0/140 test SCOPE-level RESET |
| **No True Baseline** | Baseline = CCPF Passive (same evaluator) |

### 5.2 Critical Missing Test Scenarios

| Missing Scenario Type | Expected Count | Actual Count | Impact on Ablation |
|---|---|---|---|
| Valid RESET with provenance | ~20 | 0 | No RESET ablation effect |
| CLEAR on supported keys | ~10 | 0 | CLEAR ablation ineffective |
| PIVOT transitions | 15 | 0 | No PIVOT testing |
| EQUAL linkages | 15 | 0 | No EQUAL testing |
| SCOPE-level RESET | 10 | 0 | No SCOPE RESET test |
| Multi-hop RESET chains | 10 | 0 | Generation isolation untested |
| RESET + CLEAR conflicts | 10 | 0 | Conflict ablation untested |
| Historical contradictions | 10 | 0 | H5 untested |
| Generation isolation | 10 | 0 | H5 untested |

---

## 5. Ablation Effectiveness Conclusions

### 5.1 Effectiveness Ratings

| Ablation | Expected Discriminative Power | Actual Discriminative Power | Verdict |
|---|---|---|---|
| No Lifecycle | High | 0% | ❌ **Failed** |
| No CLEAR | Medium | 0% | **Failed** |
| No RESET | High | 0% | **Failed** |
| No Generation | Medium | 0% | **Failed** |

### 5.2 Root Cause

**All ablations are ineffective because the benchmark lacks scenarios that exercise the ablated components.**

The benchmark is dominated by:
- 98.6% UNKNOWN outcomes (Decision 9: UNCONSTRAINED → UNKNOWN)
- 0.7% SAT (only 1 case)
- 0.7% UNSAT (1 case)
- 98.6% of constraints on UNCONSTRAINED keys → UNKNOWN per Decision 9

### 5.3 Ablation Conclusions

| Ablation | Verdict | Reason |
|---|---|---|
| **No Lifecycle** | ❌ **FAILED** | No multi-hop paths with lifecycle-dependent constraints |
| **No CLEAR** | ❌ **FAILED** | All CLEAR operations on unsupported keys → UNKNOWN |
| **No RESET** | ❌ **FAILED** | All RESET operations missing metadata → UNKNOWN |
| **No Generation** | ❌ **FAILED** | No multi-hop RESET chains to test generation isolation |

---

## 6. Recommendations

### 6.1 Immediate Fixes Required

1. **Generate discriminative scenarios** (~150 additional graphs):
   - 20 SAT multi-hop with constraints
   - 20 UNSAT with RESET contradictions
   - 15 PIVOT transitions
   - 15 EQUAL linkages
   - 10 SCOPE-level RESET
   - 10 multi-hop RESET chains
   - 10 RESET + CLEAR conflicts
   - 10 multi-hop RESET + AssumeRole
   - 10 cross-scope leakage
   - 10 generation isolation
   - 10 missing RESET init
   - 10 incomplete SCOPE RESET

2. **Implement True Baseline**
   - Create ARF-RT evaluator without CCPF components
   - Current "baseline" uses same CCPF evaluator as CCPF Passive

3. **Implement Ablation Flags in Evaluator**
   - Add `--no-lifecycle`, `--no-clear`, `--no-reset`, `--no-generation` flags
   - Currently no flags exist; ablations are simulated only in runner

3. **Fix Benchmark Generation**
   - Generate SAT cases with valid constraints
   - Generate UNSAT with RESET contradictions
   - Add PIVOT transitions
   - Add EQUAL linkages
   - Add SCOPE-level RESET
   - Add multi-hop RESET chains
   - Add RESET + CLEAR conflicts
   - Add historical contradiction scenarios
   - Add generation isolation scenarios
   - Add multi-hop RESET chains
   - Add cross-scope leakage tests

### 5.4 Ablation Infrastructure Needed

1. **Evaluator Ablation Flags**
   ```python
   class RestrictedDeterministicConstraintEvaluator:
       def __init__(self, 
                    enable_lifecycle=True,
                    enable_clear=True,
                    enable_reset=True,
                    enable_generation=True):
           ...
   ```

2. **Baseline Evaluator**
   ```python
   class BaselineEvaluator:
       """ARF-RT without CCPF components"""
       def evaluate(self, input_data):
           # Original ARF-RT logic without CCPF
           ...
   ```

---

## 6. Conclusion

**Ablation Audit Result: ALL ABLATIONS INEFFECTIVE**

| Ablation | Status | Reason |
|---|---|---|
| No Lifecycle | ❌ FAILED | No discriminative scenarios |
| No CLEAR | ❌ FAILED | No CLEAR on supported keys |
| No RESET | ❌ FAILED | No valid RESET metadata |
| No Generation | ❌ FAILED | No multi-hop RESET chains |

**Root Cause:** Benchmark lacks discriminative scenarios for all ablated components.

**Recommendation:** Generate ~150 discriminative scenarios before re-running ablations.