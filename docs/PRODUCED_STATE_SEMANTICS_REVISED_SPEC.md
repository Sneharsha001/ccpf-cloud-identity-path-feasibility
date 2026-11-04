# ProducedStateModification — Revised Formal Semantics Specification

**Date:** 2026-11-02  
**Status:** REVISED SPECIFICATION — AWAITING FINAL APPROVAL  
**Based on:** Researcher Decision Table + Conflict Resolution (2026-11-02)  
**Normative Authority:** This document, once approved, amends `CCPF_EVALUATOR_CONTRACT.md` §2.1, §3, §4.  

---

## Summary of Decisions

| # | Decision Point | Status |
|---|----------------|--------|
| 1 | SET semantics | ✅ APPROVED |
| 2 | CLEAR = ABSENT marker | ✅ APPROVED |
| 3 | CLEAR + Null interaction | ✅ APPROVED |
| 4 | RESET = generation boundary | ✅ RESOLVED (historical constraints preserved) |
| 5 | RESET target: KEY vs SCOPE | ✅ RESOLVED (explicit registry coverage) |
| 6 | RESET initializer mandatory | ✅ APPROVED |
| 7 | Explicit `scope` field required | ✅ APPROVED |
| 8 | Key restrictions per scope | ✅ RESOLVED (two-tier registry, corrected scopes) |
| 9 | ABSENT vs UNCONSTRAINED | ✅ RESOLVED (three states distinct, Null semantics fixed) |
| 10 | Post-transition evaluation order | ✅ APPROVED |
| 11 | RESET initializer sources | ✅ RESOLVED (closed enum, CONFIG RESET removed) |
| 12 | Built-in boundaries vs explicit RESET | ✅ RESOLVED (contract boundaries preserved) |
| 13 | Duplicate write conflict | ✅ RESOLVED (idempotent SET, no SET+RESET exception) |
| 14 | CLEAR/RESET carry behavior | ✅ RESOLVED (strict O2 lifecycle per key) |
| 15 | RESET blocks EQUAL/static-origin | ✅ RESOLVED (scenario assumptions respected) |
| 16 | CONFIG RESET = UNKNOWN | ✅ APPROVED |
| 17 | Witness construction | ✅ RESOLVED (structured schema, ABSENT explicit, pre+post) |

---

## 1. Schema Changes (Decisions 1, 7)

### 1.1 Modified Data Class

```python
@dataclass(frozen=True)
class ProducedStateModification:
    key: str
    operation: Literal["SET", "CLEAR", "RESET"]
    scope: ContextScope                    # MANDATORY — no default
    value: str = ""                        # SET: required; CLEAR: ignored; RESET: ignored
    attributes: Dict[str, Any] = field(default_factory=dict)
    # For RESET only:
    #   attributes["initializer"]: InitializerSource (typed enum, REQUIRED)
    #   attributes["target"]: TargetType   # "KEY" or "SCOPE" (REQUIRED for RESET)
    description: Optional[str] = None
```

### 1.2 New Typed Enums

```python
class InitializerSource(str, Enum):
    NEW_SESSION_ATTRIBUTES = "new_session_attributes"          # SESSION on AssumeRole
    TARGET_ROLE_ATTRIBUTES = "target_role_attributes"          # PRINCIPAL on AssumeRole/IDENTITY_DERIVATION
    NETWORK_EXECUTION_ORIGIN = "network_execution_origin"      # REQUEST on PIVOT_TRANSITION

class TargetType(str, Enum):
    KEY = "KEY"          # Single key reset
    SCOPE = "SCOPE"      # Entire scope reset
```

### 1.3 Validation Rules (Schema Level)

| Rule | Violation → |
|------|-------------|
| Missing `scope` field | `UNKNOWN` |
| Invalid `scope` value (not in `ContextScope`) | `UNKNOWN` |
| `operation` not in {"SET", "CLEAR", "RESET"} | `UNKNOWN` |
| `RESET` missing `attributes.initializer` (not in `InitializerSource`) | `UNKNOWN` |
| `RESET` missing `attributes.target` (not in `TargetType`) | `UNKNOWN` |
| `CLEAR`/`RESET` with non-empty `value` | `UNKNOWN` (value ignored) |
| `SET` with empty `value` | `UNKNOWN` |

---

## 2. Two-Tier Operator Registry (Decision 8 — RESOLVED)

### 2.1 Tier 1: AWS-Recognized Operators (Informational)

