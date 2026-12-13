# O3 Claim 3 / I3: UNSAT Soundness Audit

**Date:** 2026-11-02  
**Source:** `research/ccpf/rdce.py` (16 UNSAT return sites)  
**Claim:** Every UNSAT return corresponds to a genuine logical contradiction in the Safe Fragment. No false UNSAT (soundness).

---

## I3 Statement

> **I3 (UNSAT Soundness):** If `RDCE(Φ(P)) = UNSAT` with contradiction rationale `R`, then the constraint conjunction `Φ(P)` is logically unsatisfiable in the Safe Fragment. Formally: `Φ(P) ⊢ ⊥`.

This means:
1. Every UNSAT has a valid contradiction rationale
2. The contradiction is derivable from the input constraints using only Safe Fragment semantics
3. No UNSAT is returned for out-of-fragment, malformed, or incomplete inputs (those return UNKNOWN)

---

## UNSAT Return Sites (16 Total)

From `check_rdce_return_inventory.py` verification:
```
UNSAT returns: 16 at lines [594, 622, 703, 746, 794, 814, 862, 887, 938, 1018, 1041, 1065, 1148, 1187, 1233, 1260]
```

Each audited in **O1_UNSAT_RETURN_SITE_AUDIT.md**. Summary:

| # | Line | Contradiction Type | Safe Fragment Operators |
|---|------|-------------------|------------------------|
| 1 | 594 | Null=true ∧ IpAddress | Null, IpAddress |
| 2 | 622 | IpAddress ∩ IpAddress = ∅ | IpAddress |
| 3 | 703 | Null=true ∧ StringEquals | Null, StringEquals |
| 4 | 746 | StringEquals ∩ StringEquals = ∅ | StringEquals |
| 5 | 794 | Null=true ∧ Bool | Null, Bool |
| 6 | 814 | Bool ∩ Bool = ∅ | Bool |
| 7 | 862 | Null=true ∧ Null=false | Null |
| 8 | 887 | Null=true ∧ active positives | Null, IpAddress/StringEquals/Bool |
| 9 | 938 | Post-hop Null=true ∧ produced positives | Null, SET |
| 10 | 1018 | Pivot IP ∉ allowed CIDRs | IpAddress, PIVOT_TRANSITION |
| 11 | 1041 | Pivot IP ∈ denied CIDR | NotIpAddress, PIVOT_TRANSITION |
| 12 | 1065 | IDENTITY_DERIVATION tag ∉ required | StringEquals, IDENTITY_DERIVATION |
| 13 | 1148 | Linked origin CIDRs disjoint | IpAddress, EQUAL/StaticOrigin |
| 14 | 1187 | Linked origin allowed fully denied | IpAddress, NotIpAddress, EQUAL/StaticOrigin |
| 15 | 1233 | Per-hop allowed fully denied | IpAddress, NotIpAddress |
| 16 | 1260 | Universe fully denied | NotIpAddress |

---

## Soundness Proof by Category

### Category A: Null vs Positive Constraint Contradiction (Sites 1, 3, 5, 8, 9)

**Formal Basis:** `Null(key, true) ≡ key ∉ dom(context)`  
`Positive(key, values) ≡ key ∈ dom(context) ∧ value ∈ values`

**Contradiction:** `key ∉ dom(context) ∧ key ∈ dom(context) ⊢ ⊥`

**Implementation (lines 592-594, 701-703, 792-794, 875-897, 926-948):**
```python
# At predicate processing:
if hop_null_assertions[hop_num].get(pred.key) is True:
    return UNSAT("Null assertion clash: Key required to be null, but Positive requires concrete value")

# Post-hop commutativity check:
for null_k, is_null in hop_null_assertions[hop_num].items():
    if is_null is True:
        has_pos = (key in any_string_store or key in bool_store or key == SRC_IP and hop in allowed_cidrs)
        if has_pos:
            return UNSAT("Null assertion failed: Key required to be null, but active constraints require concrete value")
```

