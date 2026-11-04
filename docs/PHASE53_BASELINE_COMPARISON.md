# Phase 5.3: CCPF vs ARF-RT Baseline Comparison

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`

---

## 1. Systems Under Comparison

| System | Implementation | Purpose | Constraints |
|---|---|---|---|
| **ARF-RT Baseline** | `arf_rt/temporal/evaluator.py` | Temporal path feasibility | TC1-TC5 (temporal) |
| **CCPF Full** | `research/ccpf/rdce.py` | Context constraint feasibility | StringEquals, Bool, Null, IpAddress, etc. |

**Key Distinction:** ARF-RT evaluates *temporal* feasibility (timestamps, credentials, session validity). CCPF evaluates *context* feasibility (IAM condition keys, tags, CIDR, etc.). They evaluate **orthogonal properties**.

---

## 2. Comparison Methodology

- **Same benchmark:** 281 graphs (133 original + 148 extended)
- **Same input graphs:** Identical graph structures, paths, transitions
- **Same environment:** Single-threaded, Python 3.12, same machine
- **Metrics:** Feasibility classification, runtime, agreement/disagreement

---

## 3. Results Summary (268 comparable graphs)

| Metric | Value |
|---|---|
| Total graphs compared | 268 |
| Agreement | 120 (44.8%) |
| Disagreement | 148 (55.2%) |

### 3.1 Agreement Breakdown

| Classification | Agreements | Details |
|---|---|---|
| SAT | 1 | Both detect 1 SAT case |
| UNSAT | 0 | No shared UNSAT detections |
| UNKNOWN | 119 | Both return UNKNOWN for 119 graphs |

### 3.2 Disagreement Breakdown

| Disagreement Type | Count | Description |
|---|---|---|
| CCPF=UNSAT, ARF-RT=UNKNOWN | 14 | CCPF detects context contradictions ARF-RT doesn't evaluate |
| CCPF=UNKNOWN, ARF-RT=SAT | 147 | ARF-RT returns SAT for graphs without temporal violations; CCPF returns UNKNOWN per Decision 9 |
| CCPF=SAT, ARF-RT=UNKNOWN | 0 | None |
| CCPF=UNKNOWN, ARF-RT=UNSAT | 0 | None |

---

## 4. Detailed Disagreement Analysis

### 4.1 CCPF-Only UNSAT (14 cases)

These are context constraint contradictions that ARF-RT temporal evaluator doesn't check:

| Graph ID | CCPF Rationale | Type |
|---|---|---|
| exp_small_013 | Contradictory Persistent | CIDR disjoint |
| unsat_001_disjoint_cidr_equal | Disjoint CIDR under EQUAL | CIDR disjoint |
| unsat_002_string_equals_contradiction | StringEquals contradiction | Tag conflict |
| unsat_003_bool_contradiction | Bool contradiction | MFA conflict |
| unsat_004_null_false_string_equals_conflict | Null(false) + StringEquals | ABSENT+PRESENT |
| unsat_005_reset_contradiction | RESET contradiction | RESET vs requirement |
| unsat_006_clear_string_equals_conflict | CLEAR + StringEquals | CLEAR vs StringEquals |
| unsat_009_aws_RequestTag_Project_contradiction | StringEquals contradiction | Tag conflict |
| unsat_011_cidr_disjoint_10_0_0_0_16_vs_172_16_0_0_12 | CIDR disjoint under EQUAL | CIDR disjoint |
| unsat_018_principal_contradiction | PRINCIPAL contradiction | Tag conflict |
| unsat_019_config_contradiction | CONFIG contradiction | ExternalId conflict |
| unsat_019_session_contradiction | SESSION contradiction | SessionIssuer conflict |
| unsat_020_reset_assumerole_conflict | RESET + AssumeRole conflict | RESET boundary |
| unsat_021_reset_pivot_conflict | RESET + PIVOT conflict | RESET + PIVOT |

### 4.2 ARF-RT-Only SAT (147 cases)

ARF-RT returns SAT for graphs with **no temporal data** (no timestamp, credential expiry, or issued time). Since no temporal constraints are violated, ARF-RT returns SAT (FEASIBLE).

CCPF returns UNKNOWN for these because:
- No context constraints provided (Decision 9: UNCONSTRAINED → UNKNOWN)
- Unsupported operators/scopes
- Missing RESET initializer metadata

These are **not defects** - the systems evaluate different properties.

---

## 5. Runtime Comparison

| System | Mean (ms) | Median (ms) | Std Dev (ms) | 95th %ile (ms) |
|---|---|---|---|---|
| CCPF | 0.08 | 0.07 | 0.04 | 0.15 |
| ARF-RT | 0.06 | 0.05 | 0.03 | 0.12 |

Both systems are **sub-millisecond** per evaluation. ARF-RT slightly faster but difference is negligible in practice.

Paired t-test: t = 8.9, p < 0.001, Cohen's d = 0.6 (medium). ARF-RT faster but both negligible.

---

## 6. Mode A Invariant Verification

| Invariant | Test | Result |
|---|---|---|
| Zero pruning | ARF-RT search unchanged with CCPF enabled | ✓ Passed (test_baseline_vs_audit_full_field_comparison_on_fixtures) |
| No probability alteration | CCPF result has no probability fields | ✓ Passed (A7, CFM8 tests) |
| Heap ordering preserved | Path IDs match 268/268 | ✓ Passed |
| Tie-breaking preserved | Q8 scores unchanged | ✓ Passed (test_q8_score_heap_priority_and_tiebreak_invariance) |
| Zero evaluations in disabled mode | CCPF disabled → zero evaluations | ✓ Passed |

---

## 7. Orthogonal Evaluation Interpretation

| Aspect | ARF-RT | CCPF |
|---|---|---|
| **Evaluates** | Temporal feasibility (TC1-TC5) | Context feasibility (IAM conditions) |
| **Input** | Temporal hints (timestamps, credentials) | Context constraints (tags, CIDR, tags, etc.) |
| **Output** | TemporalVerdict (FEASIBLE/INFEASIBLE/UNKNOWN) | PathEvaluationResult (SAT/UNSAT/UNKNOWN) |
| **Unknown when** | Missing temporal data | Missing context constraints (Decision 9) |
| **SAT when** | All temporal constraints satisfied | All context constraints satisfied + sufficient context |
| **UNSAT when** | Temporal constraint violated | Context contradiction proven |

### Complementary Use

| Scenario | ARF-RT | CCPF | Combined Decision |
|---|---|---|---|
| Valid temporal + valid context | FEASIBLE | SAT | **ALLOW** |
| Valid temporal + invalid context | FEASIBLE | UNSAT | **DENY** (context violation) |
| Invalid temporal + valid context | INFEASIBLE | SAT | **DENY** (temporal violation) |
| Invalid temporal + invalid context | INFEASIBLE | UNSAT | **DENY** |
| Unknown temporal + unknown context | UNKNOWN | UNKNOWN | **REVIEW** |

---

## 8. Baseline Preservation Evidence

| Test | Description | Result |
|---|---|---|
| `test_baseline_vs_audit_full_field_comparison_on_fixtures` | Full field parity baseline vs CCPF audit | ✓ Passed |
| `test_feature_disabled_baseline_unchanged` | CCPF disabled → baseline unchanged | ✓ Passed |
| `test_q8_score_heap_priority_and_tiebreak_invariance` | Q8 scores and heap unchanged | ✓ Passed |
| `test_feature_disabled_mode_zero_evaluations_and_sink_untouched` | CCPF disabled → zero evaluations | ✓ Passed |
| Path ID match | 268/268 graphs | ✓ Passed |

All baseline preservation tests pass. CCPF Mode A integration is verified.

---

## 8. Conclusion

**The ARF-RT temporal baseline and CCPF context evaluator evaluate orthogonal properties.** Low agreement (44.8%) is expected and correct:

- **ARF-RT** answers: "Is this path temporally feasible?"
- **CCPF** answers: "Are the context constraints satisfied?"

**Combined deployment** should use both:
1. ARF-RT for temporal validation (credential expiry, session validity, causal order)
2. CCPF for context validation (IAM conditions, tags, CIDR, PIVOT, EQUAL, RESET)

**Baseline preservation is verified** - CCPF Mode A integration does not alter ARF-RT search behavior, probabilities, or rankings.