All operators AWS IAM supports for each condition key. Not normative for RDCE.

### 2.2 Tier 2: RDCE-Implemented Safe Fragment (Normative)

Only these `(scope, key, operator)` combinations may produce SAT/UNSAT. All others → UNKNOWN.

| Scope | Key | Operators (Safe Fragment) |
|-------|-----|---------------------------|
| REQUEST | `aws:SourceIp` | `IpAddress`, `NotIpAddress` |
| REQUEST | `aws:RequestTag/*` | `StringEquals`, `Null` |
| SESSION | `aws:MultiFactorAuthPresent` | `Bool` |
| SESSION | `aws:SessionIssuer` | `StringEquals` |
| PRINCIPAL | `aws:PrincipalTag/*` | `StringEquals`, `Null` |
| PRINCIPAL | `aws:PrincipalArn` | `StringEquals` |
| CONFIG | `sts:ExternalId` | `StringEquals` |

**All other `(scope, key, operator)` combinations → UNKNOWN.**

### 2.2.1 Scope Corrections

| Key Pattern | Correct Scope | Previous Error |
|-------------|---------------|----------------|
| `aws:RequestTag/*` | `REQUEST` | Was incorrectly mapped to `SESSION` |
| `aws:PrincipalTag/*` | `PRINCIPAL` | Correct |
| `aws:SessionIssuer` | `SESSION` | Correct |
| `aws:MultiFactorAuthPresent` | `SESSION` | Correct |
| `aws:SourceIp` | `REQUEST` | Correct |
| `aws:UserAgent` | `REQUEST` | Tier 1 only (not in Safe Fragment) |
| `aws:CurrentTime` | `REQUEST` | Tier 1 only (date operators not in Safe Fragment) |
| `sts:ExternalId` | `CONFIG` | Correct |

### 2.3 Registry Validation Rules

| Violation | Result |
|-----------|--------|
| `(scope, key)` not in Tier 2 registry | `UNKNOWN` |
| `operator` not in Tier 2 `valid_operators` for that `(scope, key)` | `UNKNOWN` |
| `value` fails `value_parser` | `UNKNOWN` |
| Cross-scope write (e.g., `SET(PRINCIPAL, aws:SourceIp, ...)`) | `UNKNOWN` |
| `ContextScope.UNKNOWN` in input | `UNKNOWN` (immediate) |

### 2.4 Empty SET String Values

**Rule:** `SET(scope, key, "")` → `UNKNOWN` (empty value invalid for all Safe Fragment operators)

### 2.5 Unsupported Keys and Operators (Final Researcher Decisions)

| Key / Operator | Status | Result |
|----------------|--------|--------|
| `StringEquals` with empty string `[""]` | Unsupported → UNKNOWN | Tier 2: empty value not in Safe Fragment |
| `aws:UserAgent` `StringEquals` | Tier 1 only (AWS-recognized) | Tier 2: returns UNKNOWN |
| `aws:CurrentTime` `DateGreaterThan`/`DateLessThan` | Unsupported → UNKNOWN | Date arithmetic not in Safe Fragment |
| `aws:SessionDuration` | Outside registry → UNKNOWN | Not in Tier 2 registry |

**Rule:** Any key/operator combination not in Tier 2 registry → `UNKNOWN`.

**Rule:** Any key/operator combination not in Tier 2 registry → `UNKNOWN`.

### 2.6 REQUEST StringEquals Extension Classification

The inclusion of `REQUEST` + `aws:RequestTag/*` + `StringEquals` in the Tier 2 Safe Fragment is an **intentional Safe Fragment extension (Option A)**.

**Classification:** **Intentional Safe Fragment Extension (Option A)**

**Rationale:**
- `aws:RequestTag/*` is a well-defined AWS condition key with clear semantics
- `StringEquals` on request tags is a common and well-understood pattern in AWS IAM policies
- The extension is narrow and specific (only `StringEquals` on request tags, no wildcards)
- It enables meaningful constraint checking on request tags passed during role assumption

**Contract Impact:**
- Requires a normative contract amendment to `CCPF_EVALUATOR_CONTRACT.md` §3.1.3
- Requires new O1/O2 regression validation for this operator combination
- Does not affect other Tier 2 combinations

**If not approved as extension (Option B):** `REQUEST` + `aws:RequestTag/*` + `StringEquals` would be Tier 1 only → `UNKNOWN` in RDCE.

---

### 3.1 Formal Definition

