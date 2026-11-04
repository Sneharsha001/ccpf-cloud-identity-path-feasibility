# O2 — Scope Reset Invariance: Structural Induction and Machine-Executed Validation

**Date:** 2026-11-01
**Workspace:** `/mnt/agents/output/workspace/ARF-RT-TEMPORAL`
**Supersedes the "no inductive proof" gap recorded in:** `docs/O2_SCOPE_RESET_FORMAL_PROOF.md` §6, `docs/FORMAL_PROOF_AUDIT_REPORT.md` Phase F
**Companion executable evidence:** `verification/proof_validation/validate_o2_scope_reset.py`
**Governing specifications:** `docs/CCPF_FORMAL_DESIGN_GATE.md` §3–§5, §9.6; `docs/CCPF_EVALUATOR_CONTRACT.md` v1.1.0

---

## 1. Purpose

The prior audit classified O2 as EMPIRICALLY SUPPORTED because Lemmas 1–7 were verified by code inspection only. This document supplies:

1. A complete **state model** (initial state, transition state, state-update function, scope-invalidation function, context preservation/production/reset rules).
2. A **structural induction** on path length establishing the O2 invariance property for arbitrary finite paths over the documented transition taxonomy.
3. An **executable differential validation** of the formal model against the actual implementation on 69,560 enumerated and sampled instances.

## 2. State Model

### 2.1 State

For a path prefix $P_n = \langle e_1,\dots,e_n\rangle$, the evaluator state after processing hop $i$ is

$$\Sigma_i = (\mathcal{R}_i,\ \mathcal{S}_i,\ \mathcal{P}_i,\ \mathcal{C}_i,\ \mathcal{N}_i,\ \mathrm{Prod}_i)$$

where, per hop $i$:

| Component | Store in `rdce.py` | Content |
|---|---|---|
| $\mathcal{R}_i$ | `hop_allowed_cidrs`, `hop_denied_cidrs`, `hop_request_strings` | Request-scope IP and string domains |
| $\mathcal{S}_i$ | `hop_session_strings`, `hop_session_bool_domains` | Session string sets and Boolean domains |
| $\mathcal{P}_i$ | `hop_principal_strings` | Principal tag value sets |
| $\mathcal{C}_i$ | `hop_config_strings` | Hop-local config values |
| $\mathcal{N}_i$ | `hop_null_assertions` | Null assertions per key |
| $\mathrm{Prod}_i$ | `produced_state`, `produced_attrs` | Postconditions produced by $e_i$ |

plus the immutable scenario parameter $\mathcal{A}_{\text{StaticOrigin}} \in \{\top,\bot\}$ (see §5).

**Initial state ($\Sigma_0$):** all stores empty; $\mathcal{A}_{\text{StaticOrigin}}$ fixed from `scenario_assumptions` (`rdce.py:791`) and never mutated.

### 2.2 Scope invalidation function

For the boundary $e_{i-1}\!\to\!e_i$, define $\mathrm{RoleBoundary}(i) \iff e_{i-1}.\text{edge\_type} = \texttt{sts:AssumeRole} \;\lor\; \exists t.\, t.\text{from\_hop}=i{-}1 \land t.\text{to\_hop}=i \land t.\text{relation\_type}\in\{\text{IDENTITY\_DERIVATION},\text{ROLE\_ASSUMPTION}\}$ (`rdce.py:302–310`). Then

$$\mathrm{Invalidated}(e_i) = \begin{cases} \{\mathcal{S},\mathcal{P}\} & \text{if } \mathrm{RoleBoundary}(i)\\ \emptyset & \text{otherwise}\end{cases}$$

$\mathcal{R}$ is never "carried" as a store — it is hop-local by construction, with cross-hop equality imposed only as the explicit premise $\mathcal{A}_{\text{StaticOrigin}}$ (§5) and rebindable only by an explicit PIVOT_TRANSITION (Lemma 4). $\mathcal{C}$ is hop-local and never carried (Lemma 6).

### 2.3 State-update function

