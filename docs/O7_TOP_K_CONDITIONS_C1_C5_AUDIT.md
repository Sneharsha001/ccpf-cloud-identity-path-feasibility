# O7 — Individual Audit of Top-K Completeness Conditions C1–C5

**Date:** 2026-11-01
**Scope:** Condition-by-condition audit of the completeness decomposition introduced in `docs/O7_TOP_K_COMPLETENESS_PROOF.md` §2. This audit does not treat O3 Claims 2–3 as fully closed: Claim 2 is conditional under its explicit model assumptions and Claim 3 is OPEN because of the I1 Store Integrity mismatch. Each condition is assessed against the available contract, implementation and evidence; the missing production search source limits engine-level conclusions.
**Engine scope reminder:** `arf_rt/engine/paths.py` is absent from this archive. Statements about the search engine refer to the **documented algorithm** (`CCPF_FORMAL_DESIGN_GATE.md` §10.1–§10.2) and the CCPF integration layer that **is** present (`arf_rt/ccpf_bridge.py`, `arf_rt/temporal/path_filter.py`, `research/ccpf/rdce.py`).

---

## C1 — Feasibility Soundness (no false UNSAT)

**Governing obligation:** O1. **Requirement:** `RDCE(Φ(P)) = UNSAT ⟹ Φ(P) ⊢ ⊥`; equivalently, no physically feasible path is ever declared UNSAT.

**Audit findings:**
1. The RDCE returns UNSAT only at 16 machine-enumerated return sites (AST inventory, `verification/proof_validation/check_rdce_return_inventory.py`), each of which is an explicit contradiction check mapped to a contradiction lemma in `O3_CLAIM3_RDCE_STRUCTURAL_INDUCTION_PROOF.md` §4.3 (invariant I3).
2. **2026-11-01 defect record:** the historical EQUAL-trigger global accumulation produced false UNSAT verdicts on unlinked hops. Demonstrated by concrete counterexample, fixed via union-find linkage components, and pinned by `tests/research/test_equal_linkage.py` (7 tests). This was a genuine C1 violation in the pre-fix evaluator; the corrected evaluator eliminates it on the demonstrated input shape, and the O2 differential validator (69,560 instances) confirms no divergence from the reference scope model.
3. Historical property-based evidence from the prior environment: 17,262 generated examples, 15,342 passing, zero reported soundness violations. This campaign was not reproduced in the current environment because Hypothesis is unavailable; it is not included in the current 689-test total.

**Status: EMPIRICALLY SUPPORTED → strengthened to EMPIRICALLY SUPPORTED WITH MACHINE-ENUMERATED UNSAT SITES** (post-fix). A full formal soundness proof remains open (O1 §8); the in-fragment UNSAT sites are now exhaustively enumerated and individually justified, which closes the "unknown UNSAT provenance" audit gap.

## C2 — Feasibility Monotonicity (UNSAT prefixes stay UNSAT)

**Governing obligation:** O3. **Requirement:** `Φ(P) ⊢ ⊥ ⟹ Φ(P ∘ E) ⊢ ⊥` for every extension E, and the implementation must detect it.

**Audit findings:**
1. **Claim 1 (logical monotonicity):** PROVEN (classical conjunction monotonicity).
2. **Claim 2 (physical model / Lemma 2.1):** PROVEN UNDER EXPLICIT ASSUMPTIONS — structural induction over path length with five exhaustive transition cases (`O3_CLAIM2_LEMMA21_INDUCTIVE_PROOF.md`).
3. **Claim 3 (implementation):** OPEN — the current O3 Claim 3 proof has a strict I1 Store Integrity mismatch in the terminal IP-resolution pass (`O3_CLAIM3_RDCE_STRUCTURAL_INDUCTION_PROOF.md` §10).
4. **2026-11-01 defect record:** the differential validator found **15 counterexamples** (40,000 instances) — UNSAT prefixes whose contradiction lived on a pivot-rebound hop became SAT when an extension added an EQUAL transition (`skip_pivot` branch inconsistency). This was a genuine C2 violation. Fixed by discharging rebound-hop allowed **and** denied constraints against the concrete rebound IP in the branch-independent transition phase (Addendum C, `O3_CLAIM2_LEMMA21_INDUCTIVE_PROOF.md`); pinned by `tests/research/test_pivot_monotonicity.py` (6 tests).
5. Post-fix machine validation: 40,000 prefix/extension instances, 12,236 UNSAT prefixes, **0 counterexamples**.