`SET(scope, key, value)` binds exactly one key in exactly one declared scope to the supplied typed value **for the outgoing state** (successor hops only).

### 3.2 Evaluation Order (Decision 10 — APPROVED)

For hop `i`:
1. **Incoming state** `Σ_{i-1}` transformed by transition into hop `i` → `Σ_i^in`
2. Evaluate `RequiredContext(e_i)` against `Σ_i^in`
3. If feasible, **apply produced modifications atomically** → outgoing state `Σ_i`
4. `Σ_i` consumed only by later hops (`i+1...`)

**SET on hop `i` does NOT affect hop `i`'s own requirements.**

### 3.3 Scope/Key Validation

Every `SET(scope, key, value)` is validated against Tier 2 registry.

| Violation | Result |
|-----------|--------|
| `(scope, key)` not in Tier 2 registry | `UNKNOWN` |
| `operator` not in Tier 2 `valid_operators` for that `(scope, key)` | `UNKNOWN` |
| `value` fails `value_parser` | `UNKNOWN` |
| Cross-scope write | `UNKNOWN` |

---

## 4. CLEAR Semantics (Decisions 2, 3 — APPROVED)

### 4.1 Formal Definition

`CLEAR(scope, key)` marks **exactly one key** as **ABSENT** in the outgoing state. Creates explicit `ABSENT` state distinct from `PRESENT` and `UNCONSTRAINED`.

### 4.1.1 Key-Local Only

- Affects exactly one `(scope, key)` pair
- No scope-wide clear
- Does not affect unrelated keys

### 4.2 Null Interaction (Decision 3 — APPROVED)

| Predicate | ABSENT Key Result | Rationale |
|-----------|-------------------|-----------|
| `Null(key, ["true"])` | **SAT** | Key correctly absent |
| `Null(key, ["false"])` | **UNSAT** | Key must be present |
| `StringEquals(key, [...])` | **UNKNOWN** | Absent key outside Safe Fragment |
| `IpAddress(key, [...])` | **UNKNOWN** | Absent key outside Safe Fragment |
| `Bool(key, [...])` | **UNKNOWN** | Absent key outside Safe Fragment |

### 4.3 Three-State Model (Decision 9 — RESOLVED)

| State | Created By | Meaning |
|-------|------------|---------|
| `PRESENT(value)` | `SET` or predicate requirement | Key has concrete value |
| `ABSENT` | `CLEAR` | Key explicitly absent |
| `UNCONSTRAINED` | No predicate, no `CLEAR`, no `SET` | Key never mentioned (free variable) |

### 4.4 Null Semantics (Decision 9 — RESOLVED)

| State | `Null(["true"])` | `Null(["false"])` |
|-------|------------------|-------------------|
| `PRESENT(value)` | UNSAT | SAT iff value="false" |
| `ABSENT` (explicitly CLEARed) | **SAT** | **UNSAT** |
| `UNCONSTRAINED` (never mentioned) | **UNKNOWN** | **UNKNOWN** |

**Never return UNSAT merely because a key was not mentioned.** `UNCONSTRAINED` is incomplete information, not contradiction.

### 4.5 Other Operators on ABSENT/UNCONSTRAINED

| Operator | ABSENT | UNCONSTRAINED |
|----------|--------|---------------|
| `StringEquals` | UNKNOWN | UNKNOWN |
| `IpAddress` | UNKNOWN | UNKNOWN |
| `Bool` | UNKNOWN | UNKNOWN |

### 4.6 Carry Behavior (Decision 14 — RESOLVED)

- **Standard actions (STD/PIVOT):** ABSENT carries like any other value
- **AssumeRole:** SESSION/PRINCIPAL RESET (new generation) → ABSENT cleared
- **IDENTITY_DERIVATION:** Carries normally (no scope reset)
- **PIVOT_TRANSITION:** ABSENT carries (unless PIVOT rebinds SourceIp)
- **CONFIG:** Never carries (hop-local)

### 4.7 Idempotence (Decision 13 — RESOLVED)

- Multiple `CLEAR(scope, key)` same hop → **idempotent** (no-op after first)
- `CLEAR` + `SET` same `(scope, key)` same hop → **UNKNOWN** (conflicting intent)
- `CLEAR` + `RESET` same `(scope, key)` same hop → **UNKNOWN** (conflicting intent)
- `CLEAR` on key not in incoming state → **no-op (idempotent)**

---

## 5. RESET Semantics (Decisions 4, 5, 6, 11, 12, 15 — RESOLVED)