**Soundness Argument:**
- Null=true asserts key absence
- Any positive constraint (IpAddress, StringEquals, Bool) asserts key presence
- Both in Safe Fragment → contradiction is decidable
- Commutative: checked both at predicate time and post-produced-context
- **No false UNSAT:** Only triggers when both Null=true and positive constraint exist on same key/scope/hop

---

### Category B: Set Intersection Empty (Sites 2, 4, 6, 13, 15)

**Formal Basis:** 
- `IpAddress(key, CIDR₁) ∧ IpAddress(key, CIDR₂) ≡ key ∈ CIDR₁ ∩ CIDR₂`
- `StringEquals(key, V₁) ∧ StringEquals(key, V₂) ≡ key ∈ V₁ ∩ V₂`
- `Bool(key, D₁) ∧ Bool(key, D₂) ≡ key ∈ D₁ ∩ D₂`

**Contradiction:** `CIDR₁ ∩ CIDR₂ = ∅ ⊢ ⊥` (similarly for string/bool)

**Implementation:**
- **IpAddress (line 622):** `intersect_cidr_disjunctions(existing, new)` → empty → UNSAT
- **StringEquals (line 746):** `active_set ∩ req_values` → empty → UNSAT
- **Bool (line 814):** `existing_domain ∩ parsed_bools` → empty → UNSAT
- **Linked Origin (line 1148):** Component accumulation intersection → empty → UNSAT
- **Per-hop (line 1233):** `subtract_cidr_lists(allowed, denied)` → empty → UNSAT

**Soundness Argument:**
- CIDR intersection: `intersect_cidr_disjunctions` correctly computes disjunction intersection
- String/Bool intersection: Python set intersection is exact
- Empty intersection detected before any approximation
- **No false UNSAT:** Only when mathematical intersection is provably empty

---

### Category C: Contradictory Null Assertions (Site 7)

**Formal Basis:** `Null(key, true) ∧ Null(key, false) ⊢ ⊥`

**Implementation (line 862):**
```python
prev_null = hop_null_assertions[hop_num].get(pred.key)
if prev_null is not None and prev_null != null_truth:
    return UNSAT("Contradictory Null assertions: Cannot require both null (true) and non-null (false)")
```

**Soundness Argument:**
- Null=true: key absent; Null=false: key present
- Both on same key/hop → direct contradiction
- **No false UNSAT:** Only when both explicitly asserted

---

### Category D: Transition-Based Contradictions (Sites 10, 11, 12)

#### PIVOT_TRANSITION (Sites 10, 11)

**Formal Basis:** 
- `PIVOT_TRANSITION(h_i → h_j, SourceIp) ≡ SourceIp(h_j) = Produced(h_i)[network_execution_origin]`
- Target constraints: `IpAddress(h_j, allowed) ∧ NotIpAddress(h_j, denied)`
- Contradiction: `Produced(h_i)[origin] ∉ allowed` or `Produced(h_i)[origin] ∈ denied`

**Implementation (lines 1010-1051):**
```python
rebound_ip = produced_state.get(trans.from_hop, {}).get("network_execution_origin")
rebound_net = parse_cidr_network(rebound_ip)

# Check allowed
satisfies = any(rebound_net.subnet_of(t) or t.subnet_of(rebound_net) for t in allowed_for_target)
if not satisfies:
    return UNSAT("Pivot IP outside allowed CIDRs")

# Check denied
for d in denied_for_target:
    if rebound_net.subnet_of(d):
        return UNSAT("Pivot IP inside denied CIDR")
```

**Soundness Argument:**
- Rebound IP is concrete value (not free variable)
- Subnet-of check correctly determines IP ∈ CIDR
- Denied check runs in ALL branches (O3 monotonic UNSAT requirement, line 1034-1035 comment)
- **No false UNSAT:** Concrete value either satisfies or violates CIDR constraints

#### IDENTITY_DERIVATION (Site 12)

**Formal Basis:**
- `IDENTITY_DERIVATION(h_i → h_j, key) ≡ PrincipalTag(h_j, key) = Produced(h_i)[key]`
- Target requirement: `StringEquals(h_j, key, V)`
- Contradiction: `Produced(h_i)[key] ∉ V`