**Status: CONDITIONAL / OPEN for implementation-level monotonicity**. Claim 1 is proven in the abstract; Claim 2 remains conditional under its model assumptions; Claim 3 is open pending the I1 proof repair. The 40,000-case validator is empirical evidence, not a universal proof.

## C3 — Score Invariance (feasible paths retain exact baseline `p_worst_q8`)

**Governing obligation:** O4. **Requirement:** CCPF must not modify the Q8 score of any path.

**Audit findings:**
1. **Mode A (active mode):** the CCPF bridge is purely observational; it neither mutates Q8 scores nor filters candidates (`arf_rt/ccpf_bridge.py`; INV-1). Score invariance holds **by construction** in Mode A.
2. Historical empirical evidence: 11 integration tests and zero score perturbations across the earlier 17,262 property examples (`O4_SCORE_INVARIANCE_FORMAL_PROOF.md` §6). The current archive does not contain the original engine search source/call site, so end-to-end production invariance is not re-certified here.
3. **Mode B (designed, disabled):** score invariance under active pruning requires that pruning not alter the score computation of surviving paths. The documented Mode B design filters eligibility only and does not touch score fields; a formal proof remains a Mode B authorization prerequisite (design gate §14).

**Status: EMPIRICALLY SUPPORTED (Mode A — by construction + tests); CONDITIONAL/OPEN for Mode B** (unchanged; not a Mode A gap).

## C4 — Tie-Break Preservation (relative ordering of equal-score paths)

**Governing obligation:** O5. **Requirement:** the documented tie-breakers (`path_length`, then lexicographic `edge_seq_str`, `COLLATE BINARY`) must order equal-score paths exactly as the baseline.

**Audit findings:**
1. **Mode A:** the bridge does not modify heap items, path IDs, edge sequences, or ordering fields (INV-2/INV-3); tie-break preservation holds **by construction**.
2. Historical empirical evidence: 642 unit tests and 17,262 property examples, with zero reported tie-break perturbations (`O5_TIE_BREAK_FORMAL_PROOF.md` §6). These are not the current run's category counts, and production heap correspondence remains blocked by the missing engine source.
3. **Mode B:** pruning removes heap entries; removals cannot perturb the relative order of surviving entries in a key-ordered min-heap, **provided** pruning never mutates surviving keys (C3) and never reorders pushes (the documented design pushes surviving candidates in the same neighbor iteration order). This is proved as a lemma in `O7_TOP_K_COMPLETENESS_FINAL_PROOF.md` §4 and machine-validated under the Mode-B oracle (1,491 pruned graphs, 0 order perturbations).
4. Project restriction 7 forbids changing scoring/ranking/path IDs/ordering/tie-breaking; no such change was made in this research cycle (both 2026-11-01 evaluator fixes touch only feasibility verdict computation, never scores or ordering).

**Status: EMPIRICALLY SUPPORTED (Mode A — by construction + tests); CONDITIONAL for Mode B** (conditional lemma proved in the final proof document; machine-validated).

## C5 — UNKNOWN Non-Perturbation (UNKNOWN preserves baseline rank/score)

**Governing obligation:** O8. **Requirement:** an UNKNOWN verdict must never demote, drop, or reorder a path.