### 5.1 Formal Definition

`RESET(scope, target, initializer)` starts a **new generation** of a declared scope or single key. Creates a **generation boundary** that:
- Prevents EQUAL/static-origin linkage across the boundary
- Requires explicit `initializer` source
- Must specify `target` (KEY or SCOPE)

### 5.1.1 Target Specification (Decision 5 — RESOLVED)

| Target | Effect | Registry Coverage |
|--------|--------|-------------------|
| `SCOPE` | Resets all **registered keys** in the scope to a new generation | Must list exactly which Tier 2 registry keys are affected |
| `KEY` | Resets exactly one key to a new generation (other registered keys carry) | Single key |

**Unregistered keys are never implicitly affected.** The Tier 2 registry defines the universe of keys for SCOPE reset.

### 5.2 Initializer Requirement (Decisions 6, 11 — RESOLVED)

**Every RESET must specify `attributes.initializer` from the closed enum `InitializerSource`.**

| InitializerSource | Valid Scope(s) | Valid Target | Description |
|-------------------|----------------|--------------|-------------|
| `NEW_SESSION_ATTRIBUTES` | SESSION | SCOPE | STS mints new session |
| `TARGET_ROLE_ATTRIBUTES` | PRINCIPAL | SCOPE, KEY | Role's attached tags |
| `NETWORK_EXECUTION_ORIGIN` | REQUEST | KEY=aws:SourceIp | Pivot host IP |

**Missing/invalid/unsupported initializer → UNKNOWN.**

### 5.3 CONFIG RESET Removed (Decision 16 — APPROVED, Decision 11 — RESOLVED)

- `CALLER_SUPPLIED_PARAMETER` **removed** from InitializerSource enum
- `RESET(CONFIG, ...)` → `UNKNOWN` (CONFIG is hop-local, no generations)
- Caller-supplied parameters modeled as hop-local `SET(CONFIG, key, value)`

### 5.4 Generation Boundary Semantics (Decisions 4, 15 — RESOLVED)

#### Core Properties

1. **Historical constraints preserved:** A RESET creates a new variable generation; it **must never erase an earlier contradiction or retroactively make an UNSAT prefix SAT**.

2. **Cross-generation linkage blocked:** EQUAL, PIVOT_TRANSITION, and static-origin constraints **cannot link pre-reset and post-reset values** across the boundary. Different generations = different variables.

3. **Scenario assumptions respected:** A generic RESET must **not silently override an explicit scenario-level `static_origin_assumption`**. Only an expressly modeled and permitted transition (PIVOT_TRANSITION with `NETWORK_EXECUTION_ORIGIN`) may break that assumption.

#### Formal Model

```
Pre-reset generation:   Gen_k   (variables: Σ_k)
RESET boundary:         Gen_k → Gen_{k+1}
Post-reset generation:  Gen_{k+1} (variables: Σ_{k+1})
```

- `EQUAL(Gen_k, Gen_{k+1})` → `UNKNOWN` (different generations)
- `static_origin_assumption` applies within a single generation only
- `PIVOT_TRANSITION` with `NETWORK_EXECUTION_ORIGIN` is the **only** permitted mechanism to rebind REQUEST SourceIp across a generation boundary

### 5.2 Built-in Boundaries vs Explicit RESET (Decision 12 — RESOLVED)

#### Preserved Contract Boundaries

| Edge Type | Intrinsic Boundaries Created | Initialization Source |
|-----------|------------------------------|----------------------|
| `sts:AssumeRole` | SESSION (SCOPE), PRINCIPAL (SCOPE) | SET from produced tags |
| `PIVOT_TRANSITION` | REQUEST (KEY=aws:SourceIp) | SET from `network_execution_origin` |

#### Interaction Rules

| Scenario | Result |
|----------|--------|
| Explicit `RESET(SESSION, SCOPE, ...)` on `sts:AssumeRole` hop | `UNKNOWN` (duplicate boundary) |
| Explicit `RESET(PRINCIPAL, SCOPE, ...)` on `sts:AssumeRole` hop | `UNKNOWN` (duplicate boundary) |
| Explicit `RESET(REQUEST, KEY=aws:SourceIp, ...)` on `PIVOT_TRANSITION` hop | `UNKNOWN` (duplicate boundary) |
| Explicit `RESET` on standard action (no built-in boundary) | Valid (custom reset event) |
| Explicit `RESET` without initializer | `UNKNOWN` |

