# O3 Claim 3 — RDCE Implementation Soundness: Structural Induction Proof

**Date:** 2026-11-01
**Workspace at original authoring time:** `/mnt/agents/output/workspace/ARF-RT-TEMPORAL`  
**Reconciled audit workspace:** `/mnt/data/CCPF_RECONCILED_WORKSPACE`
**Implementation under proof:** `research/ccpf/rdce.py` — `RestrictedDeterministicConstraintEvaluator.evaluate` (post-2026-11-01 EQUAL-linkage fix)
**Closes the audit finding:** `docs/FORMAL_PROOF_AUDIT_REPORT.md` §B2.3 ("structural induction proof claimed but not provided")
**Historical AST inventory evidence at original drafting:** 45 returns = 1 SAT + 16 UNSAT + 28 UNKNOWN. This count is superseded by §12, which records the current inventory (53 = 1 SAT + 16 UNSAT + 36 UNKNOWN). The inventory is a source-structure check, not a proof-assistant proof of semantic soundness.

---

## 1. Obligation

Design gate §6.2 Claim 3 requires the implementation to guarantee:

- **G1:** Incremental constraint-store operations do not mutate earlier prefixes.
- **G2:** The solver never produces UNSAT from internal state corruption, variable shadowing, or parser errors.
- **G3:** UNKNOWN is never treated as UNSAT.

We prove G1–G3 by **structural induction over the evaluation step sequence**, using four invariants (I1–I4) that are proved jointly. The supported domain is stated exactly in §7.

## 2. Formal Evaluation Machine

### 2.1 State

$$\mathcal{S} = (\text{phase},\ h,\ k,\ \mathcal{M},\ \text{diag})$$

- $\text{phase} \in \{\textsc{HopLoop},\ \textsc{TransPhase},\ \textsc{IPResolve},\ \textsc{Witness},\ \textsc{Done}\}$ — the five sequential regions of `evaluate` (hop loop lines ~285–788; transition phase ~790–856; IP resolution §5; witness §6; return).
- $h$ — current hop cursor ($1 \le h \le n$); $k$ — `iteration_count`.
- $\mathcal{M}$ — the store family, all keyed by hop number:
  $\mathcal{M} = \{\text{allowed},\ \text{denied},\ \text{prin},\ \text{sess},\ \text{cfg},\ \text{req},\ \text{bool},\ \text{null},\ \text{prod},\ \text{attrs}\}$.
- $\mathcal{A}_{\text{StaticOrigin}}$ — immutable scenario parameter (read once, `rdce.py` §5 prologue; no write exists anywhere in the module — verified by AST scan, see §6).

### 2.2 Step alphabet

Every iteration of every loop performs exactly one of:

| Step | Code region | Effect on $\mathcal{M}$ |
|---|---|---|
| $\sigma_{\text{req}}(c)$ | predicate loop (lines ~337–737) | narrows stores of hop $h$ only |
| $\sigma_{\text{prod}}(m)$ | produced loop (~740–763) | writes $\text{prod}[h]$ (and $\text{prin}[h]$ iff $e_h$ is not AssumeRole) |
| $\sigma_{\text{null}}$ | post-hop Null check (~765–788) | read-only; may return UNSAT |
| $\sigma_{\text{carry}}$ | carry/reset (~296–335) | initializes hop-$h$ stores from hop $h{-}1$ (deep copy) or resets them |
| $\sigma_{\text{trans}}(t)$ | transition loop (~794–856) | read-only on $\mathcal{M}$; may return UNSAT |
| $\sigma_{\text{ip}}$ | IP resolution (§5) | narrows $\text{allowed}$ per linkage component / per hop; may return UNSAT/UNKNOWN |
| $\sigma_{\text{wit}}$ | witness construction (§6) | read-only; builds witness |

Early returns (UNSAT/UNKNOWN) and the iteration-ceiling guard ($k > 1000 \Rightarrow$ UNKNOWN) terminate the machine in $\textsc{Done}$. The `except Exception` trap terminates with UNKNOWN.

## 3. Invariants

