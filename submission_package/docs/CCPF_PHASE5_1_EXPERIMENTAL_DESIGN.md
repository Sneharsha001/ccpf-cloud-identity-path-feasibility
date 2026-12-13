# CCPF Phase 5.1: Experimental Evaluation Design

**Version:** 1.0  
**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`  
**Protected Evidence:** `C:\SNEHARSHA\CCPF\CCPF_EVIDENCE` (READ-ONLY)

---

## 1. Research Hypotheses

### H1: Context-Infeasible Path Detection
**Statement:** CCPF identifies context-infeasible multi-hop identity paths that ordinary risk-topology analysis cannot distinguish.

- **Independent Variables:** Path topology, context constraint configurations, hop count
- **Dependent Variables:** Feasibility classification (SAT/UNSAT/UNKNOWN), false positive/negative rates
- **Controlled Variables:** Graph topology, baseline ARF-RT scoring, path enumeration algorithm
- **Expected:** CCPF classifies paths as UNSAT/UNKNOWN that ARF-RT ranks as viable
- **Falsification:** No statistically significant difference in infeasible path detection between ARF-RT and ARF-RT+CCPF

### H2: Typed Context Scopes Reduce Incorrect Classifications
**Statement:** Typed context scopes (REQUEST, SESSION, PRINCIPAL, CONFIG) reduce incorrect feasibility classifications compared to scope-agnostic evaluation.

- **Independent Variables:** Scope assignment correctness, scope diversity per path
- **Dependent Variables:** False-SAT rate, false-UNSAT rate, UNKNOWN classification rate
- **Controlled Variables:** Constraint operators, graph topology, context values
- **Expected:** Lower false-SAT/false-UNSAT rates with typed scopes vs. flat scope model
- **Falsification:** No reduction in incorrect classifications with typed scopes

### H3: Three-State Semantics Prevent Unsupported Assumptions
**Statement:** Three-state semantics (PRESENT/ABSENT/UNCONSTRAINED) prevent unsupported assumptions from being incorrectly classified as SAT or UNSAT.

- **Independent Variables:** Presence of UNCONSTRAINED keys, constraint completeness
- **Dependent Variables:** SAT/UNSAT/UNKNOWN distribution, assumption violation count
- **Controlled Variables:** Constraint operators, context values, graph structure
- **Expected:** Higher UNKNOWN rate for incomplete constraints; no SAT/UNSAT from UNCONSTRAINED keys
- **Falsification:** SAT/UNSAT classifications on UNCONSTRAINED keys exceed 0%

### H4: CLEAR and RESET Handle Context Lifecycle Correctly
**Statement:** CLEAR and RESET correctly handle context lifecycle changes across multiple hops.

- **Independent Variables:** Operation sequences (SET/CLEAR/RESET), hop count, AssumeRole boundaries
- **Dependent Variables:** Lifecycle violation count, state consistency, generation tracking accuracy
- **Controlled Variables:** Initial state, operation order, scope boundaries
- **Expected:** Zero lifecycle violations; correct generation tracking; proper AssumeRole carry-over
- **Falsification:** Any lifecycle violation (incorrect carry-over, generation reset, scope leakage)

### H5: Generation-Aware Tracking Preserves Historical Contradictions
**Statement:** Generation-aware constraint tracking preserves historical contradictions across RESET operations.

- **Independent Variables:** RESET sequences, contradiction presence, generation boundaries
- **Dependent Variables:** Contradiction preservation rate, historical evidence retention
- **Controlled Variables:** Contradiction type, generation count, RESET frequency
- **Expected:** 100% contradiction preservation; no UNSAT→SAT via RESET
- **Falsification:** Any historical contradiction lost after RESET

### H6: Passive Evaluation Preserves Baseline Rankings
**Statement:** Passive CCPF evaluation does not modify baseline ARF-RT probability scores, path rankings, path IDs, or Top-K results.

- **Independent Variables:** CCPF enabled/disabled, path set, graph topology
- **Dependent Variables:** Score delta, rank delta, Top-K stability, path ID preservation
- **Controlled Variables:** Baseline ARF-RT model, graph inputs, scoring parameters
- **Expected:** Zero score/rank/path ID deltas; identical Top-K sets
- **Falsification:** Any non-zero delta in scores, ranks, Top-K membership, or path IDs

### H7: Computational Overhead Characterization
**Statement:** CCPF introduces measurable computational overhead that can be characterized across graph sizes and path lengths.

- **Independent Variables:** Graph size (nodes/edges), path length, constraint density, hop count
- **Dependent Variables:** Mean/median/P95 execution time, peak memory, overhead ratio
- **Controlled Variables:** Hardware, runtime, baseline ARF-RT implementation
- **Expected:** Sub-linear overhead growth; <10% overhead for typical paths
- **Falsification:** Super-linear overhead growth or >25% overhead for typical paths

---

## 2. Benchmark Dataset Design

### 2.1 Graph Configuration Matrix

| Configuration | Nodes | Edges | Max Path Length | AssumeRole Hops | PIVOT Hops | EQUAL Linkages |
|---|---|---|---|---|---|---|
| **Small** | 10-20 | 15-30 | 2-3 | 1 | 0-1 | 0-1 |
| **Medium** | 50-100 | 100-200 | 4-6 | 2-3 | 1-2 | 1-2 |
| **Large** | 200-500 | 500-1000 | 8-12 | 4-6 | 2-4 | 2-4 |

### 2.2 Context Coverage Requirements

Each benchmark graph must exercise:

| Requirement | Minimum Coverage |
|---|---|
| REQUEST scope constraints | 100% of graphs |
| SESSION scope constraints | 100% of graphs |
| PRINCIPAL scope constraints | 100% of graphs |
| CONFIG scope constraints | 50% of graphs |
| PRESENT state | 100% of constraints |
| ABSENT state (CLEAR) | 50% of graphs |
| UNCONSTRAINED state | 50% of constraints |
| SET operations | 100% of graphs |
| CLEAR operations | 50% of graphs |
| RESET operations | 30% of graphs |
| AssumeRole transitions | 100% of multi-hop graphs |
| PIVOT transitions | 50% of multi-hop graphs |
| EQUAL linkages | 50% of multi-hop graphs |

### 2.3 Outcome Distribution Targets

| Outcome | Target Proportion |
|---|---|
| SAT | 30-40% |
| UNSAT | 30-40% |
| UNKNOWN | 20-30% |

### 2.4 Existing Fixtures vs. New Generation

**Existing Fixtures (CCPF_EVIDENCE):**
- CE1-CE6: CIDR constraints, PIVOT, EQUAL, unsupported metadata, baseline, principal scope
- Located in: `tests/fixtures/research_context_feasibility/`
- Status: **Used as ground-truth validation fixtures**

**New Experimental Datasets (to be generated):**
- `exp_small_*.json` - Small graph configurations (n=50)
- `exp_medium_*.json` - Medium graph configurations (n=50)
- `exp_large_*.json` - Large graph configurations (n=20)
- `exp_edge_*.json` - Edge cases (missing config, incomplete RESET, etc.)

**Generation Method:** Deterministic graph generator with fixed seeds, not hand-crafted.

---

## 3. Baseline Comparison Design

### 3.1 Comparison Matrix

| Configuration | Description |
|---|---|
| **A. Baseline ARF-RT** | Original ARF-RT without CCPF diagnostics |
| **B. ARF-RT + CCPF Passive** | ARF-RT with CCPF diagnostics enabled (Mode A) |
| **C. No Lifecycle Propagation** | CCPF without AssumeRole/carry-over logic |
| **D. Without CLEAR** | CCPF with CLEAR operation disabled |
| **E. Without RESET** | CCPF with RESET operation disabled |
| **F. Without Generation Tracking** | CCPF with generation tracking disabled |

### 3.2 Comparison Protocol

1. **Identical Inputs:** All configurations evaluate identical graph/path inputs
2. **Deterministic Execution:** Fixed seeds, no randomization
3. **Isolated Runs:** Each configuration runs in isolation
4. **Identical Baselines:** Same ARF-RT model, same scoring parameters
4. **Metric Collection:** All metrics collected per configuration per input

### 3.3 Mode A Preservation Verification

For each (graph, path) pair, verify between A and B:

| Metric | Tolerance |
|---|---|
| Probability score delta | 0.0 (exact) |
| Path rank | 0 (exact) |
| Top-K membership | Identical sets |
| Path ID | Identical |
| Ordering | Identical |
| Tie-breaking | Identical |

---

## 4. Evaluation Metrics

### 4.1 Feasibility Metrics

| Metric | Definition | Ground Truth Required |
|---|---|---|
| SAT Precision | TP / (TP + FP) | Yes |
| SAT Recall | TP / (TP + FN) | Yes |
| UNSAT Precision | TN / (TN + FP) | Yes |
| UNSAT Recall | TN / (TN + FN) | Yes |
| UNKNOWN Rate | UNKNOWN / Total | No |
| False-SAT Rate | FP / (FP + TP) | Yes |
| False-UNSAT Rate | FN / (FN + TN) | Yes |
| Classification Coverage | (TP+TN+FP+FN) / Total | No |

**Ground Truth:** Only for fixtures with independently verified expected outcomes (CE1-CE6 + new fixtures with oracle).

**UNKNOWN Treatment:** Not automatically incorrect. Reported separately with rationale analysis.

### 4.2 Performance Metrics

| Metric | Aggregation |
|---|---|
| Mean Execution Time | Mean over runs |
| Median Execution Time | Median over runs |
| P95 Execution Time | 95th percentile |
| Peak Memory | Max RSS per run |
| Overhead Ratio | (CCPF_time - Baseline_time) / Baseline_time |
| Scaling Slope | Log-log regression of time vs. graph size |

### 4.3 Lifecycle Metrics

| Metric | Definition | Target |
|---|---|---|
| RESET Generation Isolation Violations | Generation state leaked across boundaries | 0 |
| Historical Contradiction Preservation | UNSAT contradictions preserved after RESET | 100% |
| CLEAR Atomicity Violations | Partial CLEAR application | 0 |
| Cross-Scope Leakage | State leaking between scopes | 0 |
| AssumeRole Lifecycle Violations | Session/principal carry-over errors | 0 |

---

## 5. Ground-Truth Generation

### 5.1 Independent Reference Oracle

**Approach:** Deterministic constraint solver using Z3/SMT for supported fragment.

**Supported Fragment:** TIER2_REGISTRY operators (IpAddress, NotIpAddress, StringEquals, StringLike, Bool, Null)

**Oracle Properties:**
- Independent implementation (Z3 Python bindings)
- Deterministic given same inputs
- Returns SAT/UNSAT/UNKNOWN with witness/counterexample
- No access to CCPF implementation

### 5.2 Unsupported Semantics Exclusion

| Semantic | Excluded from Correctness Claims |
|---|---|
| DateTime operators (DateGreaterThan, DateLessThan) | No SYSTEM_CLOCK initializer |
| `aws:CurrentTime` RESET | Not in RESET_REGISTRY |
| `aws:PrincipalTag/*` SCOPE RESET | Missing initializer |
| `aws:CurrentTime` RESET | Not in RESET_REGISTRY |
| DateTime operators | Not implemented |
| SCOPE RESET for `config` | Not implemented |

### 5.3 Ground Truth Generation Pipeline

```
1. Generate synthetic graph + constraints (deterministic seed)
2. Run independent oracle → ground truth label
3. Run CCPF evaluator → predicted label
4. Compare → metrics
5. Discrepancy analysis → oracle audit
```

---

## 6. Reproducibility Protocol

### 6.1 Fixed Seeds

| Component | Seed |
|---|---|
| Graph generator | 0xCCPF2026 |
| Constraint generator | 0xCCPF2026 |
| Oracle solver | 0xCCPF2026 |
| Python hash seed | 0xCCPF2026 |

### 6.2 Dataset Versioning

```
research-results/
├── v1.0/
│   ├── datasets/
│   │   ├── exp_small_v1.json
│   │   ├── exp_medium_v1.json
│   │   └── exp_large_v1.json
│   ├── results/
│   │   ├── baseline_v1.json
│   │   ├── ccpf_passive_v1.json
│   │   ├── ablation_v1.json
│   │   └── metrics_v1.csv
│   └── environment.yaml
```

### 6.3 Experiment Configuration

```yaml
# experiment_config.yaml
runtime:
  python: "3.12.10"
  pytest: "8.1.1"
  hypothesis: "6.170.12"
  z3: "4.12.1"
hardware:
  cpu: "Intel/AMD x64"
  ram: "16GB+"
  os: "Windows 11 / Linux"
seeds:
  graph: 0xCCPF2026
  constraints: 0xCCPF2026
  oracle: 0xCCPF2026
  python_hash: 0xCCPF2026
execution:
  repetitions: 10
  timeout_per_run: 300s
  parallel_jobs: 4
```

### 6.4 Output Directory Structure

```
research-results/
├── v1.0/
│   ├── datasets/
│   │   ├── exp_small_v1.json
│   │   ├── exp_medium_v1.json
│   │   └── exp_large_v1.json
│   ├── results/
│   │   ├── baseline_v1.json
│   │   ├── ccpf_passive_v1.json
│   │   ├── ablation_no_lifecycle_v1.json
│   │   ├── ablation_no_clear_v1.json
│   │   ├── ablation_no_reset_v1.json
│   │   ├── ablation_no_generation_v1.json
│   │   └── metrics_v1.csv
│   ├── logs/
│   │   └── *.log
│   └── environment.yaml
```

### 6.5 Repeated-Run Methodology

- **Repetitions:** 10 per configuration per dataset
- **Aggregation:** Median for time metrics; majority vote for classification
- **Outlier Handling:** IQR-based outlier detection (1.5×IQR)
- **Statistical Tests:** Wilcoxon signed-rank for paired comparisons

---

## 7. Remaining Research Gaps

| Gap | Priority | Blocker |
|---|---|---|
| RESET witness generation | High | Witness format specification |
| Property-based RESET tests | High | Hypothesis strategies for RESET metadata |
| SCOPE RESET for `principal` tags | Medium | Missing `TARGET_ROLE_ATTRIBUTES` initializer |
| `aws:CurrentTime` support | Medium | No system clock / DateTime operators |
| RESET witness provenance format | Low | Format standardization needed |
| Property-based RESET property tests | High | Hypothesis strategies needed |

---

## 8. Phase 5 Readiness Assessment

### Ready for Experimental Execution

| Component | Status |
|---|---|
| Research hypotheses defined | ✅ |
| Benchmark design complete | ✅ |
| Baseline comparison protocol | ✅ |
| Metrics defined | ✅ |
| Ground-truth methodology | ✅ (oracle approach defined) |
| Reproducibility protocol | ✅ |
| Test fixtures available | ✅ (203 passing tests as regression guard) |
| Implementation stable | ✅ (203/203 tests passing) |
| Mirror synced | ✅ (190/190 passing) |

### Missing Infrastructure (Not Blocking)

- [ ] Synthetic graph generator (to be implemented)
- [ ] Independent Z3 oracle (to be implemented)
- [ ] Benchmark dataset generator (to be implemented)
- [ ] Result aggregation scripts (to be implemented)
- [ ] Experiment runner orchestration (to be implemented)

### Phase 5 Ready for Execution?

**YES — Phase 5 is ready for experimental execution.** The design is complete, implementation is stable, and all deliverable templates are created. Remaining work is infrastructure implementation (generators, oracle, runners) which is execution work, not design.

---

## Deliverables Created

1. `docs/CCPF_PHASE5_1_EXPERIMENTAL_DESIGN.md` — This document
2. `docs/CCPF_PHASE5_1_HYPOTHESIS_MATRIX.md` — Hypothesis matrix
3. `docs/CCPF_PHASE5_1_BENCHMARK_SPECIFICATION.md` — Benchmark specification
4. `docs/CCPF_PHASE5_1_METRICS_AND_EVALUATION.md` — Metrics and evaluation
5. `docs/CCPF_PHASE5_1_REPRODUCIBILITY_PROTOCOL.md` — Reproducibility protocol

**Phase 5.1 Design Complete. Ready for Phase 5.2 (Experimental Execution).**