#### IDENTITY_DERIVATION (No Scope Boundary)

- Does **NOT** create a scope boundary
- Transfers specific produced value from caller to target principal scope
- Requires produced value at source hop (else `UNKNOWN`)

### 5.3 RESET Lifetime

A RESET generation persists until:
1. Another RESET on the same scope/target, OR
2. A built-in scope boundary (AssumeRole for SESSION/PRINCIPAL, PIVOT for REQUEST)

### 5.3 Pre-reset Constraints Severed

- Pre-reset constraints remain binding on pre-reset history
- Post-reset constraints apply only to post-reset generation
- **An UNSAT prefix cannot become SAT by appending a RESET** — the contradiction in the earlier generation remains

### 5.3 Duplicate Write Rules (Decision 13 — RESOLVED)

| Scenario | Result |
|----------|--------|
| Multiple `SET` same `(scope, key)` same hop, identical values | **Idempotent** (OK) |
| Multiple `SET` same `(scope, key)` same hop, different values | `UNKNOWN` |
| `SET` + `CLEAR` same `(scope, key)` same hop | `UNKNOWN` |
| `SET` + `RESET` same `(scope, key)` same hop | `UNKNOWN` (no exception) |
| Multiple `CLEAR` same `(scope, key)` same hop | Idempotent (no-op) |
| Multiple `RESET` same `(scope, key)` same hop | `UNKNOWN` |

**Atomicity:** All produced modifications for a hop are validated **before** any are applied. Conflicting modifications → `UNKNOWN`. No partially applied store.

---

## 6. Three-State Model and Null Semantics (Decisions 9 — RESOLVED)

### 6.1 Three Distinct States

| State | Created By | Meaning |
|-------|------------|---------|
| `PRESENT(value)` | `SET` or predicate requirement | Key has concrete value |
| `ABSENT` | `CLEAR` | Key explicitly absent |
| `UNCONSTRAINED` | No predicate, no `CLEAR`, no `SET` | Key never mentioned (free variable) |

### 6.2 Null Semantics (Resolved)

| State | `Null(["true"])` | `Null(["false"])` |
|-------|------------------|-------------------|
| `PRESENT(value)` | UNSAT | SAT iff value="false" |
| `ABSENT` (explicitly CLEARed) | **SAT** | **UNSAT** |
| `UNCONSTRAINED` (never mentioned) | **UNKNOWN** | **UNKNOWN** |

**Never return UNSAT merely because a key was not mentioned.** `UNCONSTRAINED` is incomplete information, not contradiction.

### 6.3 Other Operators on ABSENT/UNCONSTRAINED

| Operator | ABSENT | UNCONSTRAINED |
|----------|--------|---------------|
| `StringEquals` | UNKNOWN | UNKNOWN |
| `IpAddress` | UNKNOWN | UNKNOWN |
| `Bool` | UNKNOWN | UNKNOWN |

### 6.4 Key Distinctions

- **UNCONSTRAINED ≠ ABSENT**: UNCONSTRAINED = "never mentioned"; ABSENT = "explicitly cleared"
- **Null behavior differs**: 
  - `Null(true)` on UNCONSTRAINED → UNKNOWN (external reality unknown)
  - `Null(true)` on ABSENT → SAT (explicitly absent)
  - `Null(false)` on UNCONSTRAINED → UNKNOWN (external reality unknown)
  - `Null(false)` on ABSENT → UNSAT (explicitly absent)
- **No automatic collapse**: UNCONSTRAINED never automatically becomes ABSENT

---

## 7. Scope Carry and Lifecycle (Decision 14 — RESOLVED)

### 7.1 Per-Key REQUEST Lifecycle (Decision 4 — RESOLVED)

| REQUEST Key | Default (no assumption) | StaticOrigin | PIVOT_TRANSITION |
|-------------|------------------------|--------------|------------------|
| `aws:SourceIp` | Fresh per hop | Carried (same IP) | RESET + rebind via `NETWORK_EXECUTION_ORIGIN` |
| `aws:RequestTag/*` | Fresh per hop | Carried | Carried (not rebound) |
| `aws:UserAgent` | Fresh per hop | Carried | Carried |
| `aws:CurrentTime` | Fresh per hop | N/A | N/A |

### 7.1.1 CLEAR Carry per Key and Transition

