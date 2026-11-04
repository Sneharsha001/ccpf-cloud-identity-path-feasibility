# O3 Claim 3 — Revised I1: Phase-Separated Store Integrity

**Date:** 2026-11-01  
**Implementation:** `research/ccpf/rdce.py`, `RestrictedDeterministicConstraintEvaluator.evaluate`  
**Status:** PROVEN for the revised phase-separated invariant under the stated supported-domain assumptions; independent formal review still required. This document does not close O3 Claim 3 as a whole.

## 1. Why the original I1 is not true

The original invariant in `O3_CLAIM3_RDCE_STRUCTURAL_INDUCTION_PROOF.md` §3 stated:

> After the hop cursor advances past hop `j`, no later step writes to any store slice `M[j]`.

That literal claim is false for `hop_allowed_cidrs`: the hop loop writes positive `IpAddress` intersections at `rdce.py:446–473`, and the final IP-resolution phase later writes resolved allowed domains back at lines 1055 and 1082. The previous audit was correct to leave strict I1 OPEN. Those assignments must not be relabelled as “first writes” to the same Python map.

The source and contract, however, distinguish **immutable path requirements** from **derived domains used to construct a witness**. The later writes occur only in the final IP-resolution phase, after all per-hop requirements and inter-hop transition checks have been consumed. They subtract denied ranges from a previously accumulated positive domain (or from the appropriate address-space universe), and the resulting values are used by witness construction. This supports a more accurate phase-aware invariant, but not the original strict invariant.

## 2. Revised invariant I1-P (phase-separated store integrity)

Let the evaluation phases be:

1. `HOP`: sequential per-hop required-context and produced-context processing;
2. `TRANS`: inter-hop transition checks;
3. `IPRES`: linked and independent IP-domain resolution;
4. `WIT`: witness construction.

I1-P has five clauses.

**I1-P(a) Input-fact preservation.** The evaluator does not mutate the supplied `PathEvaluationInput`, its hop specifications, required predicates, produced-context records, or transition records. These objects are treated as read-only input facts. (The frozen dataclasses are shallowly frozen; callers must not mutate nested lists/dictionaries concurrently during an evaluation.)

**I1-P(b) Hop-local construction.** During `HOP`, processing hop `h` writes only hop-indexed stores for `h`. Carry/reset logic may read the previous hop's stores but creates new dictionaries and sets for the current hop; it does not mutate the previous hop's slices. Once the cursor advances, no later `HOP` step writes the earlier hop's slices.

**I1-P(c) Read-only transition phase.** `TRANS` reads the hop-indexed required/produced stores and makes local transition bookkeeping decisions; it does not rewrite those stores.

**I1-P(d) Explicit IP finalization.** `IPRES` may update the `hop_allowed_cidrs[h]` working slot for an independent, non-pivot hop, but only by replacing it with the exact set difference `A_h \ D_h`, or `U_v \ D_h` when the hop has only denied CIDRs. Here `A_h` is the accumulated positive allowed domain, `D_h` is the union of denied CIDRs, and `U_v` is the address-space universe of the consistent IP version `v`. For linked components it writes a separate `linked_surviving` result map and does not overwrite the original per-hop allowed map. For an actively rebound pivot hop, the concrete rebound is checked in `TRANS` and the hop is excluded from generic IP finalization. These updates are domain finalization, not deletion or rewriting of the input requirements.

**I1-P(e) Terminal consumption.** After `IPRES`, no further predicate, produced-context, or transition satisfiability check reads the pre-finalization allowed-domain representation. `WIT` reads the resolved domain(s) to choose a witness, then the evaluator returns. Thus the in-place finalization does not retroactively alter any later logical decision about the path; it converts the accumulated representation into a satisfying-domain representation for witness construction.

I1-P deliberately does **not** claim that `hop_allowed_cidrs[h]` is immutable after the hop cursor passes `h`. It is a phase-aware integrity invariant that preserves source predicates and the exact denotation of the final satisfying domain.

## 3. Formal IP-domain semantics

For one unlinked hop `h`, let the positive predicates be `A_1, …, A_m` (each a finite disjunction of CIDR networks) and negative predicates be `D_1, …, D_n`.

The per-hop `IpAddress` code intersects the positive disjunctions, so after the hop loop:

\[
A_h = \bigcap_{i=1}^{m} A_i,
\qquad
D_h = \bigcup_{j=1}^{n} D_j.
\]

When at least one positive predicate exists, the satisfying IP domain is:

\[
R_h = A_h \setminus D_h.
\]

When only negative predicates exist, the satisfying domain is:

\[
R_h = U_v \setminus D_h,
\]

where `v` is the one IP version supported by all denials on that hop. An absent/mixed version or malformed CIDR returns UNKNOWN rather than UNSAT in the supported code path.

