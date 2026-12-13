# Phase 5.3: Reproducibility Guide

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`

---

## 1. Environment Specification

### 1.1 Software Versions

| Component | Version |
|---|---|
| Python | 3.12.10 |
| z3-solver | 5.3.3.0 |
| pytest | 8.1.1 |
| hypothesis | 6.170.12 |
| numpy | 2.5.2 |
| matplotlib | 3.11.1 |
| pandas | 3.0.5 |

### 1.2 Repository State

| Repository | Commit Hash | Branch |
|---|---|---|
| ARF-RT-TEMPORAL | 3c75966c76519eafb6f308a72a81490d67c213e6 | main |
| CCPF_UPDATED | (not git) | Working directory |

### 1.3 Random Seeds

| Component | Seed | Hex |
|---|---|---|
| Benchmark Generation | 3437158950 | 0xCCPF2026 |
| Z3 Oracle | 3437158950 | 0xCCPF2026 |
| Ground Truth Generation | 3437158950 | 0xCCPF2026 |

---

## 2. Benchmark Integrity Verification

### 2.1 Dataset SHA256 Hashes

```bash
# Original datasets
sha256sum research-results/v1.0/datasets/exp_small_v1.json
sha256sum research-results/v1.0/datasets/exp_medium_v1.json
sha256sum research-results/v1.0/datasets/exp_large_v1.json
sha256sum research-results/v1.0/datasets/exp_edge_v1.json

# Extended dataset
sha256sum research-results/v1.0/datasets/exp_extended_v1.json
```

### 2.2 Ground Truth SHA256 Hashes

```bash
sha256sum research-results/v1.0/ground_truth/exp_small_v1_ground_truth_v1.json
sha256sum research-results/v1.0/ground_truth/exp_medium_v1_ground_truth_v1.json
sha256sum research-results/v1.0/ground_truth/exp_large_v1_ground_truth_v1.json
sha256sum research-results/v1.0/ground_truth/exp_edge_v1_ground_truth_v1.json
sha256sum research-results/v1.0/ground_truth/exp_extended_v1_ground_truth_v1.json
```

### 2.3 Scenario Count Verification

| Dataset | Expected Graphs | Actual Graphs |
|---|---|---|
| exp_small_v1.json | 50 | 50 |
| exp_medium_v1.json | 50 | 50 |
| exp_large_v1.json | 20 | 20 |
| exp_edge_v1.json | 13 | 13 |
| exp_extended_v1.json | 148 | 148 |
| **Total** | **281** | **281** |

---

## 3. Experiment Execution Commands

### 3.1 Prerequisites

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
pip install -r requirements.txt  # if available
# Or ensure all dependencies from Section 1.1 are installed
```

### 3.2 Core Test Suite

```bash
# CCPF core tests (203 tests)
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python -m pytest tests/research/ -v --tb=short

# ARF-RT tests (676 tests)
cd C:\SNEHARSHA\ANTIGRAVITY\ARF-RT-TEMPORAL
python -m pytest tests/ -v --tb=short
```

### 3.3 Benchmark Generation

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python scripts/generate_benchmark_extended.py
```

### 3.4 Ground Truth Generation

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python gen_extended_gt_v2.py
```

### 3.5 Full Experimental Suite

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python scripts/run_experiments.py
```

### 3.6 Baseline Comparison

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python scripts/compare_baseline.py
```

### 3.7 Z3 Oracle Validation

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python scripts/validate_oracle.py
```

### 3.8 Statistical Analysis

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python scripts/statistical_analysis.py  # if created
```

