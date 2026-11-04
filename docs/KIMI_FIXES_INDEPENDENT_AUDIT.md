# Kimi Corrections — Independent Audit

**Date:** 2026-11-01  
**Active workspace:** `/mnt/data/CCPF_RECONCILED_WORKSPACE`  
**Implementation reviewed:** `research/ccpf/rdce.py` (Kimi-selected)  
**Mode:** Mode A only; Mode B remains disabled.

## Executive result

The Kimi RDCE variant contains two substantive corrections that are consistent with the intent of the corresponding regression tests: (1) pivot-produced request-origin IPs are checked against allowed and denied CIDRs in a branch-independent phase; and (2) `EQUAL` SourceIp relationships are represented by connected components rather than treating unrelated hop origins as globally equal. The targeted EQUAL, PIVOT, and decision-log tests pass. These results provide **EMPIRICAL SUPPORT**, not a universal proof of all transition combinations or a proof of production engine integration.

## 1. PIVOT_TRANSITION correction

### Source-level behavior observed

- The evaluator tracks `pivot_rebound_active` and `pivot_rebound_from` per target hop.
- A concrete `network_execution_origin` produced by the source hop is treated as the target hop's rebound SourceIp.
- The rebound value is checked against the target hop's allowed CIDRs; a value outside the allowed domain produces UNSAT.
- The rebound value is checked independently against denied CIDRs; a value inside a denied range produces UNSAT.
- The checks occur before the ordinary IP-resolution branches, avoiding a false SAT caused by branch selection.
- The witness is populated from the actual recorded source hop instead of assuming the producer is always `target_hop - 1`.
- A pivot with no concrete produced rebound keeps the documented free-variable semantics; it is not silently treated as a known IP.

### Regression evidence

`tests/research/test_pivot_monotonicity.py`: **6 passed**.

The six cases cover: rebound inside a denied CIDR; preservation of pivot denial under an EQUAL extension; denial under StaticOrigin; valid pivot SAT with rebound witness; rebound outside allowed CIDRs; and missing produced rebound preserving free-variable semantics.

### Classification

**EMPIRICALLY SUPPORTED** for the tested cases and inspected code path. A full proof still depends on the exact formal transition contract, and the absence of `arf_rt/engine/paths.py` prevents an end-to-end production integration check.

## 2. EQUAL linkage correction

### Source-level behavior observed

- The IP resolver constructs connected components for explicit `EQUAL` relationships on `aws:SourceIp`.
- It intersects allowed CIDR domains and applies denial constraints within each linked component.
- A singleton/unlinked component is resolved independently when StaticOrigin is false.
- Under the explicit StaticOrigin premise, the evaluator retains the documented global linkage among non-pivot hops; pivot-rebound hops are handled separately.
- EQUAL on a non-SourceIp variable does not create an IP-origin linkage.
- Linked-component results are propagated to member hops; independent origins are not globally intersected merely because some other EQUAL edge exists.

### Regression evidence

`tests/research/test_equal_linkage.py`: **7 passed**.

The tests cover linked versus unlinked hop independence, disjoint linked pairs, transitive EQUAL chains, StaticOrigin behavior, non-SourceIp EQUAL isolation, independent denial, and linked-component denial.

### Classification

**EMPIRICALLY SUPPORTED** for the tested connected-component behavior. The code and tests support the correction against the reported false-UNSAT class.

## 3. Combination coverage gaps

The task specification calls for explicit testing of both ordering combinations:

- EQUAL followed by PIVOT_TRANSITION.
- PIVOT_TRANSITION followed by EQUAL.

The current tests include a pivot-denial case followed by an EQUAL extension (`test_pivot_full_denial_unsat_preserved_under_equal_extension`) but do not provide a paired test for the opposite ordering as a separately named scenario. The seven EQUAL tests cover a chained EQUAL component, but do not clearly enumerate two or more independent non-singleton equality components in one path. There is also no complete explicit matrix for all combinations of multiple components × pivot active/inactive × StaticOrigin true/false × allowed/denied CIDRs.

Do not add such tests until the intended semantics for mixed EQUAL/PIVOT ordering are checked against the authoritative formal contract. No mixed-transition semantics are invented in this audit.

## 4. Differential validator limitation

`verification/proof_validation/validate_o2_scope_reset.py` reports 69,560 instances and zero divergences, but its `REQUEST` predicate is an `aws:UserAgent` StringEquals value, not `aws:SourceIp`/IpAddress CIDRs. The validator creates a PIVOT_TRANSITION relation for boundary classification but does not provide a concrete produced `network_execution_origin`, and it does not pass `scenario_assumptions`/StaticOrigin to `PathEvaluationInput`. Therefore its O2 result supports SESSION/PRINCIPAL carry/reset and hop-local CONFIG/REQUEST string behavior over its generated cases; it does **not** by itself validate SourceIp CIDR rebinding, pivot allowed/denied IP semantics, or StaticOrigin behavior.

## 5. Executed checks

| Command | Actual result |
|---|---|
| `python -m pytest tests/research/test_equal_linkage.py tests/research/test_pivot_monotonicity.py tests/unit/test_decision_log.py -q` | **47 passed** (7 EQUAL + 6 PIVOT + 34 logging tests) |
| `python verification/proof_validation/validate_o2_scope_reset.py` | **69,560** generated/exhaustive instances; 59,842 UNSAT, 9,718 SAT, 0 unexpected UNKNOWN, 0 mismatches |
| `python verification/proof_validation/validate_o3_monotonicity.py` | **40,000** eligible prefix-extension cases; 12,236 UNSAT prefixes, 27,764 SAT prefixes, 0 counterexamples |
| `python verification/proof_validation/check_rdce_return_inventory.py` | **45** return sites: 1 SAT, 16 UNSAT, 28 UNKNOWN; structural checks 0 failures |

The targeted 47 tests are included in the 689-test conventional suite count and must not be added to it again.

## 6. Final assessment

- PIVOT denied-CIDR correction: **EMPIRICALLY SUPPORTED**.
- EQUAL SourceIp connected-component correction: **EMPIRICALLY SUPPORTED**.
- Complete mixed EQUAL/PIVOT ordering coverage: **OPEN**.
- O2 SourceIp/StaticOrigin implementation correspondence: **OPEN** beyond the separate focused pivot/EQUAL tests.
- End-to-end search engine integration: **BLOCKED** by missing original engine source.

No new production code was written during this audit; the Kimi-selected RDCE version was retained as part of archive reconciliation.
