# CCPF Phase 5.1: Hypothesis Matrix

**Version:** 1.0  
**Date:** 2026-11-04

---

## Hypothesis Matrix

| ID | Hypothesis | Type | Independent Variables | Dependent Variables | Falsification Criteria |
|---|---|---|---|---|---|
| H1 | CCPF identifies context-infeasible multi-hop identity paths that ordinary risk-topology analysis cannot distinguish. | Primary | Path topology, context constraints, hop count | Feasibility classification, FP/FN rates | No significant difference in infeasible path detection |
| H2 | Typed context scopes reduce incorrect feasibility classifications. | Primary | Scope assignment, scope diversity | False-SAT rate, false-UNSAT rate, UNKNOWN rate | No reduction in incorrect classifications |
| H3 | Three-state semantics prevent unsupported assumptions from being incorrectly classified as SAT/UNSAT. | Primary | UNCONSTRAINED key presence, constraint completeness | SAT/UNSAT/UNKNOWN distribution, assumption violations | SAT/UNSAT on UNCONSTRAINED keys > 0% |
| H4 | CLEAR and RESET correctly handle context lifecycle across hops. | Primary | Operation sequences, hop count, AssumeRole boundaries | Lifecycle violations, state consistency, generation accuracy | Any lifecycle violation |
| H5 | Generation-aware tracking preserves historical contradictions. | Primary | RESET sequences, contradiction presence | Contradiction preservation rate, historical evidence retention | Historical contradiction lost after RESET |
| H6 | Passive evaluation preserves baseline rankings. | Secondary | CCPF enabled/disabled, path set | Score delta, rank delta, Top-K stability | Any non-zero delta in scores/ranks/Top-K/path IDs |
| H7 | Computational overhead is measurable and bounded. | Secondary | Graph size, path length, constraint density | Mean/median/P95 time, memory, overhead ratio | Super-linear growth or >25% overhead |

---

## Variable Definitions

### Independent Variables

| Variable | Type | Range/Values | Controlled? |
|---|---|---|---|
| Graph size (nodes) | Continuous | 10-500 | Yes (by config) |
| Path length (hops) | Discrete | 1-12 | Yes (by config) |
| Constraint density | Continuous | 0.1-1.0 | Yes (by config) |
| AssumeRole count | Discrete | 0-6 | Yes (by config) |
| PIVOT count | Discrete | 0-4 | Yes (by config) |
| EQUAL linkage count | Discrete | 0-4 | Yes (by config) |
| Scope diversity | Categorical | {R,S,P,C} subsets | Yes (by config) |
| CCPF enabled | Boolean | {True, False} | Yes (ablation) |
| Lifecycle propagation | Boolean | {True, False} | Yes (ablation) |
| CLEAR enabled | Boolean | {True, False} | Yes (ablation) |
| RESET enabled | Boolean | {True, False} | Yes (ablation) |
| Generation tracking | Boolean | {True, False} | Yes (ablation) |

### Dependent Variables

| Variable | Type | Measurement |
|---|---|---|
| Feasibility class | Categorical | SAT / UNSAT / UNKNOWN |
| SAT precision/recall | Continuous [0,1] | TP/(TP+FP), TP/(TP+FN) |
| UNSAT precision/recall | Continuous [0,1] | TN/(TN+FP), TN/(TN+FN) |
| UNKNOWN rate | Continuous [0,1] | UNKNOWN / Total |
| False-SAT rate | Continuous [0,1] | FP/(FP+TP) |
| False-UNSAT rate | Continuous [0,1] | FN/(FN+TN) |
| Mean execution time | Continuous (ms) | Mean over runs |
| Median execution time | Continuous (ms) | Median over runs |
| P95 execution time | Continuous (ms) | 95th percentile |
| Peak memory | Continuous (MB) | Max RSS |
| Overhead ratio | Continuous | (CCPF_time - Baseline) / Baseline |
| Score delta | Continuous | Score_CCPF - Score_Baseline |
| Rank delta | Integer | Rank_CCPF - Rank_Baseline |
| Top-K Jaccard | Continuous [0,1] | |TopK_A ∩ TopK_B| / |TopK_A ∪ TopK_B| |
| Path ID match | Boolean | PathID_CCPF == PathID_Baseline |
| Lifecycle violations | Integer count | Count of violations |
| Contradiction preservation | Binary | 1 if preserved |
| Top-K Jaccard | Continuous [0,1] | Intersection / Union |

### Controlled Variables

| Variable | Fixed Value |
|---|---|
| Baseline ARF-RT model | Fixed version |
| Graph enumeration algorithm | Fixed |
| Path scoring function | Fixed |
| Random seeds | Fixed per experiment |
| Python runtime | 3.12.10 |
| Hardware | Fixed per experiment batch |
| Evaluation timeout | 300s per path |
| Python version | 3.12.10 |
| Pytest version | 8.1.1 |
| Hypothesis version | 6.170.12 |

---

## Expected Observations Matrix

| Hypothesis | Expected Pattern | Minimum Effect Size |
|---|---|---|
| H1 | CCPF detects additional infeasible paths | ΔFP+FN ≥ 5% of paths |
| H2 | False-SAT/False-UNSAT ↓ with typed scopes | ≥ 10% reduction |
| H3 | UNKNOWN rate ↑ for incomplete constraints | UNKNOWN rate ≥ 15% for incomplete |
| H4 | Zero lifecycle violations | 0 violations |
| H5 | 100% contradiction preservation | 100% |
| H6 | Zero score/rank/path ID delta | Exactly 0 |
| H7 | Overhead < 10% typical, < 25% max | < 10% typical |

---

## Falsification Summary

| Hypothesis | Falsified If |
|---|---|
| H1 | No significant difference in infeasible path detection (p > 0.05, effect size < 0.1) |
| H2 | No reduction in false classifications (p > 0.05, effect size < 0.1) |
| H3 | SAT/UNSAT on UNCONSTRAINED keys > 0% |
| H4 | Any lifecycle violation observed |
| H5 | Any historical contradiction lost after RESET |
| H6 | Any non-zero score/rank/path ID delta |
| H7 | Super-linear overhead growth OR >25% overhead for typical paths |