For a linked component `C` (StaticOrigin component or an EQUAL-SourceIp connected component), define:

\[
A_C = \bigcap_{h\in C,\ A_h\text{ exists}} A_h,
\qquad
D_C = \bigcup_{h\in C}D_h.
\]

If no positive set exists, the component begins with the appropriate universe `U_v`; otherwise it begins with `A_C`. The final common-origin domain is:

\[
R_C = A_C \setminus D_C.
\]

The code stores this in `linked_surviving[h]` for each hop in the component. It does not rewrite each original `hop_allowed_cidrs[h]` entry in the linked case.

## 4. Lemma: the CIDR helper operations preserve exact set meaning

**Lemma 4.1 — Intersection.** `intersect_cidr_disjunctions(X,Y)` returns a network list whose union denotes exactly `Union(X) ∩ Union(Y)` when both inputs have a consistent IP version. The implementation computes pairwise CIDR intersections; each pair contributes its exact overlap network when nonempty. Removing a result already covered by an existing broader network changes only representation, not the denoted set. Mixed IP versions return an error.

**Lemma 4.2 — Difference.** `subtract_cidr_lists(A,D)` returns a network list whose union denotes exactly `Union(A) \ Union(D)` when each side and the combination use a consistent IP version. For each denied network, the implementation preserves disjoint allowed networks, removes allowed networks contained by the denial, and partitions an allowed network with `address_exclude` when the denial is a strict subnet. Repeating this step over all denials gives sequential set difference by induction on the denial-list length. Mixed versions return an error.

These lemmas rely on Python's `ipaddress` network operations implementing their documented set-theoretic behavior. No new arithmetic or CIDR helper was introduced in this continuation.

## 5. Proof of I1-P by phase induction

### Base state

At evaluator entry, the store maps are freshly allocated at `rdce.py:268–281`. The caller-supplied input is only read. I1-P(a) holds under the no-concurrent-mutation assumption; I1-P(b)–(e) are vacuous before the first phase step.

### HOP induction step

At the start of each hop, fresh per-hop dictionaries are created at lines 287–294. For a normal continuation, the carry step reads the preceding hop's values and creates fresh dictionaries/sets at lines 312–322. For an identity/role boundary, the current hop's session/principal stores are reset and then initialized from the preceding hop's produced principal tags at lines 323–334; the source does not mutate the preceding hop's stores.

Each required predicate is processed with `hop_num` as the key. Positive CIDR predicates write/intersect only `hop_allowed_cidrs[hop_num]` (lines 446–473); denied CIDRs append only to `hop_denied_cidrs[hop_num]` (line 515); string, Boolean and Null operations write only the current hop's scope-specific slice. Produced-state processing writes `produced_state[hop_num]` and the current hop's permitted principal-tag representation. Therefore the sequential construction part is hop-local. When the loop advances, it does not later return to a previous hop's predicate or produced-context loop.

This proves I1-P(b); it does not prove the false stronger claim that no store slot for an earlier hop can ever change in later phases.

### TRANS induction step

The transition phase reads the already-built stores. PIVOT_TRANSITION checks the produced concrete origin against the target hop's allowed and denied sets (lines 801–868); IDENTITY_DERIVATION compares produced tags with target principal requirements (lines 870–889). The phase adds only local sets/maps `pivot_rebound_hops`, `pivot_rebound_active` and `pivot_rebound_from`; it does not write the per-hop input/requirement maps. Therefore I1-P(c) holds.

### IPRES induction step

The linked-component branch reads the per-hop allowed/denied requirements, computes intersections and union-denial subtraction, and assigns the final component domain into a separate `linked_surviving` map (lines 891–1015). It does not overwrite `hop_allowed_cidrs` for linked hops.

The independent-hop branch iterates over `all_hops_with_ip` (lines 1017–1024). It skips linked hops and actively rebound pivot hops (lines 1026–1029). For an unlinked hop with positive CIDRs, it computes `subtract_cidr_lists(allowed_list, denied_list)` and assigns the nonempty result at line 1055. For a deny-only hop, it computes the universe-minus-denials result and assigns it at line 1082. An empty result returns UNSAT before assignment; a mixed-version error returns UNKNOWN before assignment. Each `h_num` occurs once in the set iteration, so the finalization writes at most once per eligible hop. By Lemma 4.2 each write is an exact, monotone narrowing of the previous positive domain, or the exact complement of the deny set from the selected universe.

No positive or negative predicate input is deleted or modified. The original `input_data.hops` objects remain the authoritative requirement facts. I1-P(d) holds.

### WIT induction step

Witness construction follows IP resolution (line 1084 onward). For linked components it chooses from `linked_surviving`; for independent domains it chooses from the resolved `hop_allowed_cidrs`; for pivot hops it writes the concrete rebound origin after the generic domain loop. The witness phase does not run another predicate or transition satisfiability test. It reads the final domains and returns SAT at line 1188. This proves I1-P(e).

