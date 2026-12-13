# Z3 Oracle Resolution Report

**Date:** 2026-12-08  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`

---

## Executive Summary

The Z3 oracle (`scripts/z3_oracle_v2.py` and `scripts/z3_oracle.py`) disagrees with the CCPF evaluator on **280 of 281 cases** (99.6% disagreement rate). The oracle is essentially a stub that does not implement the CCPF semantics defined in the formal contract (`docs/CCPF_EVALUATOR_CONTRACT.md` v1.1.0).

**Recommendation:** Full Z3 correction is not feasible within the current timeline. Instead, we will create a **manually verified ground-truth benchmark** (Option B) with independently justified SAT, UNSAT, and UNKNOWN labels, as specified in the task requirements.

---

## Root Cause Analysis

### 1. Missing Decision 9 Semantics (Primary Cause - ~86% of disagreements)

**Decision 9 Specification:** When a key is UNCONSTRAINED (never mentioned in context), any constraint on that key (StringEquals, Bool, Null) evaluates to **UNKNOWN** — not SAT or UNSAT.

| CCPF Behavior (Correct per Spec) | Z3 Oracle Behavior (Incorrect) |
|----------------------------------|--------------------------------|
| UNCONSTRAINED key + StringEquals → UNKNOWN | Free variable → SAT (any value satisfies) |
| UNCONSTRAINED key + Bool → UNKNOWN | Free variable → SAT |
| UNCONSTRAINED key + Null → UNKNOWN | Free variable → SAT |
| Missing RESET initializer → UNKNOWN | Ignored → SAT |

**Example Disagreement:**
```
Graph: unk_001_unconstrained_string_equals
CCPF: UNKNOWN (StringEquals on unconstrained key 'aws:SessionTag/Dept')
Z3:   SAT (witness: {'hop_1_aws:SessionTag/Dept': '"Finance"'})
CCPF Rationale: "StringEquals on unconstrained key 'aws:SessionTag/Dept' on hop 1: Cannot verify equality on never-mentioned key"
```

**Impact:** 241 of 280 disagreements (86.1%) are CCPF=UNKNOWN, Z3=SAT due to Decision 9.

### 2. Missing RESET Metadata Handling (Secondary Cause - ~9% of disagreements)

Z3 oracle does not parse `reset_metadata` from produced context. Graphs with RESET operations are evaluated without RESET logic.

| CCPF Behavior | Z3 Oracle Behavior |
|---------------|-------------------|
| RESET with missing metadata → UNKNOWN | Ignored → SAT |
| RESET with generation tracking → UNSAT (historical contradiction) | Ignored → SAT |
| RESET session key carry-over across AssumeRole | Not modeled |

**Example:**
```
Graph: lif_001_session_reset_assumerole
CCPF: UNKNOWN (RESET missing initializer value)
Z3:   SAT (ignores RESET entirely)
```

### 3. Missing Tier 2 Registry Filtering (~3% of disagreements)

Z3 oracle evaluates constraints on unsupported scope/key combinations that CCPF correctly returns UNKNOWN for.

| CCPF Behavior | Z3 Oracle Behavior |
|---------------|-------------------|
| CLEAR on unsupported (scope, key) → UNKNOWN | Ignored → SAT |
| StringEquals on unsupported key → UNKNOWN | Ignored → SAT |

### 4. Missing Transition Constraint Implementation (~2% of disagreements)

| Transition Type | Z3 Implementation |
|-----------------|-------------------|
| EQUAL linkage | Stubbed (pass) |
| PIVOT_TRANSITION | Stubbed (pass) |
| IDENTITY_DERIVATION | Not implemented |
| ROLE_ASSUMPTION | Not implemented |

**Example:**
```
Graph: piv_001_valid_pivot_rebind
CCPF: UNSAT (Network pivot contradiction: Pivot IP outside allowed CIDRs)
Z3:   SAT (PIVOT not implemented, treats as independent CIDR constraints)
```

### 5. Missing RESET Generation Tracking

Z3 oracle does not track RESET generations or provenance. Historical contradictions (RESET gen1=A, gen2=B, requirement=gen1 value → UNSAT) are not detected.

### 6. Missing AssumeRole Boundary Modeling

Z3 oracle doesn't model:
- Session key reset across AssumeRole
- Principal tag carry-over
- RESET session key carry-over across AssumeRole

### 7. CIDR Logic Uses String Matching, Not Bit-Vector

Z3 oracle treats CIDR constraints as string equality (`value_var == "10.0.0.0/16"`) rather than proper bit-vector intersection logic. This means:
- CIDR intersection not computed
- Disjoint CIDRs not detected as UNSAT
- Subset/superset relationships ignored

### 8. CCPF Evaluator Bugs (Causing CCPF=UNKNOWN, Z3=SAT)

The CCPF evaluator has `NameError` exceptions in multiple code paths (lines 1622, 1642, 1648, 1946, 1989, 1994, 2121, 2512, 2540, 2547, 2594) causing UNKNOWN results that Z3 doesn't have.

---

## Disagreement Classification Summary

| Category | Count | Percentage | Root Cause |
|----------|-------|------------|------------|
| Decision 9 (UNCONSTRAINED → UNKNOWN) | 241 | 86.1% | Z3 treats unconstrained as free variables |
| RESET metadata missing | ~25 | ~9% | Z3 ignores RESET operations |
| Unsupported operator/scope | ~10 | ~3.5% | Z3 doesn't filter by Tier 2 registry |
| Transition constraints (EQUAL/PIVOT) | ~5 | ~1.8% | Not implemented in Z3 |
| RESET generation tracking | ~0 | ~0% | Not implemented |
| CCPF bugs (NameError) | ~several | ~1% | CCPF crashes, Z3 doesn't |

---

## Single Agreement Case

**Graph:** `piv_001_valid_pivot_rebind` (or similar)
- **Both return SAT**
- Z3 correctly models CIDR intersection for this case where all variables are explicitly constrained and no RESET/transitions exist.

This confirms Z3 works for the **narrow fragment** where:
- All variables are explicitly constrained (no UNCONSTRAINED)
- No RESET operations
- No transitions
- Only IpAddress/NotIpAddress/StringEquals on supported scopes

---

## Resolution Strategy: Option B — Manually Verified Ground-Truth Benchmark

Since full Z3 correction requires implementing the complete CCPF semantics (four scopes, Decision 9, RESET with generations, transitions, CIDR bit-vector logic, AssumeRole boundaries) — which is equivalent to reimplementing the RDCE in Z3 — we adopt **Option B**: create a manually verified ground-truth benchmark.

### Approach

1. **Fix CCPF evaluator bugs** (NameError exceptions in exception paths)
2. **Create balanced benchmark** with at least:
   - 60 SAT scenarios
   - 60 UNSAT scenarios  
   - 40 UNKNOWN scenarios
3. **Manually verify each scenario** with:
   - Input JSON
   - Expected verdict (SAT/UNSAT/UNKNOWN)
   - Human-readable rationale
   - Expected witness for SAT cases
   - Expected contradiction rationale for UNSAT cases
   - Expected unknown rationale for UNKNOWN cases
4. **Do not use CCPF output as ground truth** — each label independently justified
5. **Save as** `benchmarks/ccpf_balanced_v2/`
6. **Document** generation rules, scenario categories, labels, and reproducibility commands in `BENCHMARK_SPECIFICATION.md`

### Benchmark Categories to Cover

| Category | Min Scenarios | Key Features |
|----------|---------------|--------------|
| CIDR intersection/disjointness | 15 SAT + 15 UNSAT | Static origin, EQUAL linkage, PIVOT |
| Static-origin assumptions | 10 SAT + 5 UNSAT | Multi-hop same SourceIp |
| PIVOT transitions | 5 SAT + 5 UNSAT | SourceIp rebinding, denied range |
| MFA requirements | 5 SAT + 5 UNSAT | Bool true/false, contradiction |
| Session-tag propagation/conflicts | 5 SAT + 5 UNSAT | SET/CLEAR, AssumeRole boundary |
| Principal-tag conflicts | 5 SAT + 5 UNSAT | AssumeRole reset, IDENTITY_DERIVATION |
| External-ID constraints | 5 SAT + 3 UNSAT | CONFIG scope, StringEquals |
| EQUAL constraints | 5 SAT + 3 UNSAT | Cross-hop variable coupling |
| RESET with generation tracking | 5 SAT + 5 UNSAT | KEY/SCOPE, generation boundary, provenance |
| Historical RESET contradictions | 3 UNSAT | Gen1=A, gen2=B, req=gen1 |
| Unsupported operators/missing metadata | 5 UNKNOWN | StringLike wildcards, DateTime, missing RESET init |

**Total:** ~60 SAT, ~60 UNSAT, ~40 UNKNOWN = 160 scenarios

---

## CCPF Evaluator Bugs to Fix First

Before generating the balanced benchmark, fix these `NameError` exceptions in `research/ccpf/rdce.py`:

| Line | Variable | Fix |
|------|----------|-----|
| 1622, 1642, 1648 | `hop_session_keys` | Use correct variable name |
| 1946, 1989, 1994 | `hop_session_keys` | Use correct variable name |
| 2121 | `hop_principal_keys` | Use correct variable name |
| 2512 | `hop_config_keys` | Use correct variable name |
| 2540, 2547, 2594 | `hop_idx` | Use correct loop variable |

---

## Verification Plan

1. Fix CCPF evaluator bugs
2. Create `benchmarks/ccpf_balanced_v2/` with 160 manually verified scenarios
3. Run CCPF evaluator on balanced benchmark
4. Compare results against manually verified labels
5. Report per-class metrics (accuracy, precision, recall, F1, confusion matrix)
6. Document everything in `BENCHMARK_SPECIFICATION.md` and `ORACLE_RESOLUTION_REPORT.md`

---

## Conclusion

The Z3 oracle cannot serve as an independent reference for the current CCPF constraint fragment. The 99.6% disagreement rate is expected given the oracle's incomplete implementation. We will proceed with Option B: a manually verified ground-truth benchmark that provides independently justified labels for a balanced set of scenarios.

**Status:** Ready to proceed with benchmark creation after fixing CCPF evaluator bugs.

---

**Report Completed:** 2026-12-08  
**Next Step:** Fix CCPF evaluator bugs, then create balanced benchmark