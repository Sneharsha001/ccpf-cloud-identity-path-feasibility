# Produced State Semantics Final Review

**Date:** 2026-11-02  
**Source:** `research/ccpf/rdce.py` (lines 356-382, 456-498, 900-923, 995, 1059, 1313, 1450-1480)  
**Decision Record:** `docs/PRODUCED_STATE_MODIFICATION_SEMANTICS_DECISION_RECORD.md`

---

## Overview

The `ProducedStateModification` data class (line 47-53) represents a state variable mutation produced upon traversing a graph edge:

```python
@dataclass(frozen=True)
class ProducedStateModification:
    key: str
    operation: str             # Contract enum; RDCE currently implements SET only
    value: str
    attributes: Dict[str, Any] = field(default_factory=dict)
    description: Optional[str] = None
```

**Current Implementation Status:** Only `SET` operation is implemented. `CLEAR`, `RESET`, and any other operation return `UNKNOWN` (lines 361-382).

---

## Decision Record Summary (from PRODUCED_STATE_MODIFICATION_SEMANTICS_DECISION_RECORD.md)

> **Decision:** SET is the only implemented produced operation. CLEAR and RESET must not be silently interpreted as SET; until their scope/lifetime semantics are specified and implemented, fail closed with UNKNOWN.
>
> **Rationale:** 
> - SET: Clear semantics — "this key takes this value at this hop"
> - CLEAR: Ambiguous — does it clear for this hop only? For all subsequent hops? For the session?
> - RESET: Ambiguous — reset to what? Initial value? Absent? Parent scope?
> - Without normative specification, any interpretation risks unsoundness

---

## SET Operation Semantics (Implemented)

### Production Ingestion (lines 900-923)
```python
for prod in hop.produced_context:
    key = prod.key
    val = prod.value
    produced_state[hop_num][key] = val  # Write-once per key per hop
    if prod.attributes:
        produced_attrs[hop_num][key] = prod.attributes

    # If this hop is not AssumeRole, produced principal tags update current hop
    if hop.edge_type != "sts:AssumeRole":
        if key.startswith("aws:PrincipalTag/") and isinstance(val, str):
            hop_principal_strings[hop_num][key] = {val}
```

### Usage of Produced State

| Usage | Location | Purpose |
|-------|----------|---------|
| Principal tag re-init at AssumeRole | Lines 492-494 | Caller tags reset; target role tags from produced become initial |
| PIVOT_TRANSITION rebound IP | Line 995 | `network_execution_origin` binds target's SourceIp |
| IDENTITY_DERIVATION | Line 1059 | Principal tag derived from source hop's produced value |
| Witness construction | Line 1313 | Pivot rebound witness uses recorded source hop |

### SET Semantics Verification

1. **Write-once per key per hop:** No overwrite logic in current code. If same key produced twice in same hop, second write wins (dict assignment). This is acceptable as duplicate production is a modeling error.

2. **Principal tags only on non-AssumeRole edges (line 921-923):**
   - Standard action: produced principal tag updates current hop's principal store
   - AssumeRole: produced principal tag does NOT update current hop (reset happens at boundary)
   - At AssumeRole boundary (lines 492-494): target hop's principal store INITIALIZED from previous hop's produced tags
   - **Correct:** Matches O2 Lemma 3 (AssumeRole resets principal, re-init from produced)

3. **PIVOT rebound:** Requires `network_execution_origin` produced at source hop (line 995). If not produced → free variable (SAT).

4. **IDENTITY_DERIVATION:** Requires produced value for the variable at source hop (line 1059). If not produced → UNKNOWN (missing metadata).

---

## CLEAR Operation (Not Implemented → UNKNOWN)

### Why UNKNOWN?

| Question | Issue |
|----------|-------|
| Clear for this hop only? | Would affect current hop's constraints — but produced context is POSTCONDITION (after preconditions checked) |
| Clear for subsequent hops? | Would require propagating "absence" forward — conflicts with scope carry logic |
| Clear for session? | Session scope has its own reset semantics at AssumeRole |
| Clear for principal? | Principal scope has reset at AssumeRole + re-init from produced |

### Possible Interpretations (All Ambiguous)

1. **CLEAR = delete key from current hop's store only** — But produced context is postconditions; preconditions already checked. Deleting after check is meaningless.

2. **CLEAR = propagate "key absent" to next hop** — Would require new carry semantics (like Null=true but for produced state).

3. **CLEAR = reset to "unconstrained"** — Same as not producing the key at all.

**Decision:** Without normative spec, return UNKNOWN. Do not guess.

---

## RESET Operation (Not Implemented → UNKNOWN)

### Why UNKNOWN?

| Question | Issue |
|----------|-------|
| Reset to what? | Initial value? Absent? Parent scope value? |
| Scope of reset? | This hop only? All subsequent hops? Session? |
| Interaction with carry? | Does reset happen before or after carry from previous hop? |

### Possible Interpretations

