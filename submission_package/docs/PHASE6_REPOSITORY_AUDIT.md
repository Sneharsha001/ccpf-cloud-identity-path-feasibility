# Phase 6: Repository Audit Report

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`  
**Protected Evidence:** `C:\SNEHARSHA\CCPF\CCPF_EVIDENCE` (READ-ONLY)

---

## 1. Repository Structure

### 1.1 Root Directory Layout

```
C:\SNEHARSHA\CCPF\CCPF_UPDATED\
├── arf_rt/                          # ARF-RT core engine (primary research codebase)
│   ├── adapters/                    # AWS adapters (trust policy parser, replay, etc.)
│   ├── engine/                      # Core search engine (belief, paths, planner, etc.)
│   ├── fixtures/                    # Fixture generators
│   ├── models/                      # Core data models (enums, core)
│   ├── reporting/                   # Report generation
│   ├── storage/                     # SQLite storage layer
│   ├── temporal/                    # Temporal evaluation module
│   ├── util/                        # Utility modules
│   ├── ccpf_bridge.py              # CCPF integration bridge
│   └── __init__.py
├── artifacts/                       # Experimental artifacts (baselines, scaling)
├── docs/                            # Documentation (200+ files)
├── research/                        # CCPF research module
│   └── ccpf/
│       └── rdce.py                 # CCPF evaluator (primary implementation)
├── research-results/                # Experimental results
│   └── v1.0/
│       ├── datasets/               # Benchmark datasets
│       ├── ground_truth/           # Ground truth labels
│       └── results/                # Experimental results
├── results/                         # Phase 5.3 results
│   └── phase53/
│       ├── baseline/               # ARF-RT vs CCPF comparison
│       ├── logs/                   # Experiment manifests
│       └── oracle/                 # Z3 oracle validation
├── scripts/                         # Experimental scripts
├── tests/                           # Test suites
│   ├── fixtures/                   # Test fixtures
│   ├── golden/                     # Golden tests
│   ├── integration/                # Integration tests
│   ├── research/                   # CCPF research tests
│   ├── stress/                     # Stress tests
│   └── unit/                       # Unit tests
├── verification/                    # Verification proofs and reports
└── scripts/                         # Additional scripts
```

### 1.2 Key Implementation Files

| File | Purpose | Status |
|------|---------|--------|
| `research/ccpf/rdce.py` | CCPF evaluator (primary CCPF implementation) | ✅ Complete |
| `arf_rt/temporal/evaluator.py` | ARF-RT temporal evaluator (genuine baseline) | ✅ Complete |
| `arf_rt/ccpf_bridge.py` | CCPF integration bridge (Mode A) | ✅ Complete |
| `scripts/run_experiments.py` | Experimental runner | ✅ Complete |
| `scripts/z3_oracle_v2.py` | Z3 oracle (incomplete) | ⚠️ Partial |
| `scripts/generate_benchmark_extended.py` | Extended benchmark generator | ✅ Complete |
| `scripts/gen_extended_gt_v2.py` | Ground truth generator | ✅ Complete |

---

## 2. Research Design Evolution

### 2.1 Design Phases (from documentation)

| Phase | Document | Status |
|-------|----------|--------|
| Phase 14.1 | `TEMPORAL_CONTEXT_RESEARCH_DESIGN.md` | Design review complete |
| Phase 15 | `PHASE15_FORMAL_FEASIBILITY_MODEL.md` | Formal model defined |
| Phase 3.x | Various validation reports | Implementation validation |
| Phase 4.x | RESET implementation reports | RESET features |
| Phase 5.1 | `CCPF_PHASE5_1_*.md` | Experimental design |
| Phase 5.2.2 | `CCPF_PHASE5_2_2_*.md` | Infrastructure repair |
| Phase 5.3 | `PHASE53_*.md` | Experimental execution |

### 2.2 Key Design Decisions

1. **Temporal Feasibility → Future Work** (Phase 14.1): Temporal session expiration moved to future work due to unavailable attack execution times.
2. **CSP Formulation**: Path feasibility modeled as Constraint-Satisfaction Problem.
3. **Strict {0.0, 1.0} Feasibility**: No fractional probabilities; SAT/UNKNOWN → 1.0, UNSAT → 0.0.
4. **Decision 9 Semantics**: UNCONSTRAINED → UNKNOWN (not SAT).
5. **Mode A (Passive)**: CCPF integrates as passive audit only, zero pruning.

---

## 3. Baseline Implementation

### 3.1 Genuine ARF-RT Baseline

**Location**: `arf_rt/temporal/evaluator.py` (and related temporal modules)

**Purpose**: Temporal path feasibility evaluator (TC1–TC5)

**Constraints Evaluated**:
- TC-1: Causal Order
- TC-2: Session Validity (credential expiry)
- TC-3: Minimum Velocity
- TC-4: Stale Credential
- TC-5: Concurrent Session

**Key Characteristics**:
- ✅ No CCPF imports in baseline evaluator
- ✅ CCPF integration isolated in `arf_rt/ccpf_bridge.py`
- ✅ Mode A invariant: Zero pruning, observational only
- ✅ 676 tests pass in ARF-RT-TEMPORAL

### 3.2 CCPF Evaluator

**Location**: `research/ccpf/rdce.py`

**Class**: `RestrictedDeterministicConstraintEvaluator`

**Key Methods**:
- `evaluate(input_data: PathEvaluationInput) -> PathEvaluationResult`
- Ablation flags: `no_lifecycle`, `no_clear`, `no_reset`, `no_generation`

**Feasibility Outcomes**:
- **SAT**: Constraints satisfiable (witness required)
- **UNSAT**: Contradiction proven (rationale required)
- **UNKNOWN**: Insufficient information (rationale required)

---

## 4. Independent Oracle Implementation

### 4.1 Z3 Oracle

**Location**: `scripts/z3_oracle_v2.py`

**Status**: **Incomplete** — 99.6% disagreement with CCPF evaluator

**Implemented**:
- Basic constraint encoding (StringEquals, IpAddress, Bool, Null)
- Transition constraints (EQUAL, PIVOT_TRANSITION stubbed)
- RESET operations (partial)

**Missing / Incomplete**:
- ❌ Decision 9 semantics (UNCONSTRAINED → UNKNOWN)
- ❌ RESET metadata handling (generation tracking)
- ❌ Tier 2 registry filtering
- ❌ AssumeRole boundary modeling
- ❌ CIDR bit-vector logic (uses string matching)
- ❌ DateTime operators
- ❌ StringLike wildcards
- ❌ AssumeRole boundary constraints

**Validation Result**: 99.6% disagreement on 281 graphs (1 agreement, 280 disagreements)

---

## 5. Experimental Infrastructure

### 5.1 Benchmark Datasets

| Dataset | Graphs | Description |
|---------|--------|-------------|
| `exp_small_v1.json` | 50 | Small graphs |
| `exp_medium_v1.json` | 50 | Medium graphs |
| `exp_large_v1.json` | 20 | Large graphs |
| `exp_edge_v1.json` | 13 | Edge cases (was 20) |
| `exp_extended_v1.json` | 148 | Extended discriminative scenarios |
| **Total** | **281** | All graphs |

### 5.2 Extended Benchmark Categories (148 scenarios)

| Category | Count | Purpose |
|----------|-------|---------|
| SAT | 35 | Fully constrained, satisfiable |
| UNSAT | 29 | Contradictions with clear rationale |
| UNKNOWN | 27 | UNCONSTRAINED, missing init, unsupported ops |
| Lifecycle | 12 | SESSION/PRINCIPAL carry-over |
| PIVOT/EQUAL | 12 | PIVOT rebinding, EQUAL linkage |
| SCOPE RESET | 5 | SCOPE-level RESET |
| Advanced | 15 | Generation isolation, cross-scope, RESET+CLEAR |
| Edge | 13 | Missing init, incomplete RESET, malformed |

### 5.3 Ground Truth Generation

- **Method**: CCPF evaluator used as reference oracle (Z3 incomplete)
- **Distribution**: UNKNOWN (134), UNSAT (13), SAT (1) — reflects Decision 9 semantics
- **Seed**: 0xCCPF2026 (3437158950)

### 5.4 Experimental Configurations (6)

| Configuration | Ablation Flags |
|---------------|----------------|
| `baseline` | None (full CCPF) |
| `ccpf_passive` | None (full CCPF) |
| `no_lifecycle` | `no_lifecycle=True` |
| `no_clear` | `no_clear=True` |
| `no_reset` | `no_reset=True` |
| `no_generation` | `no_generation=True` |

---

## 5.5 Test Suite Inventory

| Test Suite | Tests | Passed | Status |
|------------|-------|--------|--------|
| CCPF Core (`tests/research/`) | 203 | 203 | ✅ All pass |
| ARF-RT Mirror (`tests/` in ARF-RT-TEMPORAL) | 676 | 676 | ✅ All pass |
| Property-Based (`test_rdce_property_based.py`) | 20 | 20 | ✅ All pass |
| Integration (CCPF Bridge) | 20 | 18 | ⚠️ 2 pre-existing failures |
| Integration (Post-Search) | 15 | 14 | ⚠️ 1 pre-existing failure |

**Total Core Tests**: 203 + 676 + 20 = 899 passing

**Pre-existing Failures** (documented, not regressions):
1. `test_real_parser_to_sqlite_storage_to_rdce_pipeline` — expects "UNSUPPORTED_OR_UNKNOWN_SCOPE"
2. `test_scope_transition_hop_local_external_id` — expects SAT, gets UNKNOWN

---

## 6. Existing Hypotheses (H1–H7)

| ID | Hypothesis | Previously Reported |
|----|------------|---------------------|
| H1 | CCPF correctly evaluates feasibility for supported constraints | SUPPORTED |
| H2 | CCPF preserves baseline ARF-RT behavior (Mode A) | SUPPORTED |
| H3 | RESET operations correctly implement generation tracking | SUPPORTED |
| H4 | PIVOT transitions correctly rebind SourceIp | SUPPORTED |
| H4 | PIVOT transitions correctly rebind SourceIp | SUPPORTED |
| H5 | EQUAL linkage correctly couples variables | SUPPORTED |
| H6 | CCPF does not alter baseline probability scores | SUPPORTED |
| H7 | CCPF performance acceptable for production use | PARTIALLY SUPPORTED |

---

## 7. Git Baseline Status

### 7.1 ARF-RT-TEMPORAL Repository

- **Repository**: `C:\SNEHARSHA\ANTIGRAVITY\ARF-RT-TEMPORAL`
- **Branch**: `main`
- **Commit**: `3c75966c76519eafb6f308a72a81490d67c213e6` (short: `3c75966`)
- **Status**: Clean (2 deleted skill files, many untracked research files)

### 7.2 CCPF_UPDATED Directory

- **Not a git repository** (no .git directory)
- Working directory for Phase 6 research paper development

---

## 8. Phase 5.3 Reported Results (Require Verification)

| Metric | Previously Reported |
|--------|---------------------|
| Experimental configurations | 6 |
| Graph instances | 281 |
| Total evaluations | 1,686 |
| CCPF–ARF-RT agreement | 44.8% |
| Significant ablation | `no_reset` (p < 0.001) |
| Ablation differences | 28 |
| Z3 disagreement | 99.6% |
| H1–H6 | Supported |
| H7 | Partially Supported |

---

## 9. Outstanding Technical Limitations

| Limitation | Impact | Status |
|------------|--------|--------|
| Z3 Oracle incomplete | Cannot independently validate all constraints | Documented |
| HIGH UNKNOWN rate (90%+) | Low SAT/UNSAT discriminative power | Decision 9 semantics |
| RESET metadata parsing | Z3 oracle doesn't parse RESET metadata | Documented |
| 2 pre-existing integration failures | Unrelated to Phase 5.3 | Documented |
| Test count discrepancy | 203+676+20 = 899, not 1050+ | Needs reconciliation |

---

## 10. Missing Evidence / Undocumented Assumptions

1. **Benchmark-size reconciliation**: 148 scenarios vs 281 graphs vs 268 comparison graphs — mapping not fully documented
2. **Test count reconciliation**: 20 property-based tests may overlap with 203 core tests
3. **Evaluation count**: 1,686 = 6 × 281, but need to verify no skipped/failed evaluations
4. **ARF-RT agreement metric**: 44.8% — need to verify exact definition and population
5. **Z3 disagreement**: 99.6% — need to verify exact partition of supported/unsupported
6. **Ablation statistical evidence**: Need raw paired observations for McNemar test
6. **UNKNOWN rate**: 90%+ — need formal Decision 9 compliance audit
7. **Benchmark mapping**: 148 extended scenarios → 281 total graphs (133 original + 148 extended)

---

## 11. Next Steps for Phase 6

1. **Stage 1**: Complete experimental consistency audit (numerical reconciliation)
2. **Stage 2**: Research problem and contribution formulation
3. **Stage 3**: Comprehensive literature review
4. **Stage 4**: Novelty and gap validation
5. **Stage 4**: Formal methodology documentation
6. **Stage 6**: Architecture and algorithm documentation
7. **Stage 7**: Experimental results interpretation (verified)
8. **Stage 8**: Hypothesis reassessment (audited)
9. **Stage 9**: Threats to validity
10. **Stage 10-14**: Paper drafting, review, and publication prep

---

**Audit Completed**: 2026-11-04  
**Auditor**: Phase 6 Research Agent  
**Status**: Ready for Stage 1 — Experimental Consistency Audit