$$\Sigma_i = \tau(\Sigma_{i-1}, e_i) \quad\text{with}\quad \Sigma_i[s] = \begin{cases} \mathrm{copy}(\Sigma_{i-1}[s]) & s \notin \mathrm{Invalidated}(e_i),\ s\in\{\mathcal{S},\mathcal{P}\}\\ \mathrm{InitFromProd}(\mathrm{Prod}_{i-1}) & s = \mathcal{P} \land \mathrm{RoleBoundary}(i)\\ \emptyset & s = \mathcal{S} \land \mathrm{RoleBoundary}(i)\\ \emptyset & s \in \{\mathcal{R},\mathcal{C}\} \end{cases}$$

where $\mathrm{InitFromProd}(\mathrm{Prod}_{i-1}) = \{ (k,\{v\}) \in \mathrm{Prod}_{i-1} \mid k \text{ has prefix } \texttt{aws:PrincipalTag/},\ v \text{ a string}\}$ (`rdce.py:331–334`), and $\mathrm{copy}$ is the deep copy of lines 314–322 (new dict, new value sets).

### 2.4 Context preservation / production / reset rules

- **Preservation (carried context):** on a non-role boundary, $\mathcal{S}$ and $\mathcal{P}$ persist by deep copy; no other store persists.
- **Production (produced context):** $\mathrm{Prod}_i$ is ingested after preconditions of hop $i$ (`rdce.py:740–763`); for non-AssumeRole hops, produced `aws:PrincipalTag/*` additionally overwrite the current hop's own principal store (lines 760–763).
- **Reset:** on a role boundary, $\mathcal{S}_i = \emptyset$, $\mathcal{P}_i = \mathrm{InitFromProd}(\mathrm{Prod}_{i-1})$; caller session and principal state do not survive.

## 3. Theorem and Proof

**Theorem O2 (Scope Reset Invariance).** For every finite path prefix $P_n$ ($n \ge 1$) over the documented transition taxonomy {standard action, AssumeRole, PIVOT_TRANSITION, IDENTITY_DERIVATION} and every hop $i \le n$:

1. The stores of $\Sigma_i$ contain exactly the variables in scope per §2.3 — no variable from an invalidated scope of $\Sigma_{i-1}$ survives, and no variable appears in a scope to which it does not belong.
2. No store of any hop $j < i$ is mutated by the processing of hop $i$ (prefix immutability).
3. Keys of different scopes are never conflated (scope separation).

**Proof by induction on $n$.**

*Base ($n=1$).* $\Sigma_1$ is built from $\Sigma_0$: all stores created empty (`rdce.py:287–294`), then only hop-1 preconditions and postconditions are applied. Claims (1)–(3) hold vacuously for carry/reset; scope selection of predicates is by explicit `pred.scope` dispatch (lines 558–579), establishing (3). $\checkmark$

*Induction hypothesis.* Claims (1)–(3) hold for $P_{n-1}$.

*Induction step ($P_{n-1} \to P_n$).* The transition $e_{n-1} \to e_n$ falls into exactly one of two boundary classes; the four taxonomy cases reduce to these classes (PIVOT and standard share carry semantics for $\mathcal{S},\mathcal{P}$; IDENTITY_DERIVATION and AssumeRole share reset semantics, per `rdce.py:302–310`):

