# Balanced Benchmark Specification v1

**Date:** 2026-12-09  
**Seed:** 0xccpf2026 (3437158950)  
**Total Scenarios:** 160

## Distribution

| Category | Count | Percentage |
|----------|-------|------------|
| SAT | 60 | 37.5% |
| UNSAT | 60 | 37.5% |
| UNKNOWN | 40 | 25.0% |

## Scenario Categories

### SAT Scenarios (60)

| Category | Count |
|----------|-------|
| CIDR Intersection | 15 |
| PIVOT Transition | 1 |
| EQUAL Constraint | 1 |
| Session Tag Propagation | 6 |
| MFA Requirement | 3 |
| External-ID Constraint | 2 |
| Principal Tag | 2 |
| RESET Generation Tracking | 2 |
| Generated SAT | 40 |

### UNSAT Scenarios (60)

| Category | Count |
|----------|-------|
| CIDR Disjointness | 15 |
| Session Tag Conflict | 10 |
| MFA Contradiction | 10 |
| PIVOT Transition | 5 |
| EQUAL Constraint | 5 |
| Principal Tag Conflict | 5 |
| Null Constraint | 2 |
| RESET Historical Contradiction | 1 |
| Generated UNSAT | 47 |

### UNKNOWN Scenarios (40)

| Category | Count |
|----------|-------|
| Unconstrained Key | 15 |
| Missing RESET Initializer | 7 |
| Unsupported Operator | 6 |
| Missing Caller Config | 6 |
| Unsupported Scope/Key | 1 |
| Mixed IP Version | 1 |
| Unsupported Key | 1 |
| Malformed Input | 1 |
| Generated UNKNOWN | 30 |

## Generation Rules

- **Seed:** 0xccpf2026 (3437158950) - fully deterministic
- **SAT scenarios:** All have at least one concrete satisfying assignment (witness provided)
- **UNSAT scenarios:** All have a mathematically proven contradiction (contradiction_rationale provided)
- **UNKNOWN scenarios:** All exercise Decision 9 semantics (UNCONSTRAINED -> UNKNOWN) or unsupported features
- **No CCPF output used as ground truth** - all labels independently justified

## Reproducibility

```bash
cd C:\SNEHARSHA\CCPF\CCPF_UPDATED
python scripts/gen_bench.py
```

## Files

- `balanced_benchmark_v1.json` - Combined benchmark with all graphs
- `ground_truth_v1.json` - Ground truth labels with justifications
- `*.json` - Individual scenario files
- `BENCHMARK_SPECIFICATION.md` - This file
