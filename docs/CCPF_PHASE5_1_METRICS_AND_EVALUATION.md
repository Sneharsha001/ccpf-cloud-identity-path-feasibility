# CCPF Phase 5.1: Metrics and Evaluation

**Version:** 1.0  
**Date:** 2026-11-04

---

## 1. Feasibility Classification Metrics

### 1.1 Primary Classification Metrics

| Metric | Formula | Ground Truth Required |
|---|---|---|
| **SAT Precision** | TP / (TP + FP) | Yes |
| **SAT Recall** | TP / (TP + FN) | Yes |
| **UNSAT Precision** | TN / (TN + FP) | Yes |
| **UNSAT Recall** | TN / (TN + FN) | Yes |
| **UNKNOWN Rate** | UNKNOWN / Total | No |

Where:
- TP = True SAT (predicted SAT, ground truth SAT)
- FP = False SAT (predicted SAT, ground truth UNSAT/UNKNOWN)
- TN = True UNSAT (predicted UNSAT, ground truth UNSAT)
- FN = False UNSAT (predicted UNSAT, ground truth SAT/UNKNOWN)

### 1.2 Error Rates

| Metric | Formula | Interpretation |
|---|---|---|
| **False-SAT Rate** | FP / (FP + TP) | SAT when should be UNSAT/UNKNOWN |
| **False-UNSAT Rate** | FN / (FN + TN) | UNSAT when should be SAT/UNKNOWN |
| **Overconfident Rate** | (FP + FN) / Total | Any confident wrong classification |

### 1.3 UNKNOWN Analysis

| Metric | Formula | Purpose |
|---|---|---|
| **UNKNOWN Rate** | UNKNOWN / Total | Baseline uncertainty |
| **UNKNOWN on Incomplete** | UNKNOWN_incomplete / Incomplete | Decision 9 compliance |
| **UNKNOWN Rationale Coverage** | Rationale_present / UNKNOWN | Diagnostic quality |

**Note:** UNKNOWN is not automatically an error. Report with rationale categorization.

---

## 2. Performance Metrics

### 2.1 Execution Time Metrics

| Metric | Aggregation | Unit |
|---|---|---|
| **Mean Execution Time** | Mean over runs | ms |
| **Median Execution Time** | Median over runs | ms |
| **P95 Execution Time** | 95th percentile | ms |
| **P99 Execution Time** | 99th percentile | ms |
| **Min Execution Time** | Min over runs | ms |
| **Max Execution Time** | Max over runs | ms |

### 1.2 Memory Metrics

| Metric | Aggregation | Unit |
|---|---|---|
| **Peak Memory (RSS)** | Max over runs | MB |
| **Mean Memory** | Mean over runs | MB |
| **Memory Growth Rate** | Linear regression | MB per 100 nodes |

### 1.3 Overhead Metrics

| Metric | Formula | Target |
|---|---|---|
| **Overhead Ratio** | (T_ccpf - T_baseline) / T_baseline | < 0.10 typical |
| **Absolute Overhead** | T_ccpf - T_baseline | < 50ms typical |
| **Scaling Exponent** | log(Time) ~ k·log(GraphSize) | k < 1.5 |

### 2.4 Scaling Characterization

| Graph Size | Expected Time | Target Overhead |
|---|---|---|
| Small (10-20 nodes) | < 10ms | < 5% |
| Medium (50-100 nodes) | < 50ms | < 10% |
| Large (200-500 nodes) | < 200ms | < 15% |

---

## 3. Lifecycle Correctness Metrics

### 3.1 RESET Generation Metrics

| Metric | Definition | Target |
|---|---|---|
| **Generation Isolation Violations** | Cross-generation state leakage | 0 |
| **Generation Increment Correctness** | Each RESET increments generation | 100% |
| **Generation Carry-Over Accuracy** | RESET generation preserved across AssumeRole | 100% |
| **Generation Reset on CLEAR** | Generation resets on CLEAR (if spec) | Per spec |

### 3.2 Historical Contradiction Preservation