- **I1 (Store Integrity):** after the hop cursor advances past hop $j$ (i.e., at any step with $h > j$ or any later phase), no step writes to any store slice $\mathcal{M}[j]$.
- **I2 (Constraint Monotonicity):** for every store slice and every step, the denoted constraint set only strengthens: string/bool domains are intersected or assigned to subsets; allowed-CIDR lists are intersected or subtracted; denied lists only grow; $\text{prod}$ entries are only added or overwritten at the *current* hop; nothing is widened.
- **I3 (UNSAT Soundness):** every UNSAT return is justified by a contradiction that holds in the formal constraint store $\Phi(P_n)$ under the declared scenario premises.
- **I4 (UNKNOWN Conservativeness):** every UNKNOWN return corresponds to input outside the decidable Safe Fragment, malformed input, a resource bound, or an unexpected internal exception — never to a state in which the Safe Fragment semantics decides SAT or UNSAT.

## 4. Proof

### 4.1 Base case ($k = 0$, before any step)

All stores are empty (lines ~269–281 allocate fresh dicts; ~287–294 create empty per-hop slices for hop 1). I1–I2 hold vacuously; no return has occurred, so I3–I4 hold vacuously. $\mathcal{A}_{\text{StaticOrigin}}$ is fixed. ✓

### 4.2 Induction hypothesis

After $k \ge 0$ steps, I1–I4 hold and no invariant-violating state has been reached.

### 4.3 Induction step — case analysis on the step alphabet

**Case $\sigma_{\text{carry}}$ (entering hop $h \ge 2$).**
If the boundary is a role boundary (`sts:AssumeRole` edge or IDENTITY_DERIVATION/ROLE_ASSUMPTION relation, lines ~302–310), the hop-$h$ session/principal slices are assigned *fresh empty dicts* and $\text{prin}[h]$ is re-initialized from $\text{prod}[h{-}1]$ filtered by prefix `aws:PrincipalTag/` (lines ~326–334). Otherwise the hop-$h$ slices are assigned *new dicts of new sets* built by comprehension from hop $h{-}1$ (lines ~314–322). In both sub-cases: (I1) no slice of any hop $< h$ is written — the previous slices are only *read* by the comprehension; (I2) the initialized state at hop $h$ denotes exactly the carried constraints (deep copy preserves extensional content) or the reset/initialized constraints, both sanctioned by the O2 transition semantics; (I3, I4) no return occurs. ✓

**Case $\sigma_{\text{req}}(c)$ — one required-context predicate at hop $h$.**
Dispatch is by `c.operator` after three fail-closed guards (unknown scope → UNKNOWN; unsupported operator → UNKNOWN; StringLike with wildcard → UNKNOWN) and per-operator input validation (empty/malformed values → UNKNOWN). Every guard's UNKNOWN is outside the Safe Fragment or malformed input, so I4 holds at each.
- *IpAddress:* parses each value (parse failure → UNKNOWN ✓ I4); version-mix check (→ UNKNOWN ✓); Null-true clash (→ UNSAT: the same key is required absent and required in a concrete CIDR — genuine contradiction ✓ I3); intersects the predicate's disjunction with the running allowed list; empty intersection → UNSAT (two simultaneously required CIDR sets with empty intersection admit no single origin IP ✓ I3); otherwise stores the (smaller) surviving list (I2: intersection only narrows). Writes only $\text{allowed}[h]$ (I1).
- *NotIpAddress:* parse/version checks (→ UNKNOWN ✓); appends to $\text{denied}[h]$ (I2: denial set grows; I1: current hop only).
- *StringEquals / wildcard-free StringLike:* validation (→ UNKNOWN ✓); Null-true clash (→ UNSAT ✓ as above); store selected by scope (PRINCIPAL/SESSION/CONFIG/REQUEST — else UNKNOWN ✓); intersects required value set with the active set; empty intersection → UNSAT ($x \in A \land x \in B$, $A \cap B = \emptyset$ ✓ I3); stores the subset (I2); writes only the hop-$h$ slice (I1).
- *Bool:* parse of each value to $\{\top,\bot\}$ (unparseable → UNKNOWN ✓); Null-true clash (→ UNSAT ✓); intersects Boolean domains; empty → UNSAT ($x = \top \land x = \bot$ ✓ I3); stores subset (I2, I1).
- *Null:* arity check ($\neq 1$ value → UNKNOWN ✓); parse (→ UNKNOWN ✓); contradictory Null assertions ($\text{null} \land \neg\text{null}$ → UNSAT ✓); Null-true vs. existing positive constraints across all scopes of hop $h$ (→ UNSAT: key required absent and present ✓ I3); records assertion in $\text{null}[h]$ (I1, I2: assertions only added).