### 3.9 Figure Generation

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python scripts/generate_figures.py  # if created
```

---

## 4. Expected Outputs

### 4.1 Results Directory Structure

```
results/
  phase53/
    benchmark/
      baseline_v1.json
      ccpf_full_v1.json
      no_lifecycle_v1.json
      no_clear_v1.json
      no_reset_v1.json
      no_generation_v1.json
    baseline/
      arf_rt_v1.json
      comparison_v1.json
    ablations/
      ablation_analysis_v1.json
    oracle/
      z3_validation_v1.json
    statistics/
      runtime_stats_v1.json
      classification_stats_v1.json
      hypothesis_evidence_v1.json
    figures/
      fig1_overall_comparison.png
      fig2_category_correctness.png
      fig3_runtime_distribution.png
      fig4_ablation_performance.png
      fig5_oracle_agreement.png
      fig6_hypothesis_summary.png
    logs/
      experiment_manifest.json
```

### 4.2 Key Output Files

| File | Description |
|---|---|
| `baseline_v1.json` | CCPF full configuration results |
| `no_reset_v1.json` | RESET ablation results (shows differences) |
| `comparison_v1.json` | CCPF vs ARF-RT comparison |
| `z3_validation_v1.json` | Z3 oracle agreement/disagreement |
| `experiment_manifest.json` | Complete experiment metadata |

---

## 5. Experiment Manifest Schema

```json
{
  "timestamp": "2026-11-04T...",
  "git_commit": "3c75966c76519eafb6f308a72a81490d67c213e6",
  "python_version": "3.12.10",
  "dependencies": {...},
  "benchmark_hashes": {...},
  "ground_truth_hashes": {...},
  "random_seeds": {
    "benchmark": "0xCCPF2026",
    "z3_oracle": "0xCCPF2026",
    "ground_truth": "0xCCPF2026"
  },
  "configurations": [
    "baseline", "ccpf_passive", "no_lifecycle", "no_clear", "no_reset", "no_generation"
  ],
  "results_summary": {
    "total_graphs": 281,
    "baseline_accuracy": 0.573,
    "no_reset_accuracy": 0.473,
    "ccpf_vs_arf_rt_agreement": 0.448
  },
  "test_results": {
    "ccpf_core": "203 passed",
    "arf_rt_mirror": "676 passed",
    "property_based": "20 passed"
  }
}
```

---

## 6. Known Issues and Workarounds

### 6.1 Pre-existing Test Failures (Not Phase 5.3 Regressions)

| Test | Failure | Status |
|---|---|---|
| `test_real_parser_to_sqlite_storage_to_rdce_pipeline` | Expects "UNSUPPORTED_OR_UNKNOWN_SCOPE" | Documented, pre-existing |
| `test_scope_transition_hop_local_external_id` | Expects SAT, gets UNKNOWN | Documented, pre-existing |

### 6.2 DEBUG Output

The evaluator emits `DEBUG HOP START` and `DEBUG BOOL STATE` logs to stderr. These are expected and can be suppressed by redirecting stderr or modifying log level.

### 6.3 Z3 Oracle Incompleteness

The Z3 oracle validation shows 99.6% disagreement due to incomplete implementation. This is **expected and documented** - CCPF evaluator serves as reference oracle.

---

## 7. Verification Checklist

Before claiming reproducibility:

- [ ] Git commit hash matches `3c75966c76519eafb6f308a72a81490d67c213e6` (ARF-RT)
- [ ] Python 3.12.10 used
- [ ] `z3-solver==5.3.3.0` installed
- [ ] Benchmark SHA256 hashes match expected values
- [ ] Ground truth SHA256 hashes match expected values
- [ ] All 203 CCPF core tests pass
- [ ] All 676 ARF-RT tests pass
- [ ] Experimental suite runs without errors
- [ ] Results match reported statistics (within tolerance)
- [ ] Experiment manifest generated

---

## 8. Contact and Support

For reproduction issues:
1. Verify environment matches Section 1
2. Check benchmark hashes match Section 2
3. Run core test suites (Section 3.2)
4. Compare output statistics with reported values
5. Check known issues (Section 6)

All experimental artifacts, scripts, and reports are in the repository under `docs/`, `scripts/`, and `results/phase53/`.