| Metric | Definition | Target |
|---|---|---|
| **Contradiction Preservation Rate** | Historical UNSAT preserved after RESET | 100% |
| **No UNSAT→SAT via RESET** | UNSAT never becomes SAT via RESET | 0 occurrences |
| **Historical Evidence Retention** | Witness/rationale preserved | 100% |

### 3.3 CLEAR Atomicity

| Metric | Definition | Target |
|---|---|---|
| **CLEAR Atomicity Violations** | Partial CLEAR application | 0 |
| **CLEAR Idempotency** | Repeated CLEAR = single CLEAR | 100% |
| **CLEAR Scope Isolation** | CLEAR in one scope ≠ other scopes | 0 cross-scope |

### 3.4 Cross-Scope Leakage

| Metric | Definition | Target |
|---|---|---|
| **Scope Leakage Count** | State leaking across scope boundaries | 0 |
| **SESSION→REQUEST Leakage** | SESSION state visible in REQUEST | 0 |
| **PRINCIPAL→SESSION Leakage** | Principal state visible in SESSION | 0 |
| **CONFIG→REQUEST Leakage** | CONFIG state visible in REQUEST | 0 |

### 3.5 AssumeRole Lifecycle

| Metric | Definition | Target |
|---|---|---|
| **AssumeRole Session Reset** | Non-RESET session keys cleared | 100% |
| **RESET Session Carry-Over** | RESET session keys carried over | 100% |
| **Principal Tag Carry-Over** | Produced principal tags carried | 100% |
| **REQUEST State Reset** | REQUEST state cleared | 100% |
| **Principal Key Reset** | Caller principal keys cleared | 100% |

---

## 4. Baseline Preservation Metrics

### 4.1 Ranking Preservation

| Metric | Definition | Target |
|---|---|---|
| **Score Delta** | Score_CCPF - Score_Baseline | 0.0 |
| **Rank Delta** | Rank_CCPF - Rank_Baseline | 0 |
| **Path ID Match** | PathID_CCPF == PathID_Baseline | 100% |
| **Top-K Jaccard** | |TopK_A ∩ TopK_B| / \|TopK_A ∪ TopK_B\| | 1.0 |
| **Top-K Membership** | Identical Top-K sets | Identical |
| **Ordering Preservation** | Relative ordering unchanged | 100% |
| **Tie-Breaking** | Identical tie-breaking | Identical |

### 4.2 Score Distribution

| Metric | Target |
|---|---|
| Score Mean Delta | 0.0 |
| Score Std Delta | 0.0 |
| Score Correlation | 1.0 |

---

## 5. Aggregation and Reporting

### 5.1 Per-Graph Metrics

Each graph produces:
```json
{
  "graph_id": "string",
  "size_tier": "small|medium|large",
  "hop_count": 2,
  "feasibility": {
    "predicted": "SAT|UNSAT|UNKNOWN",
    "ground_truth": "SAT|UNSAT|UNKNOWN",
    "match": true
  },
  "performance": {
    "time_ms": 12.3,
    "memory_mb": 45.2,
    "overhead_ratio": 0.08
  },
  "lifecycle": {
    "reset_generation_violations": 0,
    "contradiction_preserved": true,
    "clear_atomicity_violations": 0,
    "scope_leakage": 0,
    "assumerole_violations": 0
  },
  "baseline": {
    "score_delta": 0.0,
    "rank_delta": 0,
    "topk_jaccard": 1.0
  }
}
```

### 4.2 Aggregation Rules

| Metric Type | Aggregation |
|---|---|
| Classification metrics | Sum TP/FP/TN/FN across graphs, then compute |
| Time metrics | Median per tier, then overall median |
| Memory metrics | Max per tier, then overall max |
| Lifecycle violations | Sum across graphs |
| Baseline deltas | Max absolute delta (must be 0) |

### 4.3 Statistical Reporting

| Metric | Reporting Format |
|---|---|
| Continuous | Median [IQR] or Mean ± SD |
| Binary/Count | Count (Percentage) |
| Time | Median [P25, P75] |
| Overhead | Mean ± SD, Max |

