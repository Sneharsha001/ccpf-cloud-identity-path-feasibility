# O7 — Exact Top-K Completeness: Final Proof

**Date:** 2026-11-01
**Source recovery update:** `arf_rt/engine/paths.py` is now available from the archived `temporal-context-dev` object tree; source correspondence is addressed in §9.
**Supersedes relationship:** Extends `docs/O7_TOP_K_COMPLETENESS_PROOF.md` (2026-10-29) and evaluates the condition audit `docs/O7_TOP_K_CONDITIONS_C1_C5_AUDIT.md` (2026-11-01). The model-level theorem and per-instance validator are documented below; O3 Claim 3 remains OPEN, and this document does not claim that all C1–C5 implementation premises have been closed.
**Engine scope:** `arf_rt/engine/paths.py` is absent from this archive. The theorem is proved for the **documented algorithm** (`CCPF_FORMAL_DESIGN_GATE.md` §10.1–§10.2) and is compared by an executed Python validator against a reference implementation of that documented algorithm; it is labeled accordingly throughout.

---

## 1. Statement

**Theorem O7-A (Mode A / baseline top-K completeness of the documented search).**
Let $\mathcal{P}$ be the finite set of complete source→target simple paths, each scored and keyed by
$$\text{key}(P) = \big(-p_{\text{worst\_q8}}(P),\ \text{path\_length}(P),\ \text{edge\_seq\_str}(P)\big)$$
(design gate §10.2). The documented best-first search (heap ordered by `key`, visited-set cycle prevention, stop after $K$ target-reaching pops) returns exactly the $K$ smallest elements of $\mathcal{P}$ under `key`, in order — provided $|\mathcal{P}| \ge K$; otherwise all of $\mathcal{P}$ in order.

**Theorem O7-B (conditional Mode B completeness).**
If C1 (soundness), C2 (monotonicity), C3 (score invariance), C4 (tie-break preservation), C5 (UNKNOWN non-perturbation) hold, then the feasibility-pruned search returns exactly the $K$ smallest **feasible** complete paths under `key`, in order.

## 2. Supporting Lemmas

**Lemma KEY-MON (key monotonicity under extension).** Let $P' = P \circ e$ be any single-edge extension. Then $\text{key}(P') \ge_{\text{lex}} \text{key}(P)$, with strict inequality.

