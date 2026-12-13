# O1 Constructive Witness Audit

**Date:** 2026-11-02  
**Source:** `research/ccpf/rdce.py` (lines 1270–1378)  
**SAT Return:** 1 (line 1374 — terminal witness construction)  
**Classification:** SAT returns require `witness` keyword (non-empty dict) ✅

---

## SAT Witness Construction Overview

The single SAT return at line 1374 constructs a witness dictionary that maps context keys to satisfying values. The witness must satisfy all constraints that led to the SAT verdict.

### Witness Structure
```python
witness = {
    # IP addresses
    "aws:SourceIp": "<representative IP>",
    "hop_N_SourceIp": "<hop-specific IP>",
    
    # Principal tags
    "aws:PrincipalTag/Dept": "Engineering",
    "hop_N_aws:PrincipalTag/Dept": "Engineering",
    
    # Session strings
    "aws:SessionIssuer": "role/Attacker",
    "hop_N_aws:SessionIssuer": "role/Attacker",
    
    # Config strings
    "sts:ExternalId": "extid-12345",
    "hop_N_sts:ExternalId": "extid-12345",
    
    # Request strings
    "aws:UserAgent": "aws-cli/1.0",
    "hop_N_aws:UserAgent": "aws-cli/1.0",
    
    # Session bools
    "aws:MultiFactorAuthPresent": True,
    "hop_N_aws:MultiFactorAuthPresent": True,
}
```

---

## Witness Construction by Category

### 1. IP Address Witness (Lines 1273–1315)

#### Linked Origin (Static Origin or EQUAL Transitions)
```python
if linked_surviving:
    for h_num in input_data.hops:
        if h_num.hop in pivot_rebound_hops: continue
        if h_num.hop in linked_surviving and linked_surviving[h_num.hop]:
            chosen_ip = select_witness_ip(linked_surviving[h_num.hop][0])
        elif static_origin:
            chosen_ip = next((select_witness_ip(subnets[0]) for subnets in linked_surviving.values() if subnets), None)
        else: continue
        witness[f"hop_{h_num.hop}_SourceIp"] = chosen_ip
        if "aws:SourceIp" not in witness:
            witness["aws:SourceIp"] = chosen_ip
```

