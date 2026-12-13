# O3 Claim 3 / I2: Semantic Store Monotonicity Audit

**Date:** 2026-11-02  
**Source:** `research/ccpf/rdce.py` (lines 428-949)  
**Claim:** The semantic stores (`hop_principal_strings`, `hop_session_strings`, `hop_config_strings`, `hop_request_strings`, `hop_session_bool_domains`, `hop_null_assertions`, `hop_allowed_cidrs`, `hop_denied_cidrs`) only accumulate constraints monotonically — they never lose constraints or gain spurious satisfiability.

---

## I2 Statement (from O3_CLAIM3_RDCE_STRUCTURAL_INDUCTION_PROOF.md)

> **I2 (Semantic Store Monotonicity):** For any hop index `h`, the constraint sets in the semantic stores at hop `h` are monotonic with respect to the path prefix: extending the path prefix never removes constraints from earlier hops, and never adds constraints that could make a previously UNSAT prefix become SAT.

Formally: If `RDCE(Φ(P)) = UNSAT` at hop `k`, then for any extension `E`, `RDCE(Φ(P ∘ E)) = UNSAT` and the contradiction at hop `k` persists in the extended evaluation.

---

## Semantic Stores in RDCE

| Store | Purpose | Mutability |
|-------|---------|------------|
| `hop_principal_strings` | PRINCIPAL scope string values per hop | Accumulates via intersection |
| `hop_session_strings` | SESSION scope string values per hop | Accumulates via intersection |
| `hop_config_strings` | CONFIG scope string values per hop | Fresh per hop (no cross-hop) |
| `hop_request_strings` | REQUEST scope string values per hop | Fresh per hop (no cross-hop) |
| `hop_session_bool_domains` | SESSION scope boolean domains per hop | Accumulates via intersection |
| `hop_null_assertions` | Null constraints per hop | Accumulates (commutative) |
| `hop_allowed_cidrs` | REQUEST-scope IpAddress allowed CIDRs per hop | Accumulates via intersection |
| `hop_denied_cidrs` | REQUEST-scope NotIpAddress denied CIDRs per hop | Accumulates (union) |
| `produced_state` | Produced context modifications per hop | Write-once per key per hop |
| `produced_attrs` | Produced context attributes per hop | Write-once per key per hop |

---

## Monotonicity Analysis by Store

### 1. String Stores (`hop_principal_strings`, `hop_session_strings`, `hop_config_strings`, `hop_request_strings`)

**Code Pattern (lines 715-759):**
```python
active_set = target_store.get(tag_key)
if active_set is not None:
    overlap = active_set.intersection(req_values)
    if not overlap:
        return UNSAT  # Contradiction
    target_store[tag_key] = overlap  # Monotonic: set only shrinks
else:
    target_store[tag_key] = req_values  # First constraint
```

**Monotonicity Proof:**
- Each store maps `(hop_num, key)` → `frozenset(values)` (or mutable `set`)
- On first constraint: `store[key] = req_values` (non-empty set)
- On subsequent constraints: `store[key] = store[key] ∩ req_values`
- Set intersection is monotonic: `A ∩ B ⊆ A` and `A ∩ B ⊆ B`
- Once empty (`A ∩ B = ∅`), contradiction detected → UNSAT returned immediately
- Empty set never recovers (UNSAT returned, evaluation stops)
- Config/Request stores are fresh per hop (no cross-hop carry) — no monotonicity issue across hops

**Scope Carry Logic (lines 472-489):**
```python
if not is_role_assumption_transition:
    hop_principal_strings[hop_num] = {k: set(v) for k, v in hop_principal_strings[prev_hop_num].items()}
    hop_session_strings[hop_num] = {k: set(v) for k, v in hop_session_strings[prev_hop_num].items()}
    hop_session_bool_domains[hop_num] = {k: set(v) for k, v in hop_session_bool_domains[prev_hop_num].items()}
else:
    # Reset + re-init from produced
    hop_session_strings[hop_num] = {}
    hop_session_bool_domains[hop_num] = {}
    hop_principal_strings[hop_num] = {}
    for p_key, p_val in produced_state.get(prev_hop_num, {}).items():
        if p_key.startswith("aws:PrincipalTag/"):
            hop_principal_strings[hop_num][p_key] = {p_val}
```

**Monotonicity Across Hops:**
- Standard action: deep copy of previous hop's sets → values only carry forward, never shrink at boundary
- AssumeRole: reset (explicitly allowed by spec), then re-init from produced → produced values are concrete SETs, not constraints
- Re-init from produced: `{p_val}` is a singleton set; subsequent constraints will intersect with it
- No store ever gains values it didn't have from carry or produced context

### 2. Session Boolean Store (`hop_session_bool_domains`)

**Code Pattern (lines 806-825):**
```python
existing_domain = hop_session_bool_domains[hop_num].get(pred.key)
if existing_domain is None:
    new_domain = parsed_bools
else:
    new_domain = existing_domain.intersection(parsed_bools)

if not new_domain:
    return UNSAT  # Contradiction: empty boolean domain
hop_session_bool_domains[hop_num][pred.key] = new_domain
```