**Audit findings:**
1. The RDCE emits UNKNOWN from 28 AST-enumerated sites (incl. the exception trap); UNKNOWN and UNSAT return sites are disjoint and use literal status constructors — no code path transforms UNKNOWN into UNSAT (corollary G3, AST-checked).
2. **Mode A:** the bridge treats UNKNOWN diagnostically; UNKNOWN paths are never pruned or rescored (INV-6; `CCPF_EVALUATOR_CONTRACT` §5.2).
3. **Mode B (designed):** the pruning filter consumes `UNSAT` only; `SAT`/`UNKNOWN` keep the path on the frontier with unchanged priority (design gate §10.2 item 3). The conditional completeness proof covers this explicitly.
4. Historical empirical evidence: 17,262 property examples and 642 unit tests, with zero reported UNKNOWN perturbations (`O8_UNKNOWN_NON_PERTURBATION_FORMAL_PROOF.md` §7). Current bridge-level checks support the passive design, but missing engine source prevents end-to-end recertification.

**Status: EMPIRICALLY SUPPORTED (Mode A — by construction + tests); CONDITIONAL for Mode B** (covered by the conditional proof).

---

## Audit Summary Matrix

| Condition | Governs | Mode A status (2026-11-01) | Mode B status | Change this cycle |
|---|---|---|---|---|
| C1 — no false UNSAT | O1 | **EMPIRICALLY SUPPORTED** (machine-enumerated UNSAT sites; EQUAL false-UNSAT defect fixed + pinned) | same (verdict layer) | **strengthened** (defect found & fixed) |
| C2 — monotonicity | O3 | **CONDITIONAL / OPEN** (Claim 3 I1 mismatch; 40,000-instance validation remains empirical) | OPEN pending soundness/monotonicity proof gates | **downgraded pending audit** |
| C3 — score invariance | O4 | **EMPIRICALLY SUPPORTED** (by construction in Mode A) | CONDITIONAL/OPEN | unchanged |
| C4 — tie-break | O5 | **EMPIRICALLY SUPPORTED** (by construction in Mode A) | CONDITIONAL (lemma proved, oracle-validated) | Mode B side strengthened |
| C5 — UNKNOWN non-perturbation | O8 | **EMPIRICALLY SUPPORTED** (by construction in Mode A) | CONDITIONAL (covered by conditional proof) | Mode B side strengthened |

**Blocking structure after this audit:** O7-A remains a theorem about the documented best-first algorithm and does not require an enabled pruning filter. C2 implementation-level monotonicity remains open for any pruning design because O3 Claim 3 I1 is unresolved. Mode B additionally requires C1–C5 proof gates, independent formal review, and explicit user authorization. **Mode B remains disabled.**

*Audit document: 2026-11-01. See `O7_TOP_K_COMPLETENESS_FINAL_PROOF.md` for the completeness theorem assembled from these conditions.*


## Reconciliation Audit Addendum — 2026-11-01 (O3 Claim 3 I1)

The O3 Claim 3 proof's I1 mismatch affects C2 as an implementation-level UNSAT-prefix monotonicity guarantee. The abstract conjunction-monotonicity lemma remains valid, and the 40,000-case prefix-extension validator still reports zero counterexamples, but these do not close the implementation proof. Update C2 to **CONDITIONAL / OPEN** for implementation claims until O3 Claim 3's Store Integrity invariant is repaired. This does not change O7-A's theorem about the documented Mode A best-first algorithm; it blocks any claim that real production Mode B pruning is proven safe.


## Current O3 dependency-validation note — 2026-11-01

The post-fix O3 40,000-trial / 12,236-UNSAT-prefix result above is retained as historical evidence. The current validator run attempts 40,000 trials, checks 36,777 applicable prefix extensions (11,781 UNSAT, 24,996 SAT), skips 3,223 initial UNKNOWN cases, and finds zero counterexamples. See `RDCE_MALFORMED_HOP_AND_TRANSITION_VALIDATION_AUDIT.md`. O7's source-level Top-K argument remains separately based on the actual recovered ARF-RT heap key and the 400-graph exhaustive differential check.