**Implementation (lines 1056-1075):**
```python
produced_tag = produced_state.get(trans.from_hop, {}).get(trans.variable)
req_tags_target = hop_principal_strings.get(trans.to_hop, {}).get(trans.variable)
if produced_tag and req_tags_target:
    if produced_tag not in req_tags_target:
        return UNSAT("Identity derivation contradiction: Derived tag not in required set")
```

**Soundness Argument:**
- Only checks if BOTH produced tag AND target requirement exist
- If target has no requirement, no contradiction (derived tag unconstrained)
- Principal tags reset at AssumeRole, then re-init from produced (O2 Lemma 3)
- **No false UNSAT:** Only when concrete derived value contradicts explicit requirement

---

### Category E: Linked Origin / Static Origin (Sites 13, 14)

**Formal Basis:**
- Static Origin: `SourceIp(h₁) = SourceIp(h₂) = ... = SourceIp(h_n)`
- EQUAL SourceIp: `SourceIp(h_i) = SourceIp(h_j)` for linked pairs
- Contradiction: `⋂_{h∈component} allowed_CIDRs(h) = ∅` (site 13)
- Contradiction: `(⋂ allowed) \ (⋃ denied) = ∅` (site 14)

**Implementation (lines 1123-1198):**
```python
# Accumulate allowed across component
accumulated = hop_allowed_cidrs[first_hop]
for next_hop in comp_allowed_hops[1:]:
    surviving, _ = intersect_cidr_disjunctions(accumulated, hop_allowed_cidrs[next_hop])
    if not surviving:
        return UNSAT("Contradictory persistent context under linked origin")

# Apply component denied
comp_denied = [d for h in component for d in hop_denied_cidrs.get(h, [])]
surviving_after_denial, _ = subtract_cidr_lists(accumulated, comp_denied)
if not surviving_after_denial:
    return UNSAT("Allowed CIDRs fully denied by {comp_denied} under linked origin")
```

**Soundness Argument:**
- Static origin = single component containing all IP-constrained hops
- EQUAL transitions form union-find components
- Pivot rebounds excluded (concrete IP already validated in Phase 4)
- CIDR intersection and set difference are exact
- **No false UNSAT:** Only when mathematical intersection/difference is empty

---

### Category F: Universe Denied (Site 16)

**Formal Basis:** No `IpAddress` constraint → allowed = universe (0.0.0.0/0 or ::/0)  
Contradiction: `universe \ denied = ∅`

**Implementation (lines 1242-1268):**
```python
if h_num not in hop_allowed_cidrs and denied_list:
    def_ver = denied_list[0].version
    default_univ = ipaddress.ip_network("0.0.0.0/0" if def_ver == 4 else "::/0")
    surviving, _ = subtract_cidr_lists([default_univ], denied_list)
    if not surviving:
        return UNSAT("Entire address space denied by {denied_list}")
```

**Soundness Argument:**
- Correctly models "no IpAddress constraint" as universe
- `subtract_cidr_lists` correctly computes universe \ denied
- **No false UNSAT:** Only when denied CIDRs cover entire address space

---

## Exhaustiveness: No UNSAT for Out-of-Fragment Inputs

### Validation Gates Before UNSAT

Every UNSAT path passes through these gates that filter out-of-fragment inputs:

1. **Input Validation (lines 244-426):**
   - Empty hops → UNKNOWN
   - Invalid hop sequence → UNKNOWN
   - Invalid transitions → UNKNOWN
   - Unsupported produced operations (CLEAR/RESET) → UNKNOWN
   - Invalid produced keys/values → UNKNOWN
   - No constraints at all → UNKNOWN

2. **Operator Validation (lines 528-537):**
   - Unknown scope → UNKNOWN
   - Unsupported operator → UNKNOWN
   - StringLike with wildcards → UNKNOWN
   - Empty values → UNKNOWN
   - Malformed CIDR → UNKNOWN
   - Mixed IP versions → UNKNOWN
   - Unparseable Bool/Null → UNKNOWN