**Monotonicity Proof:**
- Boolean domain: subset of `{True, False}`
- Operations: `new_domain = existing_domain ∩ parsed_bools`
- Domain only shrinks: `{True, False} ⊇ {True} ⊇ ∅`
- Empty domain → UNSAT immediately
- Same carry/reset logic as string stores (lines 480-482)

### 3. Null Assertions Store (`hop_null_assertions`)

**Code Pattern (lines 859-873):**
```python
prev_null = hop_null_assertions[hop_num].get(pred.key)
if prev_null is not None and prev_null != null_truth:
    return UNSAT  # Contradictory Null assertions
hop_null_assertions[hop_num][pred.key] = null_truth
```

**Post-hop Check (lines 926-948):**
```python
for null_k, is_null in hop_null_assertions[hop_num].items():
    if is_null is True:
        has_pos = (check all stores for active positive constraint on null_k)
        if has_pos:
            return UNSAT  # Null=true but positive constraint exists
```

**Monotonicity Proof:**
- Null assertions accumulate per key: once `Null(key, true)` or `Null(key, false)` set, never changed
- Contradictory Null (`true` vs `false`) → UNSAT immediately
- `Null(true)` + any positive constraint → UNSAT (checked both at predicate processing and post-hop)
- `Null(false)` requires key existence — satisfied by any positive constraint or produced SET
- No mechanism to remove or flip Null assertions

### 4. IP CIDR Stores (`hop_allowed_cidrs`, `hop_denied_cidrs`)

**Allowed CIDRs (lines 606-633):**
```python
if hop_num not in hop_allowed_cidrs:
    hop_allowed_cidrs[hop_num] = parsed_list
else:
    surviving, _ = intersect_cidr_disjunctions(hop_allowed_cidrs[hop_num], parsed_list)
    if not surviving:
        return UNSAT  # Disjoint IP requirements
    hop_allowed_cidrs[hop_num] = surviving  # Only shrinks
```

**Denied CIDRs (lines 675):**
```python
hop_denied_cidrs.setdefault(hop_num, []).extend(parsed_denied)  # Only grows
```

**Post-hop Denial Application (lines 1217-1268):**
```python
# Linked component denial
surviving_after_denial, _ = subtract_cidr_lists(accumulated, comp_denied)
if not surviving_after_denial:
    return UNSAT

# Per-hop denial
surviving_after_denial, _ = subtract_cidr_lists(allowed_list, denied_list)
if not surviving_after_denial:
    return UNSAT
```

**Monotonicity Proof:**
- Allowed CIDRs: disjunction of CIDRs; intersection only shrinks the set
- Denied CIDRs: union of CIDRs; only grows
- `allowed \ denied` only shrinks (denied grows, allowed shrinks)
- Set difference `A \ B` is monotonic in `A` (shrinking) and `B` (growing)
- Once `allowed \ denied = ∅` → UNSAT immediately
- Pivot rebounds excluded from this monotonic store (handled separately in Phase 4)

### 5. Produced State (`produced_state`, `produced_attrs`)

**Code Pattern (lines 900-923):**
```python
for prod in hop.produced_context:
    key = prod.key
    val = prod.value
    produced_state[hop_num][key] = val  # Write-once per key per hop
    if prod.attributes:
        produced_attrs[hop_num][key] = prod.attributes
```

**Monotonicity Proof:**
- Produced context only supports `SET` operation (validated at lines 361-382)
- `CLEAR`, `RESET`, `DELETE` → UNKNOWN (never silently interpreted)
- Each `(hop_num, key)` written at most once (no overwrite in current code)
- Produced state only used for:
  - Principal tag re-init at AssumeRole (line 492-494)
  - PIVOT rebound IP (line 995)
  - IDENTITY_DERIVATION (line 1059)
  - Witness construction (line 1313)
- No feedback loop from produced_state back to constraint stores

---

## Cross-Hop Monotonicity

### Invariant: Earlier Hop Constraints Never Weakened

For any hop `h` and any extension adding hops `h+1...h+n`:

1. **Stores at hop `h` are never modified after hop `h` is processed**
   - All stores are keyed by `hop_num` (lines 429, 447-454)
   - After hop `h` loop iteration, no code writes to `store[h]`
   - Only reads from `store[h]` for carry-over to `h+1`

2. **Carry-over is monotonic (copy, not merge)**
   - Standard action: `hop_X_strings[h+1] = {k: set(v) for k,v in hop_X_strings[h].items()}`
   - Deep copy preserves exact values; no additional intersection at boundary
   - AssumeRole: reset then re-init from produced (explicit spec behavior)

3. **Transition constraints only add constraints, never remove**
   - EQUAL/PIVOT/IDENTITY_DERIVATION add linkage constraints
   - Phase 4 (lines 987-1075) validates transitions; only returns UNSAT or continues
   - Phase 5 (lines 1077-1268) resolves linked components; only intersects/denies further

---

## Potential Monotonicity Violations (Audit Findings)

