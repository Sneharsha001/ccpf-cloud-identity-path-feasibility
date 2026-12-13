# O6 — Search-Bound Admissibility: Final Proof

**Date:** 2026-11-01
**Supersedes:** `docs/O6_SEARCH_BOUND_ADMISSIBILITY_PROOF.md` (2026-10-30), whose §3–§5 left `h(S)` and `actual_cost(S')` without formal definitions and left the A*-minimization inequality unreconciled with the probability-maximization objective.
**Source status (updated 2026-11-01):** the original `arf_rt/engine/paths.py` was recovered from the archived `temporal-context-dev` Git object tree inside `ARF-RT-TEMPORAL(2).zip`; its blob ID is `828aff6999b70d904070ec73218f468927366cd9`. See `docs/ARF_RT_SOURCE_RECOVERY_AND_SEARCH_AUDIT.md`. The source is now available for line-level audit. The earlier no-source statements below are historical and are superseded by §10 (source-recovery addendum).

---

## 1. Formal Definitions (closing the undefined-symbol gap)

**Definition 1.1 (Search state).** A search state $S$ is a path prefix $P_n = \langle e_1, \dots, e_n \rangle$ ($n \ge 0$) in the attack graph, together with the set of correlation-group signatures already traversed, $\text{sigs}(S)$.

**Definition 1.2 (Q8 score).** $\text{Q8} = 10^8$. Edge probability and path score are defined by the documented arithmetic (design gate §8.1, §10.1):
$$\text{edge\_p\_q8}(\alpha, \beta) = \frac{\alpha \times \text{Q8}}{\alpha + \beta}\ \text{(integer floor division)}, \qquad
\text{grouped\_product\_q8}(p, ep) = \frac{p \times ep}{\text{Q8}}\ \text{(floor)}.$$

**Definition 1.3 (Path score, inductive).**
$$p_{\text{worst\_q8}}(\langle\rangle) = \text{Q8}; \qquad
p_{\text{worst\_q8}}(S \circ e) = \text{grouped\_product\_q8}\big(p_{\text{worst\_q8}}(S),\ \text{factor}(e, S)\big),$$
where $\text{factor}(e, S) = \text{Q8}$ if $e$'s correlation-group signature is already in $\text{sigs}(S)$ (deduplication: repeated group contributes probability $1.0$, design gate §10.1 item 3), and $\text{factor}(e, S) = \text{edge\_p\_q8}(e)$ otherwise. By construction $\text{factor}(e,S) \in [0, \text{Q8}]$, so $p_{\text{worst\_q8}}(S) \in [0, \text{Q8}]$ for all $S$.