**Case $\sigma_{\text{prod}}(m)$ — one produced modification at hop $h$.**
Writes $\text{prod}[h][m.key] = m.value$ and optionally $\text{attrs}[h]$; additionally, iff $e_h$ is not AssumeRole and $m.key$ has prefix `aws:PrincipalTag/` with a string value, assigns $\text{prin}[h][m.key] = \{m.value\}$ (lines ~760–763). (I1) current hop only. (I2) this assignment *overwrites* the current hop's principal set for that key — the one place where a store is replaced rather than narrowed. Soundness is preserved because the produced value is a postcondition of traversing $e_h$: in the formal model, $\mathcal{P}_h[k]$ *equals* the produced value, so replacing the domain by the singleton $\{v\}$ denotes exactly the conjunction of the previous domain constraint with the production equality, restricted to the value the physical transition mandates. (This is the Produced Context rule of design-gate §4.2, and its interplay with AssumeRole — where the produced tags initialize the *next* hop instead — is O2 Lemma 3, machine-validated in `validate_o2_scope_reset.py`.) No return occurs except the ceiling guard (→ UNKNOWN, I4). ✓

**Case $\sigma_{\text{null}}$ (post-hop commutativity check).**
Read-only over hop-$h$ slices; returns UNSAT iff a Null-true key has any positive constraint — the same genuine contradiction as above (✓ I3), covering predicates processed in either order (commutativity). ✓

**Case $\sigma_{\text{trans}}(t)$ — inter-hop transition constraint.**
- *PIVOT_TRANSITION:* reads $\text{prod}[t.from\_hop]$; malformed rebound IP → UNKNOWN (I4); if the rebound IP is incompatible with the target hop's allowed list (neither subnet contains the other) → UNSAT: the transition mandates $\mathcal{R}_{to}(\text{IP}) = \text{rebound}$ while $\text{Req}(e_{to})$ mandates membership in the allowed set, and the two are disjoint (✓ I3); if the rebound IP lies inside any of the target hop's denied CIDRs → UNSAT: $\mathcal{R}_{to}(\text{IP}) = \text{rebound} \land \text{rebound} \in D$ contradicts $\mathcal{R}_{to}(\text{IP}) \notin D$ (✓ I3). Both checks are discharged in this branch-independent phase, so rebound-hop contradictions cannot depend on which §5 resolution branch runs (post-2026-11-01 fix, Addendum C of `O3_CLAIM2_LEMMA21_INDUCTIVE_PROOF.md`). Read-only otherwise (I1, I2).
- *IDENTITY_DERIVATION:* reads $\text{prod}[t.from\_hop]$ and $\text{prin}[t.to\_hop]$; if the derived tag is excluded from the required set → UNSAT ($\mathcal{P}_{to}[k] = v \land \mathcal{P}_{to}[k] \in R \land v \notin R$ ✓ I3). Read-only otherwise (I1).
- *EQUAL:* handled in $\sigma_{\text{ip}}$ (below).