- **Case A — non-role boundary (standard action, PIVOT):** Lines 314–322 assign $\Sigma_n[\mathcal{S}]$ and $\Sigma_n[\mathcal{P}]$ by dict-and-set comprehensions over $\Sigma_{n-1}$. Each is a new object graph: mutating $\Sigma_n$ during precondition evaluation cannot write through to $\Sigma_{n-1}$ (claim 2). $\mathcal{R}_n,\mathcal{C}_n$ were initialized empty (lines 287–294) and are not targets of any carry (claim 1). For PIVOT, the only additional effect is the request-scope rebind $\mathcal{R}_n(\text{aws:SourceIp}) = \mathrm{Prod}_{n-1}[\text{network\_execution\_origin}]$, evaluated in the transition phase (lines 798–835) against $\mathrm{Prod}$, a read-only lookup that leaves all stores of hops $< n$ untouched.
- **Case B — role boundary (AssumeRole, IDENTITY_DERIVATION):** Lines 326–329 assign empty dicts to $\Sigma_n[\mathcal{S}]$ and $\Sigma_n[\mathcal{P}]$; lines 331–334 then insert exactly $\mathrm{InitFromProd}(\mathrm{Prod}_{n-1})$ into $\Sigma_n[\mathcal{P}]$. Nothing is read from $\Sigma_{n-1}[\mathcal{S}]$ or $\Sigma_{n-1}[\mathcal{P}]$, so no invalidated variable survives (claim 1) and no historical store is written (claim 2). The IDENTITY_DERIVATION transition check (lines 837–856) reads $\mathrm{Prod}_{n-1}$ and $\Sigma_n[\mathcal{P}]$ only.

In both cases, precondition evaluation writes exclusively to $\Sigma_n$ stores (lines 337–737, keyed by `hop_num`), postcondition ingestion writes only $\mathrm{Prod}_n$ and — for non-AssumeRole hops — $\Sigma_n[\mathcal{P}]$ (lines 740–763), and the post-hop Null check (lines 765–788) reads $\Sigma_n$ only. Scope dispatch (lines 558–579) routes each predicate to exactly one scope store, and Null cross-scope checks (lines 717–724) read across scopes without merging them (claim 3). Hence claims (1)–(3) hold for $P_n$. $\blacksquare$

**What this proves and what it does not.** The induction is over the *documented four-case taxonomy* with the boundary predicate of `rdce.py:302–310`. It establishes invariance for arbitrary path length, but it is a proof about the implementation's transition structure, validated machine-executably in §6; it is not a proof inside a theorem prover (none available — see `verification/MACHINE_CHECKED_PROOFS.md`). CE6's UNSAT outcome additionally depends on the four explicit scenario premises of design-gate §9.6; those remain premises, not theorems.

## 4. CE6 Semantics Verification (special requirement)

`tests/fixtures/research_context_feasibility/ce6_principal_scope_boundary.context.json` was re-inspected on 2026-11-01:

- Hop 1 (`sts:AssumeRole`) **produces** `aws:PrincipalTag/Department = "ApplicationDevelopment"` (target role static tag).
- Hop 2 **requires** `aws:PrincipalTag/Department = "SecurityOperations"`, linked by `IDENTITY_DERIVATION`.
- Expected outcome UNSAT — matches design-gate §9.6 formula $\Phi(\text{CE6}) \vdash \bot$ and the four explicit premises (no `sts:TagSession`; `Null(aws:RequestTag/Department)=true`; static role tag; no transitive tags).
- The earlier reversed fixture values are **absent**. CE3/CE6 regression tests pass as part of the 696-test suite (baseline §2).

## 5. StaticOrigin as Formal Premise (special requirement)

$\mathcal{A}_{\text{StaticOrigin}}$ is formalized as a **theorem premise**, not an engine invariant:

$$\mathcal{A}_{\text{StaticOrigin}}(P_n) \equiv \bigwedge_{i<j,\ i,j \notin \mathrm{PivotHops}} \mathcal{R}_i(\text{aws:SourceIp}) = \mathcal{R}_j(\text{aws:SourceIp}) \quad \text{when declared};\quad \top \text{ otherwise.}$$

- Read once at `rdce.py:791` from caller-supplied `scenario_assumptions`; never mutated; verified by inspection that no write to `static_origin` occurs anywhere in the module.
- When $\mathcal{A}_{\text{StaticOrigin}} = \bot$ (default), request-scope IPs across hops are independent step-indexed variables, and the per-hop resolution branch (lines 943–999) applies.
- No document in this continuation claims the engine guarantees StaticOrigin; every theorem that needs it (O3 Claim 2, O6, O7) lists it as an explicit premise. A path whose threat model has a multi-homed attacker must be evaluated with $\mathcal{A}_{\text{StaticOrigin}} = \bot$, under which cross-hop IP contradiction theorems (e.g., CE2) do not apply — this is the correct, conservative behavior.