**Logic:**
- Static origin: all non-pivot hops share ONE origin IP (first component's first subnet)
- EQUAL transitions: each linked component gets its own witness IP
- Pivot hops excluded (handled separately)
- Hops without explicit IP constraints still get witness under static origin (historical behavior)

**Correctness:**
- `linked_surviving[hop]` contains the accumulated surviving CIDRs after all intersections and denials
- `select_witness_ip(subnet[0])` extracts a valid host IP from the first surviving subnet
- Witness IP is guaranteed to satisfy all CIDR constraints in the component

**Edge Cases:**
- Empty `linked_surviving` → skip (shouldn't happen if SAT)
- `static_origin` with no linked hops → falls through to per-hop logic

#### Per-Hop Independent Resolution (Lines 1299–1307)
```python
for hop_num, allowed_list in hop_allowed_cidrs.items():
    if f"hop_{hop_num}_SourceIp" in witness: continue
    if allowed_list:
        chosen_subnet = allowed_list[0]
        chosen_ip = select_witness_ip(chosen_subnet)
        witness[f"hop_{hop_num}_SourceIp"] = chosen_ip
        if "aws:SourceIp" not in witness:
            witness["aws:SourceIp"] = chosen_ip
```

**Logic:**
- For hops not in linked components and not pivot rebounds
- Each hop gets independent witness IP from its own allowed CIDRs
- First subnet in list used (deterministic selection)

**Correctness:**
- `hop_allowed_cidrs` contains surviving CIDRs after per-hop denial subtraction
- Non-empty list guaranteed (otherwise UNSAT would have been returned)
- Independent origin per hop (no static origin, no EQUAL linkage)

#### Pivot Rebound Witness (Lines 1309–1315)
```python
for p_hop in pivot_rebound_active:
    src_hop = pivot_rebound_from.get(p_hop, p_hop - 1)
    rebound_val = produced_state.get(src_hop, {}).get("network_execution_origin")
    if rebound_val:
        witness[f"hop_{p_hop}_SourceIp"] = rebound_val
```

**Logic:**
- Pivot transitions produce concrete `network_execution_origin` at source hop
- Target hop's SourceIp is bound to this concrete value
- Uses recorded `pivot_rebound_from` mapping (not assuming `p_hop - 1`)

**Correctness:**
- Rebound IP already validated against allowed/denied CIDRs in Phase 4 (UNSAT-10, UNSAT-11)
- Witness uses the exact produced value (not a subnet selection)

---

### 2. Principal Tags Witness (Lines 1317–1323)

```python
for hop_num, tags in hop_principal_strings.items():
    for tag_key, tag_vals in tags.items():
        if tag_vals:
            chosen_val = sorted(list(tag_vals))[0]
            witness[f"hop_{hop_num}_{tag_key}"] = chosen_val
            witness[tag_key] = chosen_val
```

**Logic:**
- `hop_principal_strings` accumulates required tag values per hop
- Principal tags persist across standard actions; reset at AssumeRole
- At AssumeRole boundary, produced tags from source become initial tags at target
- Deterministic selection: `sorted(list(tag_vals))[0]` (lexicographically first)

**Correctness:**
- Non-empty `tag_vals` guaranteed (empty would have caused UNSAT-4)
- Value satisfies all StringEquals constraints on that key at that hop
- Scope persistence correctly modeled (carry-over logic in lines 472-489)

**Scope Handling:**
- Standard action continuation: principal tags carried from previous hop
- AssumeRole: caller principal tags reset; target role tags from produced context
- PIVOT: same as standard action (principal tags carried)

---

### 3. Session Strings Witness (Lines 1325–1331)

```python
for hop_num, s_strings in hop_session_strings.items():
    for s_key, s_vals in s_strings.items():
        if s_vals:
            chosen_val = sorted(list(s_vals))[0]
            witness[f"hop_{hop_num}_{s_key}"] = chosen_val
            witness[s_key] = chosen_val
```

**Logic:**
- Session strings (e.g., `aws:SessionIssuer`, `aws:MultiFactorAuthPresent` as string)
- Persist across standard actions; reset at AssumeRole
- Deterministic selection: lexicographically first

**Correctness:**
- Non-empty guaranteed (UNSAT-4 would trigger otherwise)
- Scope reset at AssumeRole boundary (line 486: `hop_session_strings[hop_num] = {}`)

---

### 4. Config Strings Witness (Lines 1333–1339)

```python
for hop_num, c_strings in hop_config_strings.items():
    for c_key, c_vals in c_strings.items():
        if c_vals:
            chosen_val = sorted(list(c_vals))[0]
            witness[f"hop_{hop_num}_{c_key}"] = chosen_val
            witness[c_key] = chosen_val
```

**Logic:**
- Config scope (e.g., `sts:ExternalId`) is hop-local — fresh per hop
- No cross-hop persistence
- Deterministic selection

**Correctness:**
- Each hop independently constrained
- No carry-over between hops

---

### 5. Request Strings Witness (Lines 1341–1347)

```python
for hop_num, r_strings in hop_request_strings.items():
    for r_key, r_vals in r_strings.items():
        if r_vals:
            chosen_val = sorted(list(r_vals))[0]
            witness[f"hop_{hop_num}_{r_key}"] = chosen_val
            witness[r_key] = chosen_val
```

**Logic:**
- Request scope (e.g., `aws:UserAgent`) is hop-local — fresh per hop
- Similar to CONFIG but for request parameters
- Deterministic selection

**Correctness:**
- Per-hop independent constraints
- No cross-hop persistence

---

### 6. Session Booleans Witness (Lines 1349–1360)

```python
for hop_num, bool_domains in hop_session_bool_domains.items():
    for b_key, b_domain in bool_domains.items():
        if b_domain == {True}:
            b_val = True
        elif b_domain == {False}:
            b_val = False
        else:
            # Unconstrained / vacuous disjunction: default to False
            b_val = False
        witness[b_key] = b_val
        witness[f"hop_{hop_num}_{b_key}"] = b_val
```

**Logic:**
- Boolean domain after intersection of all Bool predicates
- `{True}` → witness True; `{False}` → witness False
- `{True, False}` (vacuous disjunction) → default False

**Correctness:**
- Domain never empty (UNSAT-6 would trigger)
- Vacuous disjunction `{True, False}` means "no constraint" — any value satisfies
- Defaulting to False is arbitrary but deterministic
- Session bools persist across standard actions; reset at AssumeRole

---

### 7. Null Assertions Enforcement (Lines 1362–1369)

```python
for hop_num, null_dict in hop_null_assertions.items():
    for n_key, must_be_null in null_dict.items():
        if must_be_null is True:
            witness.pop(n_key, None)
            witness.pop(f"hop_{hop_num}_{n_key}", None)
        else:
            # must_be_null is False → key must exist
            if n_key not in witness:
                witness[n_key] = "present"
```

**Logic:**
- `Null(key, true)` → remove key from witness (key must be absent)
- `Null(key, false)` → ensure key exists in witness (placeholder value "present")

**Correctness:**
- Null=true: key cannot appear in any scope store (verified at UNSAT-8, UNSAT-9)
- Null=false: key must be present; if not constrained elsewhere, add placeholder
- Placeholder "present" is not a real value but satisfies "key exists" requirement

---

## Witness Correctness Verification

### Property: Witness Satisfies All Constraints
For every SAT result, the witness must satisfy:
1. **IpAddress**: witness IP ∈ allowed CIDRs \ denied CIDRs
2. **NotIpAddress**: witness IP ∉ denied CIDRs
3. **StringEquals**: witness value ∈ required value set
4. **Bool**: witness value ∈ boolean domain
5. **Null**: key absent (true) or present (false)
6. **Transitions**: pivot/identity derivation values match

### Verification by Test
- `TestWitnessSatisfiesConstraints` — verifies IP witness in allowed CIDR
- `TestA2CidrSubsetCompatibility` — SAT with witness in intersection
- `TestA3PivotTransitionRebinding` — witness contains distinct IPs per hop
- `TestStringEqualsMultiValueDisjunction` — witness value in allowed set
- `TestBoolDisjunctionSoundness` — witness boolean in domain

### Edge Cases Handled
| Edge Case | Handling |
|-----------|----------|
| Static origin + no IP constraints | Historical behavior: assigns witness IP anyway |
| EQUAL-linked component with only NotIpAddress | Uses universe (0.0.0.0/0 or ::/0) as allowed base |
| Vacuous Bool disjunction {True, False} | Defaults to False (deterministic) |
| Null=false with no positive constraint | Adds placeholder "present" |
| Pivot without concrete rebound | Falls to free-variable per-hop resolution |
| Multiple hops sharing static origin | Single IP for all non-pivot hops |

---

## Determinism
- All selections use `sorted(list(...))[0]` or `subnets[0]` or `next(iter(...))`
- `select_witness_ip` uses deterministic subnet.hosts() iteration
- No randomness in witness construction
- Identical inputs → identical witness outputs ✅

---

## Cross-Reference
- **O1_UNSAT_RETURN_SITE_AUDIT.md** — UNSAT contradiction audit
- **O1_UNKNOWN_CONSERVATIVENESS_AUDIT.md** — UNKNOWN return justification
- **check_rdce_return_inventory.py** — Machine-verified SAT return count (1)
- **TestWitnessSatisfiesConstraints** — Property-based witness validation