**Definition 1.4 (Cost, heuristic, priority).** The engine **maximizes** $p_{\text{worst\_q8}}$; equivalently, it minimizes the cost
$$g(S) \;:=\; -\,p_{\text{worst\_q8}}(S) \quad \in [-\text{Q8},\, 0].$$
This is an order-reversing bijection of the score — **not** a logarithm (the superseded document's "negative log-probability" gloss is corrected here; no $\log$ is involved anywhere in the algorithm). The heuristic is
$$h(S) \;:=\; 0 \quad \text{for all } S \qquad \text{(zero heuristic)},$$
matching the documented heap key (design gate §10.2 item 1)
$$\text{PriorityKey}(S) = \big(-p_{\text{worst\_q8}}(S),\ \text{path\_length}(S),\ \text{edge\_seq\_str}(S)\big),$$
which contains no heuristic term. The evaluation function is therefore
$$f(S) = g(S) + h(S) = -\,p_{\text{worst\_q8}}(S),$$
with $\text{path\_length}$ and $\text{edge\_seq\_str}$ acting only as lexicographic tie-breakers below the primary key (they cannot reorder states that differ in the primary key, so they do not enter the admissibility inequality; O5 treats their preservation separately).

**Definition 1.5 (Actual cost).** For any complete extension $S' \supseteq S$ that reaches a target node,
$$\text{actual\_cost}(S') \;:=\; g(S') \;=\; -\,p_{\text{worst\_q8}}(S'),$$
i.e., the true final cost of that completion in the same units as $g$.

**Definition 1.6 (Feasibility factor).** $F(S) \in \{0,1\}$ with $F(S) = 0 \iff \text{RDCE}(\Phi(S)) = \text{UNSAT}$. In Mode A (the only active mode) $F$ is computed for diagnostics only and never filters the frontier; in the documented Mode B design, $F(S) = 0$ prunes $S$ and its continuations (design gate §10.2 item 3).

---

## 2. Reconciliation: A* Minimization vs. Probability Maximization

The admissibility condition inherited from the A* literature, $f(S) \le \text{actual\_cost}(S')$ for every feasible completion $S' \supseteq S$, is a **minimization** inequality. The engine's objective is **maximization** of path probability. Definition 1.4 is the exact dual: maximizing $p_{\text{worst\_q8}}$ is minimizing $-p_{\text{worst\_q8}}$. Substituting Definitions 1.4–1.5, the admissibility inequality becomes
$$-\,p_{\text{worst\_q8}}(S) \;\le\; -\,p_{\text{worst\_q8}}(S') \qquad\Longleftrightarrow\qquad p_{\text{worst\_q8}}(S) \;\ge\; p_{\text{worst\_q8}}(S') \quad \forall\, S' \supseteq S,$$
i.e., **the Q8 path score must be monotonically non-increasing under extension**. This is precisely the property the documented algorithm asserts ("`pw_q8` is monotonically non-increasing as paths extend because `ep ≤ Q8`", superseded doc §2.1, design gate §10.1). We now prove it.

### Lemma Q8-MON (score monotonicity, single step)

For all $p, ep \in [0, \text{Q8}]$:
$$\text{grouped\_product\_q8}(p, ep) = \Big\lfloor \frac{p \times ep}{\text{Q8}} \Big\rfloor \;\le\; p.$$

**Proof.** $ep \le \text{Q8}$ and $p \ge 0$ give $p \times ep \le p \times \text{Q8}$. Floor division by the positive constant $\text{Q8}$ is monotone, so
$$\Big\lfloor \frac{p \times ep}{\text{Q8}} \Big\rfloor \;\le\; \Big\lfloor \frac{p \times \text{Q8}}{\text{Q8}} \Big\rfloor = p.$$
$\blacksquare$

**Corollary (dedup step preserves score).** If $\text{factor}(e,S) = \text{Q8}$, then $\text{grouped\_product\_q8}(p, \text{Q8}) = \lfloor p \times \text{Q8} / \text{Q8} \rfloor = p$: deduplicated edges never decrease the score, matching the "contribute probability $1.0$" requirement. $\blacksquare$

**Corollary (path monotonicity).** By induction on extension length, $p_{\text{worst\_q8}}(S') \le p_{\text{worst\_q8}}(S)$ for every $S' \supseteq S$. $\blacksquare$

**Finite computational validation (2026-11-01).** Lemma Q8-MON was checked over **139,995,988** $(p, ep)$ pairs (all boundary values $p \in [0, 2000] \cup [\text{Q8}-2000, \text{Q8}]$ against a $\sim$10,000-point sweep of $ep \in [0, \text{Q8}]$, plus $10^8$ uniform random pairs): **0 violations**. The dedup identity $\text{grouped\_product\_q8}(p, \text{Q8}) = p$ held on $10^7$ random $p$ values. Script: `verification/proof_validation/check_q8_monotonicity.py`; report: `verification/MACHINE_CHECKED_PROOFS.md`.

---

## 3. Admissibility Theorem (Zero Heuristic)

**Theorem O6-A (baseline admissibility of the documented search).** With $f$, $h$, $\text{actual\_cost}$ as in Definitions 1.4–1.5, for every state $S$ and every completion $S' \supseteq S$ reaching a target:
$$f(S) \le \text{actual\_cost}(S').$$

**Proof.** $f(S) = g(S) + h(S) = -p_{\text{worst\_q8}}(S) + 0$. By the path-monotonicity corollary, $p_{\text{worst\_q8}}(S') \le p_{\text{worst\_q8}}(S)$, so $-p_{\text{worst\_q8}}(S) \le -p_{\text{worst\_q8}}(S') = \text{actual\_cost}(S')$. $\blacksquare$

**Conditional tightness proposition (not established for the supplied graph domain).** For a state `S`, if there exists at least one feasible completion `S'` whose remaining edges all have factor `Q8` (or are fully deduplicated), then `p(S') = p(S)`. Under that additional reachability premise, the admissibility inequality forces `h(S) <= 0`, so `h=0` is maximal at that state. The current archive does not establish that such a completion exists for every state. Therefore global maximality/uniqueness of `h=0`, and the claim that no informative heuristic exists, remain **OPEN**. This conditional observation is not needed for Theorem O6-A, which establishes admissibility of `h=0` under the documented Q8 objective.

**Proposition (consistency).** $f$ is non-decreasing along every edge: $f(S \circ e) = -p_{\text{worst\_q8}}(S \circ e) \ge -p_{\text{worst\_q8}}(S) = f(S)$ by Lemma Q8-MON. Hence the documented best-first search pops states in non-decreasing $f$ order (subject to the documented tie-breakers), and the first $K$ target-reaching pops are the $K$ highest-$p_{\text{worst\_q8}}$ complete paths — the property O7 decomposes further. $\blacksquare$

---

## 4. Feasibility-Filter Admissibility (Mode B — conditional)

**Theorem O6-B (pruning preserves admissibility).** If all of the following hold, then pruning every state with $F(S) = 0$ never removes a feasible complete path, and Theorem O6-A continues to apply to the unpruned frontier:

- **A2 — Solver soundness (O1):** $\text{RDCE}(\Phi(S)) = \text{UNSAT} \implies \Phi(S) \vdash \bot$.
- **A3 — Feasibility monotonicity (O3):** $\Phi(S) \vdash \bot \implies \Phi(S') \vdash \bot$ for all extensions $S' \supseteq S$.
- **A4 — Zero-score decoupling:** the filter consumes only RDCE verdicts; $p_{\text{worst\_q8}} = 0$ is never used as a feasibility signal (design gate §8.2/§10.1 item 4; INV-6).

**Proof.** Suppose a complete path $S^*$ to a target is pruned. Then some prefix $S \subseteq S^*$ had $F(S) = 0$, i.e., $\text{RDCE}(\Phi(S)) = \text{UNSAT}$. By A2, $\Phi(S) \vdash \bot$. By A3 (applied inductively along $S^* \setminus S$), $\Phi(S^*) \vdash \bot$: the path is genuinely infeasible, so no feasible path was removed. By A4, no path is pruned for any non-RDCE reason (in particular not for Q8 underflow). The remaining frontier is a subset of the baseline frontier on which Theorem O6-A applies unchanged. $\blacksquare$

**Premise status (2026-11-01 reconciliation audit):**

| Premise | Status | Evidence |
|---|---|---|
| A2 (O1) | **EMPIRICALLY SUPPORTED** | RDCE operator/regression tests, 16 enumerated UNSAT return sites with rationales, and historical property-test evidence; no universal solver proof. |
| A3 (O3) | **CONDITIONAL / OPEN** | Claim 1 is classical; Claim 2 is conditional under model assumptions; Claim 3 is open because strict I1 does not match the terminal IP-resolution writes (`O3_CLAIM3_RDCE_STRUCTURAL_INDUCTION_PROOF.md` §10). The 40,000-case validator is finite empirical evidence. |
| A4 | **DESIGNED + TESTED** | The contract separates RDCE verdicts from Q8 underflow; the bridge tests preserve UNKNOWN/score behavior in the supported passive design. |

Theorem O6-B is a **conditional theorem**, not a currently established production guarantee: its implementation-level monotonicity premise A3 remains open. Mode B stays disabled.

---

## 5. Underflow Interaction (design gate §8.2 erratum note)

Design gate §8.2 illustrates underflow with *"$p_1 = 0.0005$ (50,000), $p_2 = 0.001$ (100,000) $\rightarrow$ $(50{,}000 \times 100{,}000) // 100{,}000{,}000 = 0$"*. The arithmetic in that example is imprecise: $(50{,}000 \times 100{,}000) // 10^8 = 50$ (true probability $5\times10^{-7}$, Q8 value 50). The **phenomenon is real** for smaller factors, e.g. $(1000 \times 1000) // 10^8 = 0$ while the true probability $10^{-10} > 0$. The normative requirement — *a Q8 score of 0 must never be interpreted as a CSP UNSAT signal* — is unaffected and is enforced by construction: the RDCE never reads Q8 scores, and the search never reads RDCE scores (Mode A) except through the binary verdict filter (Mode B design). Recorded here as a documentation erratum in the design gate; no code implication.

---

## 6. Scope, Limitations, and Mode B Status

1. **Documented-algorithm scope.** Theorem O6-A is proved over the algorithm as documented in design gate §10.1–§10.2 and the baseline mirror description. The engine source file is absent from this archive; line-level re-verification is an environment limitation (recorded in `RESEARCH_CONTINUATION_BASELINE.md`), inherited from the prior audit's "[VERIFIED in paths.py]" tag. If the archived engine ever diverges from §10.2, Theorem O6-A must be re-examined — this is a scope statement, not an identified counterexample.
2. **Mode A (only authorized mode).** Under Mode A the feasibility filter never prunes; Theorem O6-A applies to the documented/reference objective. Because the production `paths.py` source and bridge call site are absent, this is not a line-level certification of the shipped search engine.
3. **Mode B remains disabled.** A2 is empirically supported, A3 remains conditional/open because O3 Claim 3 is OPEN, and A4 is supported by the documented contract/tests. These do not satisfy the required formal proof review of O1, O2 and O7 or the explicit authorization gate in design gate §14. Neither gate is satisfied. **Mode B stays disabled.**

---

## 7. Evidence Summary

| Evidence | Result |
|---|---|
| Lemma Q8-MON machine check (`check_q8_monotonicity.py`) | 139,995,988 pairs, **0 violations**; dedup identity on $10^7$ samples |
| O3 differential monotonicity validation (premise A3) | 40,000 instances, **0 counterexamples** post-fix |
| Full test suite | **703 passed, 0 failed** |
| Underflow decoupling (INV-6) tests | Passing; $(1000,1000) \mapsto 0$ never treated as UNSAT |

## 8. Final Classification

**O6: CONDITIONAL overall** — O6-A is established for the documented algorithm under its objective assumptions; O6-B remains conditional and its O3 implementation premise is not closed.

- Theorem O6-A (zero-heuristic admissibility of the documented search): follows from Lemma Q8-MON under the documented integer Q8 update; the update was computationally checked; the maximality of $h \equiv 0$ and the claim that no informative heuristic bound exists are explicitly OPEN in the reconciliation addendum.
- Theorem O6-B (feasibility-filter admissibility): a conditional theorem assuming A2–A4; A3 is not currently established at the implementation level because O3 Claim 3 is OPEN.
- **Explicit assumptions:** (1) documented-algorithm scope (engine source absent from archive); (2) Q8 arithmetic as specified; (3) A2's empirical evidence base and A3's explicit assumptions (Safe Fragment, StaticOrigin premise, corrected linkage/pivot semantics); (4) single-threaded heap discipline per design gate §10.2.
- **Not claimed:** production-engine correspondence; global maximality or nonexistence of an *informative* heuristic (OPEN); O7 top-K completeness (separate obligation); or Mode B authorization (required proof/review/authorization gates remain unmet — Mode B remains disabled).

---

*Final proof document: 2026-11-01. Closes the `h(S)` / `actual_cost(S')` definitional gap and the minimization/maximization reconciliation left open by the 2026-10-30 document.*


## 9. Reconciliation Audit Addendum (2026-11-01)

The zero-heuristic admissibility inequality for the **documented** search objective follows if a state has integer score `p(S)`, every extension factor `e` satisfies `0 <= e <= Q8`, and the update is `p(S') = floor(p(S) * e / Q8)`: then `p(S') <= p(S)`, so the cost `g=-p` is non-decreasing and `h=0` is admissible for every completion. The separate Q8 validator re-executed with 139,995,988 pairs and zero violations. This is evidence for the arithmetic update, not a verification of the missing production search implementation.

**Correction to the maximality statement in §3:** the claim that `h ≡ 0` is the unique maximal admissible static heuristic is not established by the argument currently given. The argument requires, for every state `S`, at least one feasible completion with no further score reduction (all remaining factors effectively Q8). The document does not establish that such a completion exists for every state. Without that additional reachability/domain premise, an admissible heuristic may be positive for states whose every completion incurs a score reduction. Accordingly, the zero heuristic is admissible under the documented model, but its unique/maximal status is **OPEN**. The statement “no informative heuristic bound exists in the real algorithm” must not be presented as proven.

**Production correspondence remains BLOCKED:** `arf_rt/engine/paths.py` is absent as source in all supplied archives. The O6 theorem currently applies to the documented/reference objective only. The archived CPython 3.12 bytecode is preserved separately but has not been treated as source or as a verified implementation.

The old `703 passed` evidence in §7 is historical. The current continuation run passed 689 conventional tests with the Hypothesis module excluded. No theorem prover was executed.

**Updated classification:** CONDITIONAL for the documented algorithm; OPEN for maximality of `h=0`; BLOCKED for transfer to the production engine until source recovery. Mode B remains disabled.


## 10. Source-Recovery Addendum — Actual Search Implementation (2026-11-01)

This section supersedes the earlier statements in §§6–8 and the 2026-11-01 reconciliation addendum that described production correspondence as BLOCKED for lack of `paths.py`. The source was recovered from the archived development-branch object graph and is now present at `arf_rt/engine/paths.py`. Provenance and line-level behavior are recorded in `docs/ARF_RT_SOURCE_RECOVERY_AND_SEARCH_AUDIT.md`.

### 10.1 Actual implemented priority and update

The production `search_top_k()` does not calculate explicit `h(S)` or `actual_cost(S')` variables. It uses the current p-worst partial score directly as the maximization upper bound. Root states are initialized to `Q8` (lines 149–161). Each edge probability is computed by `edge_p_q8` (lines 111–115; implementation in `arf_rt/util/canon.py:217–230`). A path-local `p_worst_sig` is multiplied only the first time it is encountered; repeated signatures are assigned the neutral factor by leaving the partial score unchanged (lines 209–221). The child is pushed with priority prefix `(-new_pw_q8, plen + 1, canonical_json(new_edges))` (lines 230–244).

### 10.2 Source-corresponding O6 theorem

Let `Q=100,000,000`. For every successfully processed edge, `alpha_i,beta_i` are nonnegative integers and `alpha_i+beta_i>0`; thus `ep=floor(alpha_i*Q/(alpha_i+beta_i))` belongs to `[0,Q]`. For every partial score `p` in `[0,Q]`, `floor(p*ep/Q) <= p`. If a correlation signature is already in the path-local seen set, the source leaves `p` unchanged, equivalent to multiplying by `Q`. Therefore every actual extension satisfies `p_child <= p_parent`, and by induction every completion score is no greater than its prefix score. The actual partial score is consequently an admissible upper bound for the maximization objective.

This source-corresponding conclusion is **PROVEN under explicit execution assumptions**: every edge row processed has valid nonnegative integer counts with a nonzero sum; a caller-supplied correlation object, if any, matches the edge data and representative map used in this call; and the graph/objective snapshot is fixed for this search invocation. `EdgeInput` enforces integer/nonnegative counts but does not itself reject `(0,0)`; `edge_p_q8` rejects zero denominator at runtime. Such invalid database rows are outside the theorem's successful-execution domain.

The proof is a mathematical argument over the concrete integer operations and the inspected implementation. The 139,995,988-pair Q8 run is supporting finite validation, not a universal formal proof and not a machine-checked theorem.

### 10.3 What the implementation does not contain

There is no heuristic function `h(S)` or separately computed completion-cost function in the actual source. The A*-style `g=-p`, `h=0` notation from earlier sections is only an order-dual explanation. The concrete admissible bound is `p_worst_partial_q8`. The claim that zero is the globally maximal or unique admissible heuristic remains **OPEN** and is not necessary to establish admissibility of the implemented bound.

### 10.4 Mode A and Mode B distinction

The CCPF candidate-hop evaluator's returned verdict is not used to control expansion or heap insertion (`paths.py:194–207`). Exceptions are caught and the candidate continues. Thus the inspected candidate-hook control flow is observational and non-pruning. The full-path annotation path is called only after baseline results have been searched, stored and committed (`paths.py:283–335`). This supports the passive Mode A control-flow property; it does not certify every end-to-end invariant under arbitrary callbacks or all external concurrency conditions.

No Mode B pruning is implemented or enabled by this continuation. The O6 theorem that would justify pruning based on UNSAT remains conditional on O1 and O3 soundness/monotonicity requirements. O3 Claim 3 remains OPEN because the RDCE final-resolution writes conflict with the current strict Store Integrity invariant.

### 10.5 Updated classification

- **O6 baseline search-bound admissibility:** **PROVEN under explicit input and correlation-consistency assumptions**, with source correspondence now verified.
- **Global maximality/uniqueness of a zero heuristic:** **OPEN**; not an implemented feature and not required for the actual bound proof.
- **O6 feasibility-filter/Mode B claim:** **CONDITIONAL / NOT AUTHORIZED**; dependent O1/O3 obligations remain incomplete.
- **Machine-checked proof:** not claimed.

Validation after source recovery: `python verification/proof_validation/check_q8_monotonicity.py` — 139,995,988 pairs, zero violations; 10 million neutral-factor identity samples passed.


## Current O3 dependency-validation note — 2026-11-01

The 40,000-case O3 figure cited in earlier text is an attempted trial count. The latest execution checked 36,777 applicable prefix extensions (11,781 UNSAT and 24,996 SAT), skipped 3,223 UNKNOWN prefixes, and found zero counterexamples. O6's source-level Q8 bound proof is independent of this finite O3 validator; Mode-B feasibility-pruning conclusions remain dependent on the unresolved O3 solver/transition obligations.