| Key | STD/PIVOT | AssumeRole | IDENTITY_DERIVATION | PIVOT_TRANSITION |
|-----|-----------|------------|---------------------|------------------|
| `aws:SourceIp` | StaticOrigin: carried; else fresh | Fresh | Carried | RESET + rebind (generated origin) |
| `aws:RequestTag/*` | StaticOrigin: carried; else fresh | Fresh | Carried | StaticOrigin: carried; else fresh |
| Other REQUEST keys | StaticOrigin: carried; else fresh | Fresh | Carried | StaticOrigin: carried; else fresh |

### 7.2 Full Lifecycle Table

| Scope | Standard Action (STD/PIVOT) | AssumeRole | IDENTITY_DERIVATION | PIVOT_TRANSITION |
|-------|----------------------------|------------|---------------------|------------------|
| REQUEST | StaticOrigin: carried; else fresh | Fresh | Carried | RESET (SourceIp) + rebind |
| SESSION | Carried (including ABSENT) | RESET (new gen) | Carried | Carried |
| PRINCIPAL | Carried (including ABSENT) | RESET (new gen) + re-init from produced | Carried + specific transfer | Carried |
| CONFIG | Fresh per hop (never carries) | Fresh per hop | Fresh per hop | Fresh per hop |

### 7.2 IDENTITY_DERIVATION Transfer (Decision 3 — RESOLVED)

- Does **NOT** create a scope boundary
- Transfers specific produced value from caller to target principal scope
- Requires produced value at source hop (else `UNKNOWN`)
- Transfer: `Σ_{h+1}[V] := Produced(h)[V]` for variable `V`

---

## 7. Evaluation Algorithm (Decisions 1, 10 — UPDATED)

```python
def evaluate_hop(i, Σ_in, hop, transitions, caller_config_inputs: dict[int, HopCallerInputs]):
    # 1. Establish incoming state from previous hop
    Σ_in = apply_transition(Σ_in, transitions, i)
    
    # 2. Load actual caller-supplied CONFIG parameters for this hop
    hop_caller_config = caller_config_inputs.get(i, HopCallerInputs(hop=i, inputs={}))
    
    # 3. Apply the incoming transition (AssumeRole, PIVOT, etc.)
    Σ_in = apply_transition(Σ_in, transitions, i)
    
    # 4. Merge caller-supplied CONFIG into incoming state
    Σ_in = merge_caller_config(Σ_in, hop_caller_config)
    
    # 5. Evaluate RequiredContext against complete incoming context
    if not check_required(hop.required_context, Σ_in):
        return UNSAT/UNKNOWN
    
    # 6. Atomically apply produced modifications
    Σ_out = apply_produced(Σ_in, hop.produced_context)
    
    return Σ_out
```

**Caller Config Merge:**
```python
def merge_caller_config(state: State, caller_inputs: HopCallerInputs) -> State:
    """Merge caller-supplied CONFIG values into the state's CONFIG store."""
    new_state = state.copy()
    for key, input_obj in caller_inputs.inputs.items():
        if input_obj.status == ConfigInputStatus.PRESENT:
            # Only PRESENT values become facts in the CONFIG store
            new_state.config_store[key] = input_obj.value
        # MISSING and INVALID do not create entries
    return new_state
```

**Atomicity:** All produced modifications for a hop are validated **before** any are applied. Conflicting modifications → `UNKNOWN`. No partially applied store.

---

## 8. CONFIG Input Semantics (New — Decision 1)

### 8.1 Per-Hop Caller Input Representation

```python
from dataclasses import dataclass
from typing import Optional
from enum import Enum

class ConfigInputStatus(str, Enum):
    PRESENT = "present"          # Caller provided a value
    MISSING = "missing"          # No value supplied by caller
    INVALID = "invalid"          # Value provided but fails validation

@dataclass(frozen=True)
class CallerConfigInput:
    """Actual caller-supplied CONFIG value for a single hop."""
    key: str
    status: ConfigInputStatus
    value: Optional[str] = None
    validation_error: Optional[str] = None

@dataclass(frozen=True)
class HopCallerInputs:
    """All caller-supplied CONFIG inputs for a single hop."""
    hop: int
    inputs: dict[str, CallerConfigInput]
```

### 8.2 CONFIG Evaluation Semantics

**Distinction: Requirements vs. Actuals**

| Concept | Representation | Purpose |
|---------|----------------|---------|
| **Expected values** | `ContextPredicate.values` in `required_context` | What the policy requires (e.g., `["client-123"]`) |
| **Actual caller input** | `HopCallerInputs.inputs[key].value` | What the caller actually supplied |
| **Input status** | `CallerConfigInput.status` | `PRESENT` / `MISSING` / `INVALID` |