1. **RESET = restore to value from previous hop (before this hop's production)** — But we don't store "before" snapshots.

2. **RESET = restore to session/principal initial value** — Requires tracking initial values separately.

3. **RESET = clear produced state for this key** — Same as CLEAR ambiguity.

**Decision:** Without normative spec, return UNKNOWN.

---

## Other Operations (Not Implemented → UNKNOWN)

The validation at lines 361-382 rejects any operation ≠ "SET":
```python
if operation != "SET":
    return UNKNOWN("UNSUPPORTED_PRODUCED_OPERATION: {operation}; RDCE currently supports SET only")
```

This includes `DELETE`, `UPDATE`, `APPEND`, or any custom operation.

---

## Sidecar Loading (lines 1450-1480)

```python
for pc in spec.get("produced_context", []):
    produced_mods.append(ProducedStateModification(
        key=pc.get("key", ""),
        operation=pc.get("operation", "SET"),  # Defaults to SET
        value=pc.get("value", ""),
        attributes={k: v for k, v in pc.items() if k not in ("key", "operation", "value")},
        description=pc.get("description"),
    ))
```

- Sidecar JSON defaults to `"operation": "SET"` if not specified
- Non-SET operations in sidecar → UNKNOWN at evaluation time (lines 361-382)
- Attributes preserved but not used in current logic

---

## Scope Boundary Interactions

### Standard Action (STD/PIVOT boundary)
```
Hop h:                    Hop h+1:
  produced_state[h]   →   carry → hop_principal_strings[h+1] (if SET tag)
  produced_state[h]   →   carry → hop_session_strings[h+1] (if SET session)
  produced_state[h]   →   NO carry for config/request
```

### AssumeRole Boundary (AR/IDD)
```
Hop h (AssumeRole):       Hop h+1 (target):
  produced_state[h]   →   RESET session/principal/config/request
                          RE-INIT principal from produced_state[h]["aws:PrincipalTag/*"]
                          NO carry for session/config/request
```

### PIVOT Boundary
- Same as STD for scope carry
- ADDITIONAL: `network_execution_origin` from produced_state binds target's SourceIp

---

## Witness Construction from Produced State

### Pivot Rebound Witness (lines 1309-1315)
```python
for p_hop in pivot_rebound_active:
    src_hop = pivot_rebound_from.get(p_hop, p_hop - 1)
    rebound_val = produced_state.get(src_hop, {}).get("network_execution_origin")
    if rebound_val:
        witness[f"hop_{p_hop}_SourceIp"] = rebound_val
```
- Uses recorded `pivot_rebound_from` mapping (not assuming `p_hop - 1`)
- Exact produced value used (not subnet selection)

### Principal Tag Witness (lines 1317-1323)
```python
for hop_num, tags in hop_principal_strings.items():
    for tag_key, tag_vals in tags.items():
        if tag_vals:
            chosen_val = sorted(list(tag_vals))[0]
            witness[f"hop_{hop_num}_{tag_key}"] = chosen_val
            witness[tag_key] = chosen_val
```
- Principal tags from produced_state flow into `hop_principal_strings` via carry/reinit
- Witness shows final resolved value

---

## Conservativeness: No Silent Semantics

| Operation | Behavior | Soundness |
|-----------|----------|-----------|
| SET | Implemented with clear semantics | ✅ Sound |
| CLEAR | UNKNOWN (rejected) | ✅ Conservative |
| RESET | UNKNOWN (rejected) | ✅ Conservative |
| DELETE/other | UNKNOWN (rejected) | ✅ Conservative |
| Missing produced value for PIVOT | Free variable (SAT) | ✅ Not contradiction |
| Missing produced value for IDENTITY | UNKNOWN (missing metadata) | ✅ Conservative |
| Produced principal tag on AssumeRole edge | NOT carried to current hop (correct) | ✅ Matches O2 Lemma 3 |

---

## Open Questions (Require Normative Specification)

1. **CLEAR semantics:** Should CLEAR remove a key from current hop's store? From subsequent hops? From session?

2. **RESET semantics:** Reset to what initial state? How does it interact with scope carry?

3. **Multiple SETs same key same hop:** Currently last write wins. Should this be an error?

4. **Produced state for CONFIG/REQUEST scopes:** Currently only principal tags are carried from produced_state. Should produced config/request values exist?

5. **Attributes usage:** `produced_attrs` stored but never used. What do they mean?

6. **Temporal semantics:** Does produced state have lifetime? Expiry? Revocation?

---

## Validation Evidence

### Property Tests
- `TestA8RobustnessAndExceptionTrapping::test_unsupported_produced_operation_returns_unknown` — CLEAR, RESET, DELETE all return UNKNOWN
- `TestA8RobustnessAndExceptionTrapping::test_empty_produced_context_key_returns_unknown`
- `TestA8RobustnessAndExceptionTrapping::test_non_string_produced_value_returns_unknown`

### Semantic Validation
- `TestRemediationF4_AssumeRoleTransitionLifecycle` — Principal tags reset at AssumeRole, re-init from produced
- `TestStageCFM5_ScopeResetsOnlyExplicit` — Principal tags persist without AssumeRole

### O2 Validator
- 69,560 instances | 0 mismatches — Scope carry/reset logic matches formal model

---

## Conclusion

**Produced State Semantics: CONSERVATIVELY CORRECT**

✅ **SET** — Implemented with clear, documented semantics matching O2 formal model  
✅ **CLEAR/RESET/other** — Rejected with UNKNOWN (no silent interpretation)  
✅ **Scope boundaries** — Correctly implemented per O2 Lemmas 1-3  
✅ **PIVOT/IDENTITY transitions** — Correctly require produced values  
✅ **Missing produced values** — UNKNOWN for IDENTITY, free-variable for PIVOT (intentional)  
✅ **No silent semantics** — Every unsupported operation explicitly returns UNKNOWN  

**Status:** No implementation changes needed. Awaiting normative specification for CLEAR/RESET before implementing.

---

## Cross-Reference

- **PRODUCED_STATE_MODIFICATION_SEMANTICS_DECISION_RECORD.md** — Original decision record
- **O2_SOURCEIP_STATICORIGIN_PIVOT_VALIDATION.md** — Scope reset validation including produced state
- **O1_UNSAT_RETURN_SITE_AUDIT.md** — UNSAT-12 (IDENTITY_DERIVATION) uses produced state
- **O3_CLAIM3_I2_SEMANTIC_STORE_MONOTONICITY.md** — Produced state monotonicity (write-once)