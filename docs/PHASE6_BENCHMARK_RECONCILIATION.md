# Phase 6: Benchmark Reconciliation Report

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`

---

## 1. Benchmark Dataset Inventory

### 1.1 Complete Dataset Catalog

| Dataset | File | Graphs | Ground Truth | Status |
|---------|------|--------|--------------|--------|
| Small | `exp_small_v1.json` | 50 | 50 | YES |
| Medium | `exp_medium_v1.json` | 50 | 50 | YES |
| Large | `exp_large_v1.json` | 20 | 20 | YES |
| Edge | `exp_edge_v1.json` | 13 | 20 | 7 extra GT |
| Extended | `exp_extended_v1.json` | 148 | 148 | YES |
| **Total** | | **281** | **288** | **7 stale GT** |

### 1.2 Historical Size Evolution

| Phase | Description | Reported | Actual | Delta |
|-------|-------------|----------|--------|-------|
| Phase 5.1 Design | Original target | 140 | - | Design target |
| Phase 5.1 Actual | Delivered v1.0 | 140 | 133 | -7 edge |
| Phase 5.2.2 Extended | New scenarios | ~150 | 148 | -2 |
| Phase 5.2.2 Total | Combined | 290 | 281 | -9 |
| Phase 5.3 Execution | Experimental | 281 | 281 | Verified |

**Key Finding**: The "140 original" claim in Phase 5.1 was a design target; actual delivery was 133 graphs (7 edge graphs missing). The extended benchmark added 148 (target ~150), giving 281 total.

---

## 2. Scenario-to-Graph Mapping

### 2.1 Extended Benchmark Categories (148 graphs)

| Category | Graph Count | Prefix Pattern | Description |
|----------|-------------|----------------|-------------|
| SAT | 35 | `sat_` | Fully constrained, satisfiable |
| UNSAT | 29 | `unsat_` | Contradictions |
| UNKNOWN | 27 | `unk_` | UNCONSTRAINED/missing/unsupported |
| Lifecycle | 12 | `lif_` | SESSION/PRINCIPAL carry-over |
| PIVOT/EQUAL | 12 | `piv_`, `eq_` | PIVOT rebinding, EQUAL linkage |
| SCOPE RESET | 5 | `scope_` | SCOPE-level RESET |
| Advanced | 15 | `adv_` | Generation, cross-scope, RESET+CLEAR |
| Edge | 13 | `edge_` | Malformed, incomplete, invalid |

**Total**: 35 + 29 + 27 + 12 + 12 + 5 + 15 + 13 = **148**

### 2.2 Ground Truth Distribution (Extended)

| Outcome | Count | Percentage | Notes |
|---------|-------|------------|-------|
| UNKNOWN | 134 | 90.5% | Decision 9: UNCONSTRAINED -> UNKNOWN |
| UNSAT | 13 | 8.8% | Contradictions detected |
| SAT | 1 | 0.7% | One fully constrained SAT |
| **Total** | **148** | **100%** | |

---

## 3. Graph ID Inventory

### 3.1 Original Datasets (133 graphs)

| Tier | Graph ID Range | Count |
|------|----------------|-------|
| Small | `exp_small_001` - `exp_small_050` | 50 |
| Medium | `exp_medium_001` - `exp_medium_050` | 50 |
| Large | `exp_large_001` - `exp_large_020` | 20 |
| Edge | `exp_edge_001` - `exp_edge_013` | 13 |

### 3.2 Extended Dataset (148 graphs)

| Category | Graph ID Examples | Count |
|----------|-------------------|-------|
| SAT | `sat_001_compatible_cidr_chain` - `sat_035_multihop_chain_2` | 35 |
| UNSAT | `unsat_001_disjoint_cidr_equal` - `unsat_029_clear_reset_same_hop` | 29 |
| UNKNOWN | `unk_001_unconstrained_string_equals` - `unk_027_missing_reset_initializer_v2` | 27 |
| Lifecycle | `lif_001_session_reset_assumerole` - `lif_012_reset_assumerole_pivot` | 12 |
| PIVOT/EQUAL | `piv_001_valid_pivot_rebind` - `eq_012_sts_ExternalId_equal` | 12 |
| SCOPE RESET | `scope_001_complete_session_reset` - `scope_005_principal_complete_reset` | 5 |
| Advanced | `adv_001_reset_clear_conflict` - `adv_015_complex_9` | 15 |
| Edge | `edge_001_invalid_reset_key` - `edge_013_malformed_reset_metadata` | 13 |

**Total**: 148 graphs

---

## 4. Ground Truth Cross-Reference

### 4.1 Ground Truth File Mapping

| Ground Truth File | Source Dataset | Results | Graphs in Dataset |
|-------------------|----------------|---------|-------------------|
| `exp_small_v1_ground_truth_v1.json` | `exp_small_v1.json` | 50 | 50 YES |
| `exp_medium_v1_ground_truth_v1.json` | `exp_medium_v1.json` | 50 | 50 YES |
| `exp_large_v1_ground_truth_v1.json` | `exp_large_v1.json` | 20 | 20 YES |
| `exp_edge_v1_ground_truth_v1.json` | `exp_edge_v1.json` | **20** | **13** EXTRA |
| `exp_extended_v1_ground_truth_v1.json` | `exp_extended_v1.json` | 148 | 148 YES |

### 4.2 Edge Dataset Discrepancy

**Dataset**: 13 graphs  
**Ground Truth**: 20 results  
**Excess**: 7 ground truth entries for non-existent graphs

**Likely Cause**: Edge dataset was reduced from 20 to 13 graphs after ground truth generation. The 7 removed graphs' GT entries remain.

**Impact**: Low - these 7 GT entries are never used in evaluation (graphs don't exist).

---

## 4. Extended Benchmark Ground Truth Distribution Detail

| Category | SAT | UNSAT | UNKNOWN | Total |
|----------|-----|-------|---------|-------|
| SAT | 1 | 0 | 34 | 35 |
| UNSAT | 0 | 13 | 16 | 29 |
| UNKNOWN | 0 | 0 | 27 | 27 |
| Lifecycle | 0 | 0 | 12 | 12 |
| PIVOT/EQUAL | 0 | 0 | 12 | 12 |
| SCOPE RESET | 0 | 0 | 5 | 5 |
| Advanced | 0 | 0 | 15 | 15 |
| Edge | 0 | 0 | 13 | 13 |
| **Total** | **1** | **13** | **134** | **148** |

**Note**: Only 1 SAT and 13 UNSAT in extended benchmark - 90.5% UNKNOWN due to Decision 9 semantics.

---

## 5. Experimental Evaluation Coverage

### 5.1 Configuration Coverage

| Configuration | Graphs Evaluated | Total Evaluations |
|---------------|------------------|-------------------|
| baseline | 281 | 281 |
| ccpf_passive | 281 | 281 |
| no_lifecycle | 281 | 281 |
| no_clear | 281 | 281 |
| no_reset | 281 | 281 |
| no_generation | 281 | 281 |
| **Total** | **6 x 281 = 1,686** | **1,686** |

### 5.2 Baseline Comparison Coverage

| Metric | Value |
|--------|-------|
| Total graphs | 281 |
| Graphs compared | 268 |
| Excluded | 13 (likely edge graphs) |
| Comparison rate | 95.4% |

---

## 6. Dataset Integrity Verification

### 6.1 Schema Consistency

All datasets follow the same schema:
- `version`: "1.0"
- `seed`: "0xccdee226" (or "0xCCPF2026" for extended)
- `description`: Human-readable
- `graphs[]`: Array of graph objects with `graph_id`, `size_tier`, `context_specifications`, `transitions`, `context_variables`, `paths`

### 6.2 Graph ID Uniqueness

**Verification**: All 281 graph IDs are unique across the combined dataset.

### 6.3 Deterministic Generation

- Seed: `0xCCPF2026` (3437158950)
- Generator: `scripts/generate_benchmark_extended.py`
- Deterministic: Verified (10/10 runs identical)

---

## 7. Summary of Reconciliation

| Metric | Phase 5.1 Claim | Phase 5.2.2 Claim | Phase 5.3 Execution | Audit Finding |
|--------|-----------------|-------------------|---------------------|---------------|
| Original graphs | 140 | 133 | 133 | 133 actual (7 edge missing) |
| Extended graphs | - | ~150 | 148 | 148 |
| Total graphs | 290 | 281 | 281 | 281 |
| Ground truth total | - | 290 | 288 | 288 (7 stale edge) |
| Extended GT UNKNOWN | - | ~90% | 90.5% | 90.5% (Decision 9) |
| Extended GT SAT | - | ~35% | 0.7% | 1/148 |
| Extended GT UNSAT | - | ~35% | 8.8% | 13/148 |

---

**Reconciliation Complete**: 2026-11-04  
**All benchmark datasets accounted for and mapped.**