**CONFIG Requirement Evaluation:**

For each `ContextPredicate` with `scope == CONFIG` in `RequiredContext(e_i)`:

1. Look up caller input: `input = hop_caller_inputs[hop].inputs.get(predicate.key)`
2. If input missing or `status != PRESENT` → `UNKNOWN` (cannot verify requirement)
3. If `status == INVALID` → `UNKNOWN` (cannot validate malformed input)
4. If `status == PRESENT`: Evaluate `predicate.operator(input.value, predicate.values)`

**CONFIG Evaluation Rules:**

| Caller Input Status | Evaluation Result |
|---------------------|-------------------|
| `MISSING` | `UNKNOWN` — cannot verify requirement |
| `INVALID` | `UNKNOWN` — cannot validate malformed input |
| `PRESENT` + matches predicate | `SAT` |
| `PRESENT` + does not match | `UNSAT` |

**Never return `SAT` or `UNSAT` when caller input is `MISSING` or `INVALID`.** Return `UNKNOWN` with appropriate rationale.

### 8.3 CONFIG Hop-Local Semantics (Preserved)

| Property | Behavior |
|----------|----------|
| **Carry to next hop** | Never — CONFIG is strictly hop-local |
| **Carry across AssumeRole** | No — fresh per hop |
| **Carry across PIVOT** | No — fresh per hop |
| **Carry across IDENTITY_DERIVATION** | No — fresh per hop |
| `RESET(CONFIG, ...)` | → `UNKNOWN` (no generation concept) |
| Produced SET on CONFIG | Allowed (hop-local fact) but does not carry |

### 8.4 Required Regression Tests

| Test Case | Expected Result |
|-----------|-----------------|
| Actual ExternalId matches required value | `SAT` |
| Actual ExternalId conflicts with required value | `UNSAT` |
| Missing caller-supplied ExternalId | `UNKNOWN` (rationale: "missing caller config") |
| Invalid caller-supplied value (malformed) | `UNKNOWN` (rationale: "invalid caller config") |
| Separate API calls with different ExternalId values | Both evaluated independently (hop-local) |
| No CONFIG carry between hops | Verified — Hop 2 CONFIG store is fresh |

---

## 10. IDENTITY_DERIVATION Transfer (Decision 3 — RESOLVED)

### 10.1 Formal Definition

- Does **NOT** create a scope boundary
- Transfers specific produced value from caller to target principal scope
- Transfer: `Σ_{h+1}[V] := Produced(h)[V]` for variable `V`
- Requires produced value at source hop (else `UNKNOWN`)

### 10.2 REQUEST Lifecycle Under IDENTITY_DERIVATION

**IDENTITY_DERIVATION does NOT create a scope boundary. It also does NOT automatically make REQUEST context persistent.**

**Preserved REQUEST lifecycle:**
- **Default per-API-call REQUEST independence** — REQUEST keys are fresh per hop by default
- **StaticOrigin continuity only when explicitly declared** — `static_origin_assumption=True` carries ALL REQUEST keys
- **PIVOT SourceIp rebinding** — `PIVOT_TRANSITION` explicitly rebinds `aws:SourceIp` via `NETWORK_EXECUTION_ORIGIN`
- **Other REQUEST keys** — Follow StaticOrigin or default freshness rules; no automatic carry from identity derivation
- **Explicit value transfers** — Must be explicitly modeled via `ProducedStateModification` with appropriate scope

**Transfer Definition:**
- Transfer: `Σ_{h+1}[V] := Produced(h)[V]` for variable `V`
- Requires produced value at source hop (else `UNKNOWN`)
- Only the explicitly transferred variable `V` is affected; other REQUEST keys follow normal lifecycle rules

### 10.3 Lifecycle Impact

| Scope | IDENTITY_DERIVATION |
|-------|---------------------|
| REQUEST | Carried per StaticOrigin/PIVOT rules (no automatic persistence) |
| SESSION | Carried |
| PRINCIPAL | Carried + specific transfer |
| CONFIG | Fresh per hop |

---

## 11. RESET Initialization and Witness Semantics (Decision 11, 17 — RESOLVED)

### 11.1 Initializer Data Sources