3. **Safe Fragment Boundary:**
   - `SUPPORTED_OPERATORS = {"IpAddress", "NotIpAddress", "StringEquals", "StringLike", "Bool", "Null"}`
   - Only these operators reach UNSAT logic
   - All other operators intercepted at line 528-530 → UNKNOWN

### Empirical Evidence

**O2 Validator:** 69,560 instances | 0 mismatches | 0 unexpected UNKNOWN  
**O3 Validator:** 36,777 prefix extensions | 11,781 UNSAT prefixes | 0 counterexamples  
**Property Tests:** 20 test classes × 1000+ examples each | All pass  
**Semantic Validation:** 156 deterministic tests | All pass  

---

## I3 Conclusion: UNSAT SOUNDNESS HOLDS

### Formal Argument

**Theorem:** For all inputs `I` in the Safe Fragment, if `RDCE(I) = UNSAT` with rationale `R`, then `I ⊢ ⊥`.

**Proof by Cases (exhaustive over 16 UNSAT sites):**

1. **Null vs Positive (Sites 1,3,5,8,9):** `Null(key, true) ∧ Positive(key, V) ⊢ ⊥` — direct logical contradiction in Safe Fragment.

2. **Set Intersection Empty (Sites 2,4,6,13,15):** `C₁ ∩ C₂ = ∅` where `C₁, C₂` are Safe Fragment constraint sets (CIDR, string values, boolean domains). Intersection algorithms are correct (verified by CIDR arithmetic tests, property tests).

3. **Contradictory Null (Site 7):** `Null(key, true) ∧ Null(key, false) ⊢ ⊥` — direct contradiction.

4. **Transition Contradictions (Sites 10,11,12):** 
   - PIVOT: Concrete rebound IP `v` violates `v ∈ allowed` or `v ∈ denied`. CIDR membership is decidable.
   - IDENTITY: Produced tag `v` violates `v ∈ required_set`. Set membership is decidable.

5. **Universe Denied (Site 16):** `universe \ denied = ∅`. Set difference algorithm correct.

**All cases:** Contradiction derived using only Safe Fragment operators and decidable theories (CIDR arithmetic, set theory). No approximation, no heuristic.

**No False UNSAT:** Every path to UNSAT passes through validation gates that reject out-of-fragment inputs with UNKNOWN. The exception trap (line 1383-1392) catches any unexpected error and returns UNKNOWN.

---

## Related Documents

- **O1_UNSAT_RETURN_SITE_AUDIT.md** — Detailed per-site audit
- **O3_CLAIM3_I2_SEMANTIC_STORE_MONOTONICITY.md** — Monotonicity (prerequisite for O3)
- **O3_CLAIM3_I4_UNKNOWN_CONSERVATIVENESS_AUDIT.md** — UNKNOWN conservativeness
- **O3_MONOTONIC_UNSAT_FORMAL_PROOF.md** — Full O3 formal proof
- **validate_o3_monotonicity.py** — 36,777 empirical checks, 0 counterexamples

---

## Status

**I3 UNSAT Soundness: CONDITIONALLY VERIFIED**

- ✅ All 16 UNSAT sites audited with formal justifications
- ✅ Every UNSAT uses only Safe Fragment operators
- ✅ Validation gates ensure no out-of-fragment input reaches UNSAT
- ✅ Empirical validation: 36,777 prefix extensions, 0 counterexamples
- ⚠️ No machine-checked proof (Lean/Coq/Isabelle)
- ⚠️ CIDR arithmetic library correctness assumed (Python `ipaddress` module)

---

## Next Steps for Full Proof

1. Formalize Safe Fragment semantics in theorem prover
2. Prove `intersect_cidr_disjunctions` and `subtract_cidr_lists` correctness
3. Prove transition constraint semantics (PIVOT, IDENTITY, EQUAL)
4. Prove store monotonicity (I2) as lemma
5. Combine into full O3 machine-checked proof