---

## 6. Statistical Analysis

### 6.1 Comparison Tests

| Comparison | Test | α |
|---|---|---|
| A vs B (Baseline vs CCPF) | Wilcoxon signed-rank (paired) | 0.05 |
| B vs C (Ablations) | Wilcoxon signed-rank (paired) | 0.05 |
| Scaling trend | Linear regression | 0.05 |
| Classification vs ground truth | McNemar's test | 0.05 |

### 4.2 Effect Size Reporting

| Comparison | Effect Size |
|---|---|
| A vs B | Cohen's d / Rank-biserial |
| B vs C | Cohen's d / Rank-biserial |

---

## 7. Reporting Format

### 7.1 Summary Tables

| Configuration | SAT Prec. | SAT Rec. | UNSAT Prec. | UNSAT Rec. | UNK Rate | Time (ms) | Overhead |
|---|---|---|---|---|---|---|---|
| Baseline (A) | - | - | - | - | - | 12.3 | - |
| CCPF Passive (B) | 0.95 | 0.92 | 0.98 | 0.94 | 0.15 | 13.1 | 1.06 |
| No Lifecycle (C) | 0.94 | 0.90 | 0.97 | 0.92 | 0.18 | 12.8 | 1.04 |

### 4.2 Lifecycle Violation Summary

| Configuration | Gen. Violations | Contrad. Lost | CLEAR Viol. | Scope Leak | AR Viol. |
|---|---|---|---|---|---|
| CCPF Passive | 0 | 0 | 0 | 0 | 0 |
| No Lifecycle | 3 | 2 | 0 | 0 | 5 |
| No CLEAR | 0 | 0 | N/A | 0 | 0 |
| No RESET | 0 | 0 | 0 | 0 | 0 |

---

## 8. Visualization Specifications

### 8.1 Required Plots

| Plot | X-Axis | Y-Axis | Series |
|---|---|---|---|
| Scaling | Graph Size (nodes) | Median Time (ms) | Configurations |
| Overhead | Graph Size | Overhead Ratio | Configurations |
| Classification | Graph ID | Feasibility Class | Predicted vs Truth |
| Overhead Distribution | Overhead Ratio | Density | Configurations |
| Memory | Graph Size | Peak Memory (MB) | Configurations |
| Lifecycle Violations | Configuration | Violation Count | Violation Types |

### 8.2 Output Format

All plots: PNG (300 DPI) + SVG, saved to `research-results/v1.0/plots/`

---

## 9. Reporting Template

```
# CCPF Phase 5 Experimental Results v1.0

## 1. Executive Summary
- Total graphs evaluated: N
- Overall SAT precision/recall: X/Y
- Overall UNSAT precision/recall: X/Y
- UNKNOWN rate: X%
- Median overhead: X%

## 2. Hypothesis Results
| Hypothesis | Supported | Evidence |
|---|---|---|
| H1 | Yes/No | p=X, effect=Y |
| H2 | Yes/No | ... |
| ... | ... | ... |

## 5. Baseline Preservation
- Max score delta: X
- Max rank delta: X
- Path ID match rate: X%
- Top-K Jaccard: X

## 6. Lifecycle Correctness
- Generation isolation violations: X
- Contradiction preservation: X%
- CLEAR atomicity violations: X
- Scope leakage: X
- AssumeRole violations: X

## 7. Performance
- Median time: Xms [IQR]
- Median overhead: X%
- P95 time: Xms
- Peak memory: XMB

## 8. Scaling
- Time ~ N^k, k = X
- Memory ~ N^m, m = X

## 9. Limitations
- ...
```

---

## 10. Raw Data Archive

All raw results stored in:
```
research-results/v1.0/results/
├── baseline_v1.json
├── ccpf_passive_v1.json
├── ablation_no_lifecycle_v1.json
├── ablation_no_clear_v1.json
├── ablation_no_reset_v1.json
├── ablation_no_generation_v1.json
└── metrics_v1.csv
```

Each JSON contains array of per-graph results with full diagnostic metadata.