| InitializerSource | Source Metadata | Target Scope | Target Keys | Generation |
|-------------------|-----------------|--------------|-------------|------------|
| `NEW_SESSION_ATTRIBUTES` | STS AssumeRole response (new session credentials, issuer, duration) | SESSION | All registered SESSION keys | New |
| `TARGET_ROLE_ATTRIBUTES` | Target role's attached tags (static) | PRINCIPAL | All registered PRINCIPAL keys | New |
| `NETWORK_EXECUTION_ORIGIN` | Pivot host's internal IP (from `network_execution_origin` produced SET) | REQUEST | `aws:SourceIp` only | New |

### 11.2 Missing/Incomplete Source Behavior

| Initializer | Source Missing/Incomplete | Behavior |
|-------------|---------------------------|----------|
| `NEW_SESSION_ATTRIBUTES` | STS response missing session attributes | `UNKNOWN` |
| `TARGET_ROLE_ATTRIBUTES` | Target role has no attached tags | `UNKNOWN` |
| `NETWORK_EXECUTION_ORIGIN` | `network_execution_origin` not produced at pivot source | `UNKNOWN` |

### 11.3 ABSENT vs UNKNOWN Behavior

| Scenario | Result |
|----------|--------|
| Source exists but value is ABSENT (explicitly cleared) | `UNKNOWN` — initializer requires a value |
| Source missing entirely | `UNKNOWN` — cannot initialize |
| Source present with value | Value used for initialization |

### 11.4 RESET(SCOPE) Complete Initialization Requirement (Final Researcher Decision)

**Rule:** A `RESET(scope, SCOPE, initializer)` must provide complete, validated initialization of **every registered key** affected by the scope reset. 

- The initializer source must establish the required state of **every affected key**.
- If the initializer source cannot establish the required state of **every** affected key, the RESET returns `UNKNOWN`.
- **Never invent values** or assume that missing attributes are `ABSENT`.
- The Tier 2 registry defines the exact set of keys that must be initialized for a SCOPE reset.

**Example:**
```
RESET(PRINCIPAL, SCOPE, initializer="TARGET_ROLE_ATTRIBUTES")
```
→ Must initialize **all** registered PRINCIPAL keys (e.g., `aws:PrincipalTag/Department`, `aws:PrincipalArn`, `aws:PrincipalTag/*` patterns) from the target role's attached tags. If the target role lacks any registered tag, the RESET returns `UNKNOWN`.

---

## 12. O1/O2/O3 Impact Summary

### 12.1 O1 (Solver Soundness)

| Operation | Status |
|-----------|--------|
| SET | Proven |
| CLEAR | Requires proof of ABSENT/Null interaction soundness |
| RESET | Requires proof that generation boundaries prevent unsound linking; initializer mandatory |

### 12.2 O2 (Scope Reset Invariance)

- Current: 69,560 instances, 0 mismatches (SET only)
- Required: Extend validator to cover CLEAR (ABSENT carry, Null detection), RESET (generation boundaries at AssumeRole/PIVOT, initializer required)

### 12.3 O3 (Monotonic UNSAT Pruning)

- Claim 1 (conjunction monotonicity): Unchanged — SET/CLEAR/RESET only add constraints
- Claim 2 (path-transition): Must prove RESET generation boundary prevents UNSAT→SAT
- Claim 3 (implementation): Must prove RESET initializer mandatory; generation boundaries sound

---

## 13. Formal Soundness Preservation

### 13.1 Invariants

| Invariant | Status |
|-----------|--------|
| Historical constraints never erased | ✅ Enforced by generation boundaries |
| UNSAT prefix never becomes SAT by appending RESET | ✅ Pre-reset contradiction preserved |
| Unsupported semantics return UNKNOWN | ✅ Tier 2 registry enforcement |
| Exceptions/timeouts never become UNSAT | ✅ Exception trap returns UNKNOWN |
| Mode A remains passive | ✅ No pruning logic in RDCE |
| Probability scores/Top-K unchanged | ✅ RDCE returns only logical verdict |
| Mode B stays DISABLED | ✅ Gates 1 & 4 unmet |

---

## 13. Approval Request

**This specification incorporates all 8 conflict resolutions.** 

Please confirm **FINAL APPROVAL** of this revised specification. Upon approval:

1. I will update `CCPF_EVALUATOR_CONTRACT.md` with this specification
2. Implement CLEAR/RESET in RDCE with regression tests
3. Extend O1/O2/O3 validators
4. Re-run complete test suites
5. Mode B remains DISABLED

**No production code changes until explicit final approval.**