**Case $\sigma_{\text{ip}}$ — IP resolution (§5, post-2026-11-01, pivot-corrected).**
Linkage components are built once (union-find over EQUAL `aws:SourceIp` pairs; single component under $\mathcal{A}_{\text{StaticOrigin}}$) over non-pivot IP-constrained hops. Per component, allowed lists are intersected (mixed versions → UNKNOWN ✓ I4; empty → UNSAT: the linked origin must lie in all linked hops' allowed sets, whose intersection is empty ✓ I3); the component's denied union is subtracted (empty remainder → UNSAT: every allowed address is denied ✓ I3). Unlinked hops get independent per-hop subtraction (empty remainder → UNSAT ✓; full-universe denial → UNSAT ✓). Actively rebound pivot hops (`pivot_rebound_active`) are exempt from this phase in **every** branch — their origin is the concrete rebound IP, against which both allowed and denied constraints were already discharged in $\sigma_{\text{trans}}$; pivot hops without a produced rebound retain free-variable semantics and are resolved per hop, so their constraints are never dropped. All operations narrow (I2); writes are to $\text{allowed}$ slices only, in the resolution phase, after the hop loop — and each slice is written at most once, so completed hops' *constraint content* is preserved in the returned result semantics (I1: the writes in this phase are the *first* writes of the final resolved values; historical slices are never revisited afterward). ✓

**Case $\sigma_{\text{wit}}$ — witness construction.**
Read-only over all stores; emits one SAT return with a constructive witness (each emitted value is drawn from the final surviving domains: witness IPs from surviving subnets, tag values from surviving sets, bools from surviving domains, Null-true keys removed). ✓

**Ceiling and exception steps.** $k > \text{MAX\_ITERATIONS}$ → UNKNOWN (bounded computation, I4). Any uncaught exception → UNKNOWN (I4); the exception trap is AST-checked to return UNKNOWN (§6). ✓

By induction over the step sequence, I1–I4 hold at every reachable state and at every return. $\blacksquare$

## 5. Corollaries (G1–G3)

- **G1 (no prefix mutation):** immediate from I1 — completed hop slices are never written after their hop completes; carry uses deep copies; transition and witness phases are read-only; the IP-resolution phase writes each allowed slice exactly once as its final value.
- **G2 (no spurious UNSAT):** all 16 UNSAT return points (AST return-point inventory, §6) are one of the explicit contradiction checks enumerated in the $\sigma_{\text{req}}/\sigma_{\text{null}}/\sigma_{\text{trans}}/\sigma_{\text{ip}}$ cases above; every parse/validation failure path returns UNKNOWN instead. Variable shadowing is excluded by hop-indexed store slices (I1) and scope-indexed dispatch (O2 Lemma 7).
- **G3 (UNKNOWN ≠ UNSAT):** the two verdicts are emitted by disjoint return sites with literal `FeasibilityStatus` members (AST-checked: the inspected return statements use literal status constructors); there is no code path that transforms a verdict after construction (results are frozen dataclasses); the exception trap returns UNKNOWN.

## 6. Executed AST Return-Point Inventory (not a theorem-prover proof)

`python3 verification/proof_validation/check_rdce_return_inventory.py` (AST analysis of the post-fix module), actual output 2026-11-01:

```
total returns   : 45
SAT returns     : 1  (line 1188 — terminal witness construction)
UNSAT returns   : 16 (lines 434, 462, 543, 586, 634, 654, 702, 727, 778, 832, 855, 879, 962, 1001, 1047, 1074)
UNKNOWN returns : 28 (lines 247, 259, 342, 357, 370, 383, 396, 411, 423, 452, 479, 494, 506, 521, 532, 572, 605, 623, 671, 690, 745, 816, 952, 991, 1037, 1064, 1200, 1304 — incl. sidecar loader failure path)
exception trap returns UNKNOWN : True
structural check failures : 0
RESULT: PASS
```

The 16 UNSAT sites partition as: Null-clash ×4 (434, 543, 634, 727), Null-vs-produced ×1 (778), disjoint IP intersection ×1 per-hop (462), string-domain emptiness ×1 (586), Bool-domain emptiness ×1 (654), contradictory Null assertions ×1 (702), pivot rebinding ×2 (832 rebound outside allowed, 855 rebound inside denied — the latter added by the 2026-11-01 pivot fix), identity derivation ×1 (879), linked-component intersection ×1 (962), linked-component denial ×1 (1001), per-hop denial ×2 (1047, 1074). Each maps to exactly one contradiction lemma in §4.3. The 28 UNKNOWN sites partition into the ten categories: empty path, no constraints, unknown scope, unsupported operator, wildcard StringLike, empty values, malformed CIDR/Bool/Null, mixed IP versions, iteration ceiling, unexpected exception (plus the loader-level sidecar failure).

## 7. Supported Domain (exact statement)

I1–I4 and G1–G3 are proved for inputs within:

1. **Operators:** `IpAddress`, `NotIpAddress`, `StringEquals`, `StringLike` without `*`/`?`, `Bool`, `Null` (single value `"true"/"false"/"1"/"0"`).
2. **Scopes:** REQUEST, SESSION, PRINCIPAL, CONFIG (UNKNOWN scope → UNKNOWN verdict).
3. **Values:** parseable CIDRs (single IP version per predicate and per linkage component), string values for string operators, parseable Booleans.
4. **Transitions:** `EQUAL` (on `aws:SourceIp`), `PIVOT_TRANSITION`, `IDENTITY_DERIVATION` (and `ROLE_ASSUMPTION` boundary marker), with produced context ingested per O2.
5. **Bounds:** at most 1000 predicate/postcondition/transition steps (`MAX_ITERATIONS`); single-threaded evaluation; no external mutation of the input during evaluation (inputs are frozen dataclasses by construction).

Inputs outside this domain yield UNKNOWN by construction (I4); the invariants themselves are not restricted by path length.

## 8. Assumptions

1. Python standard library correctness (`ipaddress`, `set`, `dict`, `json`).
2. Single-threaded use of one evaluator call (the object is stateless per call; the LLM budget/logging features have their own locks and do not touch evaluator state).
3. $\mathcal{A}_{\text{StaticOrigin}}$ immutability — verified: the module contains no assignment to `static_origin` after its single read (AST scan, §6 evidence script).
4. CE6-style UNSAT outcomes additionally require their scenario premises (design gate §9.6); those are premises of specific fixtures, not of the invariants proved here.

## 9. Classification

**O3 Claim 3: historical author classification — superseded by the 2026-11-01 reconciliation audit addendum; current audit status OPEN.**

- The document contains an attempted structural induction over seven evaluator step types (§4), but the current audit found a mismatch in strict I1 during the terminal IP-resolution phase (§10.1).
- The return-point AST inventory counts 45 sites and checks literal status/rationale structure; it does not establish semantic soundness or complete control-flow reasoning.
- Store Integrity I1 is **not established as written** because terminal resolution rewrites `hop_allowed_cidrs` for previously processed hops.
- UNKNOWN/UNSAT return-site separation has AST/source-structure support, but its semantic guarantee still depends on the complete evaluator proof.
- The supported Safe Fragment and assumptions are stated in §§7–8; they require review alongside the I1 correction.
- The theorem-prover formalization is environment-blocked. Current conventional tests: 689 passed with the Hypothesis module excluded; the older 703-test result is historical.


## 10. Reconciliation Audit Addendum (2026-11-01)

The Kimi-selected RDCE source was re-audited in `/mnt/data/CCPF_RECONCILED_WORKSPACE`. Re-executing `python verification/proof_validation/check_rdce_return_inventory.py` reports **45 total return sites: 1 SAT, 16 UNSAT and 28 UNKNOWN**, with zero structural inventory failures. This supersedes the older 44 / 15 / 28 headline in the original header.

The AST tool establishes only that the currently parsed source has the counted return categories and rationale fields checked by the script. It does not establish that each contradiction condition is semantically complete or that the handwritten induction is machine-checked. The current environment has no Lean/Coq/Isabelle/Z3 theorem-prover result; `verification/MACHINE_CHECKED_PROOFS.md` records this.

### 10.1 Proof gap found in I1 (Store Integrity)

The strict I1 statement in §3 says that after the hop cursor advances past hop `j`, no later step writes to any store slice `M[j]`. However, the evaluator's final IP-resolution pass runs after hop processing and mutates the existing `hop_allowed_cidrs` map for previously processed hops: `research/ccpf/rdce.py` lines **1055** and **1082** assign `hop_allowed_cidrs[h_num] = surviving_after_denial`. The formal state in §2.1 includes the `allowed` store, and §4.3's `sigma_ip` case acknowledges these writes. Consequently, the proof does not establish the literal I1 invariant as stated. Calling these writes the “first writes of the final resolved values” does not resolve the mismatch because the same hop entries were populated earlier during predicate processing.

This is a **proof/invariant mismatch**, not yet a demonstrated SAT/UNSAT runtime defect: the later assignments appear to narrow the allowed domain by subtracting denial constraints. A defensible repair is to distinguish (a) immutable parsed per-hop requirements / historical constraint facts from (b) a separately named derived IP-resolution result map, then prove that the latter is a monotone refinement and that no required fact is lost. Alternatively, weaken and restate I1 precisely as “no mutation of the original input predicates or carried historical facts; derived resolution stores may be narrowed in the terminal resolution phase,” then prove that claim against each write site. Do not mark I1 or O3 Claim 3 closed until the formal statement, induction case and implementation mapping agree.

**Current classification:** O3 Claim 3 **OPEN** pending repair/review of I1 and the complete structural induction. The 45-site AST inventory remains empirical/source-structure support only.

The current conventional test run is **689 passed** with `tests/research/test_rdce_property_based.py` excluded because Hypothesis is unavailable. The previous 703-test count is historical evidence from another environment and is not the result of this continuation run.

**Current audit classification:** **OPEN** for O3 Claim 3. The archived original ARF-RT engine source has since been recovered, so the earlier missing-engine-source blocker is superseded. O3 Claim 3 remains open because I2–I4 and independent review are not complete; the AST inventory is source-structure evidence only.


## 11. Revised I1-P supersession addendum (2026-11-01)

The original strict I1 (“no later writes to any earlier hop slice after the cursor advances”) is **not true** for the current `hop_allowed_cidrs` working map because the final IP-resolution phase assigns the resolved domain at lines 1055 and 1082. The source does not justify calling these the first writes to the same map.

A more accurate **phase-separated Store Integrity invariant I1-P** has now been formalized and proved in `docs/O3_CLAIM3_I1_PHASED_STORE_INTEGRITY_REVISED_PROOF.md`. It distinguishes immutable input requirement facts, hop-local construction, read-only transition checks, explicit final IP-domain resolution (an exact narrowing / set difference), and witness-only consumption of the resolved domains. This preserves the semantics of the original allowed/denied predicates without falsely claiming that the derived working map is never updated after the hop cursor advances.

The new proof establishes only I1-P under its stated supported-domain and no-concurrent-input-mutation assumptions. It does **not** close O3 Claim 3: I2 (all store updates are semantically monotone), I3 (all UNSAT branches are sound against the complete model), and I4 (UNKNOWN conservativeness) still require an independent source-level proof, including analysis of produced-state overwrites and every early-return branch. O3 Claim 3 therefore remains **OPEN** pending those checks and independent review. Mode B remains disabled.


## 12. Superseding RDCE input-validation and return-inventory addendum (2026-11-01)

The evaluator now validates hop and transition metadata before relying on hop-keyed stores. Positive unique strictly increasing integer hop positions are required; sparse positions remain valid for isolated path excerpts that retain original indices. Invalid hop metadata returns `UNKNOWN / INVALID_HOP_SEQUENCE`. Transition references must point forward to existing supplied hop IDs, use a supported relation type, and name a non-empty variable. Missing identity-derivation source production returns `UNKNOWN / MISSING_IDENTITY_PRODUCTION`. The intentional free-variable behavior for pivots without a concrete produced rebound remains unchanged, as specified by the existing pivot regression.

The current executed AST inventory is **50 return sites: 1 SAT, 16 UNSAT, 33 UNKNOWN**, with zero structural check failures and an UNKNOWN exception trap. This supersedes the earlier 45-site and interim 46-site inventories cited in §§1, 10 and 11. It remains source-structure evidence, not semantic proof.

The O2 differential validator was rerun after the guards: 69,560 instances, 59,842 UNSAT, 9,718 SAT, zero unexpected UNKNOWN, zero mismatches. The O3 generator attempted 40,000 trials, of which 36,777 were applicable after pre-extension UNKNOWN draws were excluded (11,781 UNSAT prefixes and 24,996 SAT prefixes); zero counterexamples were observed. The 36,777 figure is the actual checked population, not 40,000.

Detailed input-validation semantics, regression coverage, validator scope limits, and unresolved produced-operation questions are recorded in `docs/RDCE_MALFORMED_HOP_AND_TRANSITION_VALIDATION_AUDIT.md`.

**Current classification is unchanged:** O3 Claim 3 remains **OPEN**. The boundary guards strengthen malformed-input conservativeness, but they do not complete I2, I3, or I4. Mode B remains disabled and unauthorized.


## 13. Produced-context preflight supersession addendum (2026-11-01)

After adding the SET-only produced-context supported-domain validation, the current AST return inventory increased to **53 return sites: 1 SAT, 16 UNSAT, and 36 UNKNOWN**. This supersedes the interim 50-site count in §12 and all earlier 45/46-site counts. The exact machine-verified structure output is recorded in `RDCE_MALFORMED_HOP_AND_TRANSITION_VALIDATION_AUDIT.md`.

The evaluator now rejects produced operations other than `SET` (including `CLEAR` and `RESET`) as UNKNOWN until their semantics are normatively specified and implemented. It also returns UNKNOWN for a non-empty-key violation or non-string produced value. The RDCE-specific tests now pass 62/62 and the complete non-Hypothesis research partition passes 185/185. This strengthens fail-closed input handling but does not close I2/I3/I4; O3 Claim 3 remains OPEN.