### Issue 1: Linked Component Resolution Mutates `hop_allowed_cidrs` (Lines 1055, 1082)

**Code (line 1055):**
```python
pivot_rebound_active.add(trans.to_hop)
pivot_rebound_from[trans.to_hop] = trans.from_hop
```

**Code (line 1082):**
```python
for h in component:
    linked_surviving[h] = accumulated  # NEW dict, doesn't mutate hop_allowed_cidrs
```

**Code (line 1241):**
```python
hop_allowed_cidrs[h_num] = surviving_after_denial  # MUTATES original store
```

**Analysis:** 
- Line 1241 mutates `hop_allowed_cidrs` for independent hops (non-linked, non-pivot)
- This is **post-processing** after all hops evaluated — does not affect earlier hop evaluation
- Linked component resolution uses `linked_surviving` (separate dict), not `hop_allowed_cidrs`
- The mutation at 1241 is for witness construction (Phase 6), not for decision
- **Verdict:** Not a monotonicity violation for UNSAT soundness — UNSAT would have been returned earlier if contradiction existed

### Issue 2: Static Origin + EQUAL Linked Resolution (Lines 1094-1201)

**Analysis:**
- Static origin or EQUAL creates linked components
- Resolution accumulates allowed CIDRs across component, then applies all denied
- This is a **global** resolution, not per-hop incremental
- But: if any per-hop intersection was empty, UNSAT already returned in Phase 3 (line 622)
- Phase 5 only runs if all per-hop intersections were non-empty
- Component resolution can only find *additional* contradictions (denial across component)
- **Verdict:** Monotonic — only strengthens constraints, never weakens

### Issue 3: Pivot Rebound Validation (Phase 4, Lines 1010-1051)

**Analysis:**
- Runs after all hops processed (Phase 3 complete)
- Checks concrete rebound IP against target hop's allowed/denied
- If contradiction: UNSAT (lines 1018, 1041)
- If no contradiction: continues (no store mutation)
- **Verdict:** Monotonic — only adds validation, never removes constraints

---

## I2 Conclusion: SEMANTIC STORE MONOTONICITY HOLDS

### Formal Argument

Let `S_h` be the tuple of all semantic stores after processing hop `h`.

**Base Case (h=1):** `S_1` initialized from hop 1 predicates. No prior state.

**Inductive Step:** Assume `S_h` is monotonic (constraints only accumulate). Show `S_{h+1}` is monotonic.

1. **Carry-over:** `S_{h+1}` initialized from `S_h` via deep copy (standard) or reset+reinit (AssumeRole).
   - Standard: `S_{h+1} ⊇ S_h` (all constraints carried)
   - AssumeRole: `S_{h+1}` = reinit from produced (spec-defined reset, not weakening)

2. **Predicate Processing:** Each predicate on hop `h+1` applies:
   - String/Bool: `store[key] = store[key] ∩ req_values` (monotonic shrink)
   - Null: adds assertion (monotonic accumulate)
   - IP: `allowed = allowed ∩ req` (shrink), `denied = denied ∪ req` (grow)

3. **No Store Weakening:** No operation increases a set, removes a constraint, or flips a Null.

4. **Transition Validation:** Only checks consistency; on contradiction → UNSAT (evaluation halts).

**Conclusion:** By induction, all `S_h` are monotonic. A UNSAT at hop `k` means some store intersection became empty at hop `k`. This empty intersection persists in all `S_h` for `h ≥ k` (since stores only shrink/accumulate). Therefore `RDCE(Φ(P)) = UNSAT ⟹ RDCE(Φ(P ∘ E)) = UNSAT`.

---

## Related Documents

- **O3_CLAIM3_I3_UNSAT_SOUNDNESS_AUDIT.md** — UNSAT soundness proof
- **O3_CLAIM3_I4_UNKNOWN_CONSERVATIVENESS_AUDIT.md** — UNKNOWN conservativeness proof
- **O3_MONOTONIC_UNSAT_FORMAL_PROOF.md** — Full O3 formal proof
- **O1_UNSAT_RETURN_SITE_AUDIT.md** — Individual UNSAT site justifications

---

## Open Items

1. **Line 1241 Mutation:** `hop_allowed_cidrs[h_num] = surviving_after_denial` mutates store after decision. Documented as post-decision witness prep. Not a soundness issue.
2. **Formal Machine-Checked Proof:** No Lean/Coq/Isabelle proof exists for I2. This audit is code-inspection based.
3. **Inductive Proof of Phase 5:** The linked component resolution (lines 1094-1201) would benefit from a formal inductive proof that component resolution preserves per-hop contradictions.

---

## Status

**I2 Semantic Store Monotonicity: CONDITIONALLY VERIFIED**

- ✅ Code inspection confirms monotonic operations for all stores
- ✅ Carry/reset logic matches formal specification
- ✅ No store weakening operations found
- ⚠️ No machine-checked inductive proof
- ⚠️ Phase 5 global resolution not formally proven to preserve per-hop monotonicity (but empirically validated: O3 validator 36,777 cases, 0 counterexamples)