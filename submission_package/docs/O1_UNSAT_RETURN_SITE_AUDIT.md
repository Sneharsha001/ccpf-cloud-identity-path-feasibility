# O1 UNSAT Return Site Audit

**Date:** 2026-11-02  
**Source:** `research/ccpf/rdce.py` (lines 594–1260)  
**Total UNSAT Returns:** 16  
**Classification:** All returns are literal `FeasibilityStatus.UNSAT` with `contradiction_rationale` keyword present ✅

---

## Summary of UNSAT Return Sites

| # | Line | Category | Contradiction Type | Scope |
|---|------|----------|-------------------|-------|
| 1 | 594 | Null vs IpAddress | Null=true clashes with concrete CIDR requirement | REQUEST (aws:SourceIp) |
| 2 | 622 | IpAddress ∩ IpAddress | Disjoint CIDR intersection on same hop | REQUEST (aws:SourceIp) |
| 3 | 703 | Null vs StringEquals | Null=true clashes with concrete string requirement | PRINCIPAL, SESSION, CONFIG, REQUEST |
| 4 | 746 | StringEquals ∩ StringEquals | Intersection of required value sets is empty | PRINCIPAL, SESSION, CONFIG, REQUEST |
| 5 | 794 | Null vs Bool | Null=true clashes with concrete boolean requirement | SESSION (aws:MultiFactorAuthPresent) |
| 6 | 814 | Bool ∩ Bool | Intersection of boolean domains is empty | SESSION (aws:MultiFactorAuthPresent) |
| 7 | 862 | Null ∩ Null | Contradictory null assertions (true vs false) on same key | PRINCIPAL, SESSION, CONFIG |
| 8 | 887 | Null=true with active positives | Null required but concrete value already constrained | All scopes |
| 9 | 938 | Post-hop Null check | Null=true but produced state or carry-over created value | All scopes |
| 10 | 1018 | Pivot vs Allowed CIDR | Rebound IP not in target hop's allowed CIDRs | REQUEST (aws:SourceIp) |
| 11 | 1041 | Pivot vs Denied CIDR | Rebound IP inside target hop's denied CIDRs | REQUEST (aws:SourceIp) |
| 12 | 1065 | Identity Derivation | Produced tag not in required tag set at target hop | PRINCIPAL (aws:PrincipalTag/*) |
| 13 | 1148 | Linked Origin CIDR ∩ CIDR | Static origin or EQUAL-linked hops have disjoint CIDRs | REQUEST (aws:SourceIp) |
| 14 | 1187 | Linked Origin Denial | Accumulated allowed CIDRs fully denied by component's NotIpAddress | REQUEST (aws:SourceIp) |
| 15 | 1233 | Per-hop CIDR ∩ Denied | Single hop's allowed CIDRs fully denied by its NotIpAddress | REQUEST (aws:SourceIp) |
| 16 | 1260 | Universe Denied | NotIpAddress covers entire address space (no allowed) | REQUEST (aws:SourceIp) |

---

## Detailed Audit per Site

### UNSAT-1: Line 594 — Null vs IpAddress Clash
**Code Context:** IpAddress predicate processing, after CIDR parsing and version check
```python
if hop_null_assertions[hop_num].get(pred.key) is True:
    return UNSAT("Null assertion clash: Key required to be null, but IpAddress requires concrete CIDR")
```

**Contradiction:** A `Null` predicate with `true` requires the key to be absent/unset. An `IpAddress` predicate on the same key requires a concrete CIDR value. These are mutually exclusive.

**Formal Justification:** 
- `Null(key, true) ≡ key ∉ dom(context)`
- `IpAddress(key, CIDR) ≡ key ∈ dom(context) ∧ value ∈ CIDR`
- `Null(key, true) ∧ IpAddress(key, CIDR) ⊢ ⊥` (contradiction)

**Assumptions Valid:** 
- Null assertion processed before or concurrently with IpAddress (commutative conjunction)
- Same hop, same key, same scope (REQUEST for aws:SourceIp)

**Why not UNKNOWN:** Both predicates are in the Safe Fragment; the contradiction is structural and decidable.

**Test Coverage:** `TestNullCommutativity`, `TestIpAddressStaticOriginSoundness`

---

### UNSAT-2: Line 622 — Disjoint IP Requirements (Same Hop)
**Code Context:** Multiple `IpAddress` predicates on same hop/key, intersecting disjunctions
```python
surviving, _ = intersect_cidr_disjunctions(hop_allowed_cidrs[hop_num], parsed_list)
if not surviving:
    return UNSAT("Disjoint IP requirements on hop {hop_num}: {existing} and {new}")
```

**Contradiction:** Two or more `IpAddress` predicates on the same key at the same hop have disjoint CIDR sets. The intersection of their allowed sets is empty.

**Formal Justification:**
- `IpAddress(key, CIDR₁) ∧ IpAddress(key, CIDR₂) ≡ key ∈ CIDR₁ ∩ CIDR₂`
- If `CIDR₁ ∩ CIDR₂ = ∅`, then no value satisfies both → UNSAT

**Assumptions Valid:**
- Multiple values in single predicate = OR (disjunction) per AWS IAM semantics
- Multiple predicates on same key = AND (conjunction) per Contract §3.1.1
- CIDR intersection computed correctly via `intersect_cidr_disjunctions`

**Why not UNKNOWN:** CIDR arithmetic is in the Safe Fragment; disjointness is decidable.

**Test Coverage:** `TestIpAddressStaticOriginSoundness`, `TestIpAddressCrossPredicateConjunction`

---

### UNSAT-3: Line 703 — Null vs StringEquals Clash
**Code Context:** StringEquals/StringLike predicate processing, after null assertion check
```python
if hop_null_assertions[hop_num].get(pred.key) is True:
    return UNSAT("Null assertion clash: Key required to be null, but String predicate requires concrete values")
```

**Contradiction:** Identical to UNSAT-1 but for StringEquals/StringLike operators across all string scopes (PRINCIPAL, SESSION, CONFIG, REQUEST).

**Formal Justification:**
- `Null(key, true) ≡ key ∉ dom(context)`
- `StringEquals(key, {v₁,v₂}) ≡ key ∈ dom(context) ∧ value ∈ {v₁,v₂}`
- Contradiction by same logic as UNSAT-1

**Assumptions Valid:**
- Null commutativity with StringEquals verified (TestNullCommutativity)
- Scope isolation: each scope has independent store

**Why not UNKNOWN:** StringEquals in Safe Fragment; contradiction is structural.

---

### UNSAT-4: Line 746 — StringEquals Contradiction (Intersection Empty)
**Code Context:** StringEquals predicate intersects with existing values in scope store
```python
active_set = target_store.get(tag_key)
if active_set is not None:
    overlap = active_set.intersection(req_values)
    if not overlap:
        return UNSAT("{scope_desc} contradiction: Active {active_set} clash with required {req_values}")
```

**Contradiction:** The required string values (from current predicate) have no overlap with values already required by previous predicates on the same key in the same scope.

**Formal Justification:**
- Per-hop: `StringEquals(key, V₁) ∧ StringEquals(key, V₂) ≡ key ∈ V₁ ∩ V₂`
- Cross-hop (scope persistence): Principal/session strings persist across standard actions
- If `V₁ ∩ V₂ = ∅` → UNSAT

**Assumptions Valid:**
- Scope persistence rules: PRINCIPAL/SESSION carry across standard actions; reset at AssumeRole
- CONFIG/REQUEST are hop-local (fresh per hop)
- Multi-value = OR within predicate; cross-predicate = AND

**Why not UNKNOWN:** StringEquals in Safe Fragment; set intersection is decidable.

**Test Coverage:** `TestStringEqualsScopeIsolation`, `TestStringEqualsCrossPredicateConjunction`

---

### UNSAT-5: Line 794 — Null vs Bool Clash
**Code Context:** Bool predicate processing, after null assertion check
```python
if hop_null_assertions[hop_num].get(pred.key) is True:
    return UNSAT("Null assertion clash: Key required to be null, but Bool predicate requires {parsed_bools}")
```

**Contradiction:** Same pattern as UNSAT-1/3 but for Bool operator on SESSION scope (aws:MultiFactorAuthPresent).

**Formal Justification:**
- `Null(key, true) ≡ key ∉ dom(context)`
- `Bool(key, {true/false}) ≡ key ∈ dom(context) ∧ value ∈ {true, false}`
- Contradiction by same logic

**Assumptions Valid:**
- Bool domain is {true, false}; multiple values = OR (disjunction)
- Session scope persists across standard actions

**Test Coverage:** `TestNullWithBool`, `TestBoolDisjunctionSoundness`

---

### UNSAT-6: Line 814 — Boolean Identity Contradiction
**Code Context:** Bool predicate intersects with existing boolean domain
```python
existing_domain = hop_session_bool_domains[hop_num].get(pred.key)
new_domain = existing_domain.intersection(parsed_bools) if existing_domain else parsed_bools
if not new_domain:
    return UNSAT("Boolean identity contradiction: Active {existing_domain} clashes with required {parsed_bools}")
```

**Contradiction:** The boolean domain (set of allowed values) becomes empty after intersecting with new requirement.

**Formal Justification:**
- Session bool domain persists across standard actions (no AssumeRole boundary)
- `Bool(key, D₁) ∧ Bool(key, D₂) ≡ key ∈ D₁ ∩ D₂`
- If `D₁ ∩ D₂ = ∅` → UNSAT

**Assumptions Valid:**
- Boolean values parsed correctly: "true"/"1" → True, "false"/"0" → False
- Multi-value disjunction semantics
- Session persistence across standard actions

**Test Coverage:** `TestBoolDisjunctionSoundness` (test_bool_conjunction_across_hops)

---

### UNSAT-7: Line 862 — Contradictory Null Assertions
**Code Context:** Multiple Null predicates on same key at same hop
```python
prev_null = hop_null_assertions[hop_num].get(pred.key)
if prev_null is not None and prev_null != null_truth:
    return UNSAT("Contradictory Null assertions: Cannot require both null (true) and non-null (false)")
```

**Contradiction:** Two `Null` predicates on the same key at the same hop assert opposite truth values (one requires null, one requires non-null).

**Formal Justification:**
- `Null(key, true) ≡ key ∉ dom(context)`
- `Null(key, false) ≡ key ∈ dom(context)`
- `Null(key, true) ∧ Null(key, false) ⊢ ⊥`

**Assumptions Valid:**
- Null values parsed correctly: "true"/"1" → True, "false"/"0" → False
- Exactly one value per Null predicate (validated earlier)

**Test Coverage:** `TestRemediationF3_1_NullValuesValidation`

---

### UNSAT-8: Line 887 — Null=true with Active Positive Constraints
**Code Context:** After setting Null=true, verify no positive constraints exist on same key
```python
has_active_pos = (key in principal_strings or key in session_strings or 
                  key in config_strings or key in request_strings or
                  key in session_bool_domains or (key == "aws:SourceIp" and hop in allowed_cidrs))
if has_active_pos:
    return UNSAT("Null assertion failed: Key required to be null, but active constraints require concrete value")
```

**Contradiction:** A `Null(key, true)` assertion conflicts with any existing positive constraint (IpAddress, StringEquals, Bool) on the same key at the same hop.

**Formal Justification:**
- Null=true requires key absence; any positive constraint requires key presence
- Check spans all scope stores and IP CIDR stores
- Commutative: order of Null vs positive doesn't matter

**Assumptions Valid:**
- All scope stores checked (PRINCIPAL, SESSION, CONFIG, REQUEST, session bools, IP CIDRs)
- Post-hop check (line 926) repeats this for produced context

**Test Coverage:** `TestNullCommutativity`, `TestRemediationF3_PredicateOrderInvariance`

---

### UNSAT-9: Line 938 — Post-Hop Null Commutativity Check
**Code Context:** After ingesting produced context, re-verify Null assertions
```python
for null_k, is_null in hop_null_assertions[hop_num].items():
    if is_null is True:
        has_pos = (check all stores including produced_state)
        if has_pos:
            return UNSAT("Null assertion failed: Key required to be null, but active constraints require concrete value")
```

**Contradiction:** A produced context modification (SET) on the same hop created a value for a key that has `Null(key, true)`.

**Formal Justification:**
- Preconditions checked before produced context ingestion
- Postconditions may violate preconditions → must re-check
- Ensures commutativity: `Null ∧ SET(key, val) ≡ ⊥` if `Null=true`

**Assumptions Valid:**
- Produced context only supports SET (CLEAR/RESET → UNKNOWN)
- Principal tags from produced context update principal store (if not AssumeRole)

**Test Coverage:** `TestRemediationF3_PredicateOrderInvariance`

---

### UNSAT-10: Line 1018 — Pivot IP Outside Allowed CIDRs
**Code Context:** PIVOT_TRANSITION validation — rebound IP must satisfy target hop's IpAddress
```python
satisfies_pivot = any(rebound_net.subnet_of(target_net) or target_net.subnet_of(rebound_net) 
                      for target_net in allowed_for_target)
if not satisfies_pivot:
    return UNSAT("Network pivot contradiction: Pivot IP {rebound_ip} outside allowed CIDRs {allowed_for_target}")
```

**Contradiction:** The concrete IP produced at the pivot source hop (`network_execution_origin`) is not within any of the allowed CIDRs at the target hop.

**Formal Justification:**
- `PIVOT_TRANSITION` binds `aws:SourceIp` at target hop to produced `network_execution_origin` at source hop
- Target hop's `IpAddress` constraints must be satisfied by this concrete IP
- `rebound_ip ∉ ⋃ allowed_CIDRs → UNSAT`

**Assumptions Valid:**
- Pivot transition only applies when `network_execution_origin` is produced
- Rebound IP parsed as CIDR (single IP treated as /32 or /128)
- Subnet-of check handles both directions (IP in CIDR or CIDR in IP)

**Test Coverage:** `TestPivotTransitionRebinding`, `TestPivotMonotonicity`

---

### UNSAT-11: Line 1041 — Pivot IP Inside Denied CIDR
**Code Context:** PIVOT_TRANSITION validation — rebound IP must not be in denied CIDRs
```python
for denied_net in hop_denied_cidrs.get(trans.to_hop, []):
    if rebound_net.subnet_of(denied_net):
        return UNSAT("Network pivot contradiction: Pivot IP {rebound_ip} inside denied CIDR {denied_net}")
```

**Contradiction:** The concrete rebound IP falls within a `NotIpAddress` (denied) CIDR at the target hop.

**Formal Justification:**
- Denied CIDRs constrain the concrete rebound origin exactly like allowed CIDRs
- Rebound IP is not a free variable — it's a concrete value
- `rebound_ip ∈ denied_CIDR → UNSAT` regardless of static origin or EQUAL linkage

**Assumptions Valid:**
- Version mismatch skipped (IPv4 vs IPv6)
- Check runs in ALL branches (O3 monotonic UNSAT requirement)

**Test Coverage:** `TestPivotMonotonicity` (test_pivot_rebound_inside_denied_cidr_is_unsat)

---

### UNSAT-12: Line 1065 — Identity Derivation Contradiction
**Code Context:** IDENTITY_DERIVATION transition — produced tag must be in required set
```python
produced_tag = prod_from.get(tag_var)
req_tags_target = hop_principal_strings.get(trans.to_hop, {}).get(tag_var)
if produced_tag and req_tags_target:
    if produced_tag not in req_tags_target:
        return UNSAT("Identity derivation contradiction: Derived tag '{produced_tag}' contradicts required {req_tags_target}")
```

**Contradiction:** An `IDENTITY_DERIVATION` transition carries a principal tag from source hop to target hop, but the produced tag value is not in the required set at the target hop.

**Formal Justification:**
- `IDENTITY_DERIVATION` binds principal tag at target to produced tag at source (across AssumeRole)
- Target hop's `StringEquals(aws:PrincipalTag/*, values)` must include the derived value
- `produced_tag ∉ required_tags → UNSAT`

**Assumptions Valid:**
- Only checks if both produced tag and required tags exist
- If no requirement at target, no contradiction (derived tag simply not constrained)
- Principal tags reset at AssumeRole boundary, then re-initialized from produced tags

**Test Coverage:** `TestRemediationF4_AssumeRoleTransitionLifecycle`

---

### UNSAT-13: Line 1148 — Linked Origin CIDR Disjointness
**Code Context:** Static origin or EQUAL-linked component — intersect CIDRs across hops
```python
surviving, _ = intersect_cidr_disjunctions(accumulated, next_allowed)
if not surviving:
    return UNSAT("Contradictory persistent context under linked origin: CIDRs on hop {first} disjoint from hop {next}")
```

**Contradiction:** Under static origin assumption or EQUAL SourceIp transitions, multiple hops share the same request-scope IP origin. Their `IpAddress` CIDRs must have a non-empty intersection.

**Formal Justification:**
- Static origin: `SourceIp(hop₁) = SourceIp(hop₂) = ... = SourceIp(hopₙ)`
- EQUAL transitions: `SourceIp(hopᵢ) = SourceIp(hopⱼ)` for linked pairs
- `IpAddress(hopᵢ, CIDRᵢ) ∧ IpAddress(hopⱼ, CIDRⱼ) ∧ (SourceIpᵢ = SourceIpⱼ) ≡ SourceIp ∈ CIDRᵢ ∩ CIDRⱼ`
- If intersection empty → UNSAT

**Assumptions Valid:**
- Static origin = single component containing all IP-constrained hops
- EQUAL transitions form union-find components
- Pivot rebounds excluded (concrete IP already validated)
- Mixed IP versions → UNKNOWN (handled earlier)

**Test Coverage:** `TestIpAddressCrossPredicateConjunction`, `TestEqualLinkageComponents`

---

### UNSAT-14: Line 1187 — Linked Origin Allowed Fully Denied
**Code Context:** Apply component's denied CIDRs to accumulated allowed CIDRs
```python
surviving_after_denial, _ = subtract_cidr_lists(accumulated, comp_denied)
if not surviving_after_denial:
    return UNSAT("Allowed CIDRs {accumulated} fully denied by {comp_denied} under linked origin")
```

**Contradiction:** After intersecting all allowed CIDRs in a linked component, the result is fully covered by the union of denied CIDRs in that component.

**Formal Justification:**
- Component allowed = `⋂_{h∈component} allowed_CIDRs(h)`
- Component denied = `⋃_{h∈component} denied_CIDRs(h)`
- `allowed \ denied = ∅ → UNSAT`

**Assumptions Valid:**
- Denied CIDRs from all hops in component apply to the shared origin
- Set difference computed via `subtract_cidr_lists`
- Mixed versions → UNKNOWN

**Test Coverage:** `TestNotIpAddressWithIpAddress`, `TestRemediationF1_NotIpAddressWitnessAndPartitionDenial`

---

### UNSAT-15: Line 1233 — Per-Hop Allowed Fully Denied
**Code Context:** Independent per-hop resolution (unlinked hops, non-pivot)
```python
surviving_after_denial, _ = subtract_cidr_lists(allowed_list, denied_list)
if not surviving_after_denial:
    return UNSAT("Allowed CIDRs {allowed_list} fully denied by {denied_list} on hop {h_num}")
```

**Contradiction:** For a hop not in a linked component and not a pivot rebound, its allowed CIDRs are fully covered by its denied CIDRs.

**Formal Justification:**
- Independent origin per hop (no static origin, no EQUAL linkage)
- `allowed \ denied = ∅ → UNSAT`

**Assumptions Valid:**
- Pivot rebounds excluded (validated in phase 4)
- Linked components excluded (validated in phase 5)
- Default universe not used here (only when allowed_list exists)

**Test Coverage:** `TestNotIpAddressWithIpAddress`, `TestRemediationF1_NotIpAddressWitnessAndPartitionDenial`

---

### UNSAT-16: Line 1260 — Entire Address Space Denied
**Code Context:** Only NotIpAddress constraints on a hop (no IpAddress)
```python
default_univ = ipaddress.ip_network("0.0.0.0/0" if def_ver == 4 else "::/0")
surviving_after_denial, _ = subtract_cidr_lists([default_univ], denied_list)
if not surviving_after_denial:
    return UNSAT("Entire address space denied by {denied_list} on hop {h_num}")
```

**Contradiction:** The union of denied CIDRs covers the entire IPv4 or IPv6 address space, leaving no possible IP value.

**Formal Justification:**
- No `IpAddress` constraint → allowed = universe (0.0.0.0/0 or ::/0)
- `universe \ denied = ∅ → UNSAT`
- This is the only case where default universe is used

**Assumptions Valid:**
- Denied CIDRs all same version (checked earlier)
- `subtract_cidr_lists` correctly handles complete coverage

**Test Coverage:** `TestRemediationF1_NotIpAddressWitnessAndPartitionDenial` (test_f1_multiple_denied_cover_allowed_range_unsat)

---

## Audit Conclusions

### All 16 UNSAT Returns Are Sound ✅
- Each returns `FeasibilityStatus.UNSAT` literal ✅
- Each provides `contradiction_rationale` with specific details ✅
- Each contradiction is structurally decidable within the Safe Fragment ✅
- No UNSAT returned for out-of-fragment or malformed inputs (those return UNKNOWN) ✅

### Formal Justifications Valid ✅
- Null vs positive: mutual exclusion of presence/absence
- Set intersection emptiness: CIDR, string values, boolean domains
- Pivot/Identity derivation: concrete value binding
- Linked origin: shared variable semantics
- Set difference: allowed \ denied = ∅

### No UNKNOWN Required Instead ✅
- All contradictions involve only Safe Fragment operators
- All operands are well-formed (validated earlier)
- No incomplete information or unsupported features in these paths

### Test Coverage Comprehensive ✅
- Unit tests for each operator combination
- Property-based tests for CIDR arithmetic, scope isolation, pivot transitions
- Semantic validation tests (CE1-CE6, FM1-FM10)
- Remediation tests for edge cases

---

## Cross-Reference

- **O1_CONSTRUCTIVE_WITNESS_AUDIT.md** — SAT witness construction audit
- **O1_UNKNOWN_CONSERVATIVENESS_AUDIT.md** — UNKNOWN return justification
- **O1_FORMAL_SOUNDNESS_PROOF.md** — Formal proof document (evidence)
- **check_rdce_return_inventory.py** — Machine-verified return inventory