Therefore I1-P holds over the stated execution domain. **This does not prove I2, I3 or I4; it establishes only the revised Store Integrity component.**

## 6. Mapping to the actual source

| Invariant clause | Source locations | Evidence |
|---|---|---|
| Input fact preservation | `rdce.py:238–281`; frozen dataclass definitions `37–95` | No assignments to `input_data`, hop predicates, transition records or their fields in `evaluate`; nested containers remain caller-owned, so no concurrent external mutation is assumed. |
| Hop-local construction | `rdce.py:283–335`, `336–737`, `739–788` | Current-hop indexing; carry uses new dicts/sets and reads prior hop only. |
| Read-only transition phase | `rdce.py:790–889` | Reads requirement/produced stores; uses separate pivot bookkeeping. |
| Linked IP finalization | `rdce.py:891–1015` | `linked_surviving` is separate; original allowed entries are read only. |
| Independent IP finalization | `rdce.py:1017–1082` | Only two later `hop_allowed_cidrs` assignments, each exact set difference; linked/pivot hops skipped. |
| Terminal witness use | `rdce.py:1084–1195` | Reads resolved domains, constructs witness and returns; no subsequent constraint/transition checks. |

## 7. Assumptions and limitations

1. The input object and its nested lists/dictionaries are not concurrently mutated by a caller during evaluation.
2. CIDR input is in the documented supported fragment. Mixed IPv4/IPv6 operations return UNKNOWN; this proof does not assign a cross-family interpretation.
3. `intersect_cidr_disjunctions`, `subtract_cidr_lists`, and Python `ipaddress` implement their documented network set operations.
4. This proof is about the current RDCE source. It does not prove that all transition semantics correctly model cloud-provider execution or that every UNSAT return is sound.
5. No theorem-prover proof was run. This is a source-corresponding handwritten induction supported by line inspection and regression tests.

## 8. Classification

- Original strict I1 (“no writes to a hop slice after the cursor advances”) is **NOT TRUE** for the reused `hop_allowed_cidrs` working map and is superseded, not claimed.
- Revised I1-P (phase-separated store integrity and exact IP-domain finalization) is **PROVEN under the assumptions in §7** by the phase induction in §5.
- O3 Claim 3 overall remains **OPEN** until I2–I4 are independently re-proved against the concrete source and the revised I1-P is accepted by independent review.
- Mode B remains disabled and unauthorized.


## 9. Input-index precondition addendum (2026-11-01)

The evaluator now checks hop identifiers before creating hop-keyed stores. Each supplied `HopContextSpec.hop` must be an exact positive integer and the identifiers must be unique and strictly increasing in input order. Sparse identifiers are intentionally accepted because an isolated path excerpt may preserve its original full-path index (the regression suite explicitly accepts a one-hop input with `hop=2`). Duplicate, non-increasing, non-positive, Boolean, or non-integer identifiers return `UNKNOWN / INVALID_HOP_SEQUENCE` before any scope map is created.

This precondition prevents the map-key aliasing counterexample that could merge independent REQUEST scopes. It does not require contiguous numbering within a supplied excerpt. The current source places this preflight at `rdce.py:253–288`; the two IP finalization writes discussed above are now at `rdce.py:1180` and `rdce.py:1207` (line numbers may change after future edits). The transition preflight and IDENTITY_DERIVATION source-production check are covered in `docs/RDCE_MALFORMED_HOP_AND_TRANSITION_VALIDATION_AUDIT.md`.


## 10. Produced-context supported-domain preflight addendum (2026-11-01)

The evaluator now prevalidates every `ProducedStateModification` before constructing context stores. The currently implemented supported operation is `SET`; `CLEAR`, `RESET`, and unknown operation values return `UNKNOWN / UNSUPPORTED_PRODUCED_OPERATION` rather than being ingested as a value assignment. The key must be a non-empty string and the value must be a string, otherwise the evaluator returns UNKNOWN with `INVALID_PRODUCED_CONTEXT_KEY` or `INVALID_PRODUCED_CONTEXT_VALUE`.

This is required because the prior ingestion code assigned `produced_state[hop][key] = value` without interpreting the `operation` field. It prevents the evaluator from claiming SAT/UNSAT under a state mutation it does not implement. The current guard is in `rdce.py:358–414`; the actual SET ingestion remains at approximately `rdce.py:955–977` (line numbers may change).

The phase-separated I1-P argument therefore has an additional precondition: all produced-context records admitted to HOP are validated SET records with string keys and string values. This does not prove I2–I4 and does not implement the design-level RESET requirement. O3 Claim 3 remains OPEN pending the remaining invariants and independent review.