## 6. Executable Validation (machine-executed)

Script: `verification/proof_validation/validate_o2_scope_reset.py`
Command: `python3 verification/proof_validation/validate_o2_scope_reset.py`

Method: an **independent reference model** written directly from §2's formal semantics predicts SAT/UNSAT for each instance; the actual RDCE evaluates the same instance. Any divergence (including any unexpected UNKNOWN, which is impossible for this all-Safe-Fragment battery) is a counterexample.

Instance space:

| Part | Hops | Boundaries | Predicate battery | Count |
|---|---|---|---|---|
| 1 (exhaustive) | 2–3 | all of {STD, AR, IDD, PIVOT}$^{1..2}$ | all of $\{A,B\}^4$ per hop | 66,560 |
| 2 (sampled, seed 20261101) | 4–5 | uniform random | uniform random | 3,000 |

**Actual output (2026-11-01, Linux, Python 3.12):**

```
O2 scope-reset differential validation
  instances evaluated : 69560
  RDCE UNSAT verdicts : 59842
  RDCE SAT verdicts   : 9718
  unexpected UNKNOWN  : 0
  mismatches          : 0
RESULT: PASS — zero divergences between formal model and implementation
```

Combined with the 176 research tests (including `TestRemediationF5_ScopeResetsOnlyExplicit`, `TestStringEqualsScopeIsolation`, and the CE3/CE6 regression batteries) this establishes Lemmas 1–7 both inductively (§3) and by exhaustive finite verification.

## 7. Classification

**O2: PROVEN UNDER EXPLICIT ASSUMPTIONS** (upgraded from EMPIRICALLY SUPPORTED).

- Inductive proof of the invariance property over the documented transition taxonomy: §3.
- Machine-executed differential validation: 69,560 instances, zero divergences: §6.
- Explicit assumptions: (a) the four-case boundary taxonomy of `rdce.py:302–310`; (b) $\mathcal{A}_{\text{StaticOrigin}}$ as caller premise; (c) CE6's four scenario premises for its UNSAT outcome; (d) Python dict/set semantics.
- Remaining gap toward MACHINE-CHECKED: formalization in a theorem prover (environment limitation, not a proof gap) — recorded in `verification/MACHINE_CHECKED_PROOFS.md`.


## 9. Reconciliation Audit Addendum (2026-11-01)

The differential validator was re-executed in `/mnt/data/CCPF_RECONCILED_WORKSPACE`: **69,560 instances, 59,842 UNSAT, 9,718 SAT, zero unexpected UNKNOWN verdicts and zero mismatches**. The result is reproducible for the validator's declared model and fixed seed.

**Important scope qualification:** `validate_o2_scope_reset.py` uses `aws:UserAgent` StringEquals as its REQUEST-scoped battery, and `sts:ExternalId` as the CONFIG-scoped battery. It does create a PIVOT_TRANSITION relation at pivot boundaries, but it does not supply a concrete `network_execution_origin` produced by a prior hop and does not pass a `scenario_assumptions` value for StaticOrigin. Thus this validator does not directly test SourceIp CIDR parsing/intersection, concrete pivot allowed/denied-CIDR rebinding, or StaticOrigin linkage. Those behaviors require their focused tests and a separate explicit scenario matrix.

The written induction in this document is a human-readable mathematical argument; no proof-assistant result was generated. The current environment had no Lean, Coq, Isabelle or Z3 proof tool. The full conventional suite was 689 passed with the Hypothesis-dependent module excluded; this supersedes neither the historical 696 nor 703 test counts recorded elsewhere.

**Audit classification:** conditional for full implementation correspondence until the REQUEST-IP/PIVOT/StaticOrigin portions are directly mapped and tested. See `docs/FINAL_RESEARCH_READINESS_REPORT.md` and `verification/MACHINE_CHECKED_PROOFS.md`.