*Proof.* Compare components lexicographically:
1. Primary: $-p_{\text{worst\_q8}}(P') \ge -p_{\text{worst\_q8}}(P)$ by Lemma Q8-MON (`O6_SEARCH_BOUND_ADMISSIBILITY_FINAL_PROOF.md` §2; computationally checked on 139,995,988 pairs, 0 violations), since $p_{\text{worst\_q8}}$ is non-increasing under extension. If $-p' > -p$, done.
2. Secondary: if $p' = p$, then $\text{path\_length}(P') = \text{path\_length}(P) + 1 > \text{path\_length}(P)$. Done.
3. Tertiary: not reached for a proper extension (lengths differ), but note $\text{edge\_seq\_str}(P)$ is a proper string prefix of $\text{edge\_seq\_str}(P')$ (canonical join of edge IDs), so the tertiary component also respects lexicographic prefix order. $\blacksquare$

**Lemma TERM (termination).** The documented search terminates: each heap entry carries a `visited` set; expansions only reach unvisited nodes, so every pushed path is simple, and the number of simple paths in a finite graph is finite. Heap pops strictly decrease heap contents modulo finite pushes; the stopping condition ($K$ target pops or empty heap) is therefore reached. $\blacksquare$

**Lemma EXTRACT (best-first extraction).** When the search pops a target-reaching path $P$, every complete path $Q \in \mathcal{P}$ not yet returned satisfies $\text{key}(Q) \ge \text{key}(P)$.

*Proof.* Let $Q$ be unreturned. Consider the longest prefix $Q_j$ of $Q$ that was pushed to the heap (the source prefix is always pushed; induction over expansions preserves existence while $Q$ is unreturned: whenever $Q_j$ is popped and $Q_j \neq Q$, $Q_{j+1}$ is pushed). Case (i): $Q_j = Q$ sits in the heap when $P$ is popped; heap minimality gives $\text{key}(Q) \ge \text{key}(P)$. Case (ii): $Q_j$ is a proper prefix still in the heap; heap minimality gives $\text{key}(Q_j) \ge \text{key}(P)$, and Lemma KEY-MON (inductively over $Q \setminus Q_j$) gives $\text{key}(Q) \ge \text{key}(Q_j) \ge \text{key}(P)$. Case (iii): $Q_j$ was popped but not expanded because $Q_j$ reaches a target — then $Q_j = Q$ was already returned, contradiction. $\blacksquare$

## 3. Proof of Theorem O7-A

By TERM the search is finite. By EXTRACT, the $i$-th target-reaching pop is a smallest not-yet-returned complete path under `key`; induction on $i = 1 \dots K$ yields exactly the $K$ smallest elements in order. If $|\mathcal{P}| < K$, the heap empties after returning all of $\mathcal{P}$, again in order. $\blacksquare$

*Remarks.* (a) Correlation-group deduplication (design gate §10.1 item 3) is path-local and folded into $p_{\text{worst\_q8}}(P)$; it does not affect KEY-MON, whose proof only uses that extension factors lie in $[0, \text{Q8}]$ — the dedup factor is exactly $\text{Q8}$. (b) Underflowed zero-score paths carry key component $-0 = 0$ and compete normally; no special-casing exists in the documented algorithm, so they are covered without further assumptions. (c) In Mode A, the available CCPF bridge is designed as a purely observational post-search annotation layer. However, the original `arf_rt/engine/paths.py` source and the actual bridge call site are absent from the supplied archives; therefore the correspondence between the shipped search and the documented search is not verified, and Theorem O7-A is not yet transferred to the production engine.

## 4. Proof of Theorem O7-B (conditional)

Assume C1–C5. Let $\mathcal{F} \subseteq \mathcal{P}$ be the feasible complete paths.

1. **No feasible path is pruned.** Suppose a prefix $S$ of some $Q \in \mathcal{F}$ is pruned: $\text{RDCE}(\Phi(S)) = \text{UNSAT}$. By C1, $\Phi(S) \vdash \bot$; by C2 applied along $Q \setminus S$, $\Phi(Q) \vdash \bot$ — contradicting $Q \in \mathcal{F}$.
2. **Every infeasible path may be pruned without consequence.** Pruning removes only paths outside $\mathcal{F}$ (by step 1, it cannot remove anything inside).
3. **Ordering of survivors is unperturbed.** The heap orders by `key`. By C3, keys of surviving paths are unchanged; by C4, tie-break fields of survivors are unchanged; removing heap entries does not alter the relative order of the remaining entries in a key-ordered min-heap (removal is order-filtering, not reordering). By C5, UNKNOWN-verdict paths are never pruned or rescored, so they survive with identical keys.
4. Apply Theorem O7-A to the surviving frontier: the pruned search returns the $K$ smallest elements of $\mathcal{F}$ under `key`, in order. $\blacksquare$

**Condition status (2026-11-01, per the C1–C5 audit):**

| Condition | Status | Blocking for Theorem O7-B? |
|---|---|---|
| C1 | EMPIRICALLY SUPPORTED (machine-enumerated UNSAT sites; EQUAL defect fixed) | Premise satisfied empirically; full O1 formal proof open |
| C2 | **OPEN for implementation-level monotonicity** (O3 Claim 3 I1 mismatch; model-level conjunction argument remains conditional) | not established for Mode B |
| C3 | EMPIRICALLY SUPPORTED (Mode A, by construction); Mode B formal proof open | **open for Mode B** |
| C4 | EMPIRICALLY SUPPORTED (Mode A, by construction); Mode B removal-filtering lemma proved in §4 step 3 | satisfied conditionally |
| C5 | EMPIRICALLY SUPPORTED (Mode A, by construction); covered by §4 step 3 | satisfied conditionally |

## 5. Exhaustive Machine Validation (documented-algorithm scope)

`verification/proof_validation/validate_o7_topk.py` implements the documented algorithm verbatim (heap key, Q8 updates, dedup, visited-set, stop-at-$K$) and compares it against brute-force enumeration of **all** simple source→target paths scored and ordered identically, plus a Mode-B simulation using a **perfect UNSAT oracle** (prune a prefix iff every completion is infeasible — exactly the C1∧C2 ideal).

**Results (2026-11-01, seed 20261101):**

| Metric | Value |
|---|---|
| Random graphs validated (4–7 nodes, mixed α/β incl. tiny weights, correlation groups) | **1,570** (each with ≥ 3 complete target paths) |
| Complete paths enumerated & compared | **9,507** |
| $K$ range sampled per graph | 1–5 |
| A-vs-B (model vs brute force) mismatches | **0** |
| Mode-B oracle graphs exercised (≈50% of paths declared infeasible) | **1,491** |
| Mode-B oracle mismatches | **0** |
| Zero-score (Q8 underflow) paths exercised | **384** |
| Validator-reported KEY-MON-labelled checks (prefix-structure only; not numeric score checks) | 9,507 |

This is exhaustive per instance (every complete path is enumerated and the exact ordered top-$K$ sequence is compared, not just set membership), and it deliberately exercises the regimes the design gate flags as hazardous: underflow zero-score competition, correlation dedup, equal-score tie-breaks, and heavy pruning. The reported KEY-MON label is qualified by the reconciliation addendum: those 9,507 checks are not numeric parent/child score-monotonicity tests.

## 6. Limitations (stated exactly)

1. **Documented-algorithm scope.** The engine source is not in this archive; Theorem O7-A and the validation target the documented algorithm (design gate §10.2, prior audit tag "[VERIFIED in paths.py]"). If the real engine diverges from §10.2 (e.g., different heap key, depth bounds, or early termination), the theorem must be re-examined. Because the production source is absent, the actual presence or absence of divergence cannot be established; this is a source-availability blocker, not evidence of equivalence.
2. **Finite graphs, simple paths.** The theorem assumes a finite graph and the documented visited-set discipline (simple paths only). Cyclic-path semantics would require a different model and is outside the documented algorithm.
3. **Mode B remains disabled.** Theorem O7-B is conditional; its C1 premise is empirical and its C3 premise is open on the Mode B side; design gate §14 Gates 1 and 4 are unmet (formal O7 review + explicit user authorization). **Mode B stays disabled.**

## 7. Final Classification

**O7: PROVEN UNDER EXPLICIT ASSUMPTIONS (Mode A / documented algorithm); CONDITIONAL (Mode B)** — upgraded 2026-11-01 from OPEN.

- Theorem O7-A: proven (KEY-MON, TERM, EXTRACT) and compared exhaustively per generated instance on 1,570 tractable instances with 0 mismatches.
- Theorem O7-B: a conditional implication assuming C1–C5; the current audit does not establish all implementation premises because C2 depends on the open O3 Claim 3 I1 proof. The perfect-oracle experiment has 0 model mismatches but does not discharge those proof obligations.
- **Explicit assumptions:** documented-algorithm scope; Q8 arithmetic as specified; C1's empirical evidence base; C2's explicit assumptions; Mode A observational discipline of the bridge (INV-1/2/3/6).
- **Not claimed:** completeness of any engine implementation diverging from design gate §10.2; Mode B authorization.

---

*Final proof document: 2026-11-01. Validation: `verification/proof_validation/validate_o7_topk.py` (PASS).*


## 8. Reconciliation Audit Addendum (2026-11-01)

The reference-model validator was re-executed: **1,570 generated graphs, 9,507 complete paths, zero Mode-A model-vs-brute-force top-K mismatches, 1,491 idealized perfect-oracle cases, and zero oracle mismatches**. This is exhaustive per generated instance, not exhaustive over all finite graphs or the missing production engine. The Mode B oracle uses complete-path knowledge to prune a prefix only when every enumerated completion is classified infeasible; it is an idealized model oracle, not the CCPF evaluator or an enabled production mode.

**KEY-MON reporting correction:** the validator prints 9,507 “KEY-MON spot checks”, but the score-related variable in that block is tautological and unused; the actual active check tests only the edge-sequence prefix relation. Therefore those 9,507 checks must not be described as numerical parent/child score monotonicity tests. The separate Q8 validator (139,995,988 pairs, zero violations) is the relevant executed arithmetic evidence.

**Production correspondence correction:** although the bridge function is documented as post-search and observational, the archive does not include `arf_rt/engine/paths.py` or the call site. Thus the statement that the shipped search is the documented search cannot currently be verified. O7-A remains a theorem about the documented algorithm under its assumptions; its application to the production engine is **BLOCKED** pending source recovery.

**Updated classification:** PROVEN UNDER EXPLICIT ASSUMPTIONS for the documented algorithm; BLOCKED for production correspondence; CONDITIONAL for Mode B (not authorized). No theorem-prover proof was executed.


## 9. Source-Recovery Addendum — Actual `search_top_k()` Completeness (2026-11-01)

This addendum supersedes §§1–3 and §6–§7 wherever they say that source correspondence is blocked because `arf_rt/engine/paths.py` is absent. The archived branch source is now recovered and inspected. See `docs/ARF_RT_SOURCE_RECOVERY_AND_SEARCH_AUDIT.md` for provenance and the full line-level inventory.

### 9.1 Concrete search key and domain

The actual heap entry begins with `(-p_worst_partial_q8, path_length, seq_str)` (`arf_rt/engine/paths.py:145–161`, `230–244`). For every positive-length target-reaching path, `seq_str` is `canonical_json(edge_ids)` (`paths.py:167–184`, `230–232`). Thus the returned terminal order is exactly: (1) descending `p_worst_q8`; (2) ascending path length; (3) ascending canonical JSON edge sequence. `p_best_q8` is carried in state and output but is not a priority component.

The eligible candidate domain is the set of positive-length directed simple paths from a configured start node to a target node, with length at most `max_depth`, where the terminal node is the first target reached after at least one edge. The source's `visited` set excludes repeated nodes (`paths.py:190–192`), and target-reaching states are recorded and not expanded (`paths.py:167–184`). A root at depth zero is not terminal even if its node is also in the target set, because the source additionally requires `plen > 0`.

### 9.2 Correct prefix argument (replaces the prior string-prefix assertion)

Let `P` be an eligible terminal path, and let `S` be any proper prefix before its first target node. Every edge extension has factor in `[0,Q8]` or is a path-local duplicate with neutral factor `Q8`; the O6 lemma therefore gives `p(S) >= p(P)`. Also `|S| < |P|`. The heap's primary component is `-p`, so a strictly larger prefix score places `S` earlier than `P`; if their scores are equal, the heap's second component (shorter path length) places `S` earlier. Hence every proper prefix sorts before its extension in the heap.

The earlier document's assertion that `canonical_json(S)` is a proper string prefix of `canonical_json(P)` is **incorrect in general**: JSON array closing brackets and commas prevent that property. It is unnecessary. The path-length component resolves equal-score prefix/extension ties before the tertiary string component is compared. This addendum replaces the old KEY-MON argument accordingly.

### 9.3 Top-K extraction theorem

Every eligible path's proper prefixes are simple, nonterminal and within the depth limit, so they are eligible for expansion. The root is initially pushed. Inductively, when a proper prefix is popped, the algorithm expands every outgoing edge whose destination is not already visited and pushes the next prefix.

Suppose a target path `P` is popped while an unreturned eligible target path `Q` ranked ahead of `P` still exists. Follow Q's prefix chain from its root and choose the first prefix `S` on that chain that has been pushed but not yet popped; such an `S` is in the heap. By the prefix inequality, `p(S) >= p(Q)`, and `|S| < |Q|`. Since Q ranks ahead of P, either `p(Q)>p(P)`, or the scores are equal and Q is shorter than P, or the scores and lengths are equal and Q has a lexicographically smaller canonical sequence. If `p(Q)>p(P)`, then `S` has strictly larger score than P and its primary heap component is earlier. If `p(Q)=p(P)`, then either `p(S)>p(P)` (again earlier by the primary component), or `p(S)=p(P)` and `|S|<|Q|<=|P|`, so S is earlier by the path-length component. Thus S must be popped before P. When it is popped, S is nonterminal and has a remaining edge of Q to expand, so the next Q prefix is pushed. Repeating this finite argument shows Q is generated before P. Its terminal heap key is better than P's, so it must also be popped before P, a contradiction. Therefore each target pop is the smallest not-yet-returned eligible path. By induction, stopping at `k` target pops returns the exact top `k`; if fewer than `k` candidates exist, the heap empties after returning all candidates.

The argument relies on the O6 prefix-score upper bound, a finite graph, simple-path discipline, positive `k`/`max_depth`, valid edge probability inputs, a correlation result consistent with the current edge data, and stable search state for the invocation. It covers zero-Q8 scores: after underflow, descendants may remain at zero, and shorter prefixes still sort before longer zero-score completions. No score-zero path is pruned by the ranking logic.

### 9.4 Differential validation of the actual source

The new validator `verification/proof_validation/validate_o7_actual_search.py` creates each scenario through the actual Pydantic seed loader, replay adapter and SQLite storage; computes actual correlation representatives; calls the real `search_top_k()` with CCPF candidate audit disabled; and compares the result against a separate DFS enumerator of every eligible simple first-hit path, sorted by the specified terminal rank key. The brute-force algorithm does not use the production heap or stop-at-K search.

**Execution result (seed 20261101):**

| Metric | Result |
|---|---:|
| Generated graphs | 400 |
| Graphs compared | 400 |
| Eligible paths enumerated | 2,111 |
| Graphs with linked constraint groups | 398 |
| Maximum eligible paths in one graph | 43 |
| Zero-Q8-score candidates in returned Top-K lists | 38 |
| Graph mismatches | 0 |

Command: `python verification/proof_validation/validate_o7_actual_search.py` — **PASS**. This is finite differential validation of actual source behavior, not exhaustive over all finite graphs and not a machine-checked theorem.

The separate Q8 arithmetic validator also passed: 139,995,988 input pairs, zero monotonicity violations, and 10 million neutral-factor identity samples.

### 9.5 Revised O7 classification

- **O7 baseline Top-K completeness:** **PROVEN under explicit assumptions** for the recovered actual ARF-RT implementation; source correspondence is no longer blocked. The mathematical proof uses the actual heap key, Q8 extension bound and simple-path expansion semantics. The 400-graph differential run provides empirical corroboration.
- **Earlier abstract-model validation:** remains useful as separate evidence (1,570 reference-model graphs and 9,507 paths) but is not a substitute for the new production-source comparison. The reported 9,507 KEY-MON-labelled checks still do not test numeric parent/child score monotonicity; the Q8 validator is the relevant arithmetic check.
- **O7 Mode B pruning theorem:** **CONDITIONAL / NOT AUTHORIZED**. The result above proves the baseline Top-K search ordering, not safe feasibility pruning. C1–C5 and O1/O3 requirements remain separate.
- **Machine-checked proof:** not claimed; no Lean, Coq, Isabelle or SMT proof was run.

Mode B remains disabled.
