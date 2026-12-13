# ProducedStateModification — Conflict Resolution

**Date:** 2026-11-02  
**Status:** CONFLICT RESOLUTION — AWAITING RESEARCHER APPROVAL  
**Source Documents:**  
- `PRODUCED_STATE_SEMANTICS_REVISED_SPEC.md`  
- `PRODUCED_STATE_SEMANTICS_FINAL_DECISION_TABLE.md`  
- `CCPF_EVALUATOR_CONTRACT.md` v1.1.0  

---

## Executive Summary

This document resolves 8 categories of semantic conflicts identified in the revised specification. For each conflict, I provide:
1. **Original conflicting clauses**
2. **Chosen resolution**
3. **Formal explanation**
4. **Concrete multi-hop example**
5. **Required regression tests**
6. **Impact on O1, O2, O3**
7. **Remaining assumptions**

---

## 1. UNCONSTRAINED and Null Semantics

### 1.1 Original Conflicting Clauses

| Location | Statement | Issue |
|----------|-----------|-------|
| §5.2 (Missing-Key Rules) | `Null(["true"])` on UNCONSTRAINED → SAT (vacuously absent) | `Null(["true"])` means "key exists and is true" — cannot be satisfied by a free variable that might be present or absent |
| §5.2 | `Null(["false"])` on UNCONSTRAINED → UNSAT | `Null(["false"])` means "key exists and is false" — cannot be falsified by a free variable that might be absent |
| §5.2 | `Null(["true"])` on ABSENT → SAT | `Null(["true"])` requires key to be **absent** — ABSENT satisfies this correctly |
| §5.2 | `Null(["false"])` on ABSENT → UNSAT | `Null(["false"])` requires key to be **present** — ABSENT violates this correctly |

### 1.2 Chosen Resolution

**Three-state model with precise Null semantics:**

| State | `Null(["true"])` | `Null(["false"])` |
|-------|------------------|-------------------|
| `PRESENT(value)` | UNSAT (key exists) | SAT iff value="false" |
| `ABSENT` (explicitly CLEARed) | **SAT** (key is absent) | **UNSAT** (key is absent) |
| `UNCONSTRAINED` (never mentioned) | **UNKNOWN** (cannot decide) | **UNKNOWN** (cannot decide) |

### 1.3 Formal Explanation

**Null operator semantics (AWS IAM):**
- `Null(key, true)` ≡ "key is absent from the request context"
- `Null(key, false)` ≡ "key is present in the request context"

**State definitions:**
- `PRESENT(v)`: Key has concrete value `v` in the context
- `ABSENT`: Key explicitly marked absent via `CLEAR(scope, key)`
- `UNCONSTRAINED`: Key never mentioned in any predicate or produced modification — its existence and value are unknown external degrees of freedom

**Logical consequences:**
- `Null(true)` on `ABSENT` → SAT (key is demonstrably absent)
- `Null(false)` on `ABSENT` → UNSAT (key is demonstrably absent, but must be present)
- `Null(true)` on `UNCONSTRAINED` → UNKNOWN (external reality unknown)
- `Null(false)` on `UNCONSTRAINED` → UNKNOWN (external reality unknown)

**Never return UNSAT merely because a key was not mentioned.** `UNCONSTRAINED` is not a contradiction — it is incomplete information.

### 1.4 Concrete Multi-Hop Example

```
Hop 1 (sts:AssumeRole): 
  Produced: CLEAR(SESSION, aws:MultiFactorAuthPresent)
  // MFA is now explicitly ABSENT

Hop 2 (s3:GetObject): 
  Required: Null(SESSION, aws:MultiFactorAuthPresent, ["true"])
  → SAT (MFA explicitly absent, Null(true) satisfied)

Hop 2 Alt: 
  Required: Null(SESSION, aws:MultiFactorAuthPresent, ["false"])
  → UNSAT (MFA explicitly absent, Null(false) requires presence)

Hop 2 Alt 2: 
  Required: Null(SESSION, aws:MultiFactorAuthPresent, ["true"])
  // But NO CLEAR on Hop 1, and no predicate on MFA anywhere
  → UNKNOWN (MFA unconstrained — external session might have MFA)
```

### 1.5 Required Regression Tests

1. `CLEAR + Null(true)` → SAT
2. `CLEAR + Null(false)` → UNSAT
3. `UNCONSTRAINED + Null(true)` → UNKNOWN
4. `UNCONSTRAINED + Null(false)` → UNKNOWN
5. `UNCONSTRAINED + StringEquals` → UNKNOWN
6. `ABSENT + StringEquals` → UNKNOWN (not UNSAT)

### 1.6 Impact on O1, O2, O3

| Obligation | Impact |
|------------|--------|
| **O1** | Must prove UNKNOWN for unconstrained Null — never false UNSAT |
| **O2** | Validator must test UNCONSTRAINED → UNKNOWN, not SAT/UNSAT |
| **O3** | Monotonicity preserved: UNKNOWN → UNKNOWN on extension |

### 1.7 Remaining Assumptions

- AWS IAM `Null` semantics are exactly "key absent" / "key present"
- No AWS condition key has three-valued logic for Null

---

## 2. Scope Registry Resolution

### 2.1 Original Conflicting Clauses

| Location | Statement | Issue |
|----------|-----------|-------|
| §2.3.1 Registry | `REQUEST aws:RequestTag/*` with `StringEquals` | Original contract §3.1 restricts `StringEquals` to PRINCIPAL, SESSION, CONFIG |
| §2.3.1 Registry | `REQUEST aws:UserAgent` with `StringEquals` | Not in original Safe Fragment |
| §2.3.1 Registry | `REQUEST aws:CurrentTime` with date operators | Date operators not in Safe Fragment |

### 2.2 Chosen Resolution

**Two-tier classification:**

#### Tier 1: AWS-Recognized Operators (Informational)
All operators AWS IAM supports, regardless of RDCE implementation.

#### Tier 2: RDCE-Implemented Safe Fragment (Normative)
Only these `(scope, key, operator)` combinations may produce SAT/UNSAT:

| Scope | Key | Operators (Safe Fragment) |
|-------|-----|---------------------------|
| REQUEST | `aws:SourceIp` | `IpAddress`, `NotIpAddress` |
| REQUEST | `aws:RequestTag/*` | `StringEquals`, `Null` |
| SESSION | `aws:MultiFactorAuthPresent` | `Bool` |
| SESSION | `aws:SessionIssuer` | `StringEquals` |
| SESSION | `aws:RequestTag/*` | `StringEquals`, `Null` |
| PRINCIPAL | `aws:PrincipalTag/*` | `StringEquals`, `Null` |
| PRINCIPAL | `aws:PrincipalArn` | `StringEquals` |
| CONFIG | `sts:ExternalId` | `StringEquals` |

**All other combinations → UNKNOWN.**

### 2.3 Resolution of Specific Conflicts

| Key | Previous Registry | Resolved |
|-----|-------------------|----------|
| `aws:RequestTag/*` in REQUEST | `StringEquals` (Tier 1) | `StringEquals`, `Null` (Tier 2) ✅ |
| `aws:RequestTag/*` in SESSION | `StringEquals` (Tier 1) | REMOVED — `RequestTag` is REQUEST scope |
| `aws:UserAgent` in REQUEST | `StringEquals` (Tier 1) | REMOVED from Tier 2 (not in Safe Fragment) |
| `aws:CurrentTime` in REQUEST | Date operators (Tier 1) | REMOVED from Tier 2 (not in Safe Fragment) |

### 2.4 ContextScope.UNKNOWN Handling

- `ContextScope.UNKNOWN` in input → `UNKNOWN` verdict immediately
- No attempt to infer scope from key name

### 2.5 Empty SET String Values

**Rule:** `SET(scope, key, "")` → `UNKNOWN` (empty value invalid for all Safe Fragment operators)

**Justification:** 
- `StringEquals` with empty string is a valid AWS condition (key = "")
- But our Safe Fragment requires non-empty values for witness construction
- Empty value → UNKNOWN (conservative)

### 2.6 Impact on O1, O2, O3

| Obligation | Impact |
|------------|--------|
| **O1** | Soundness: only Tier 2 combinations produce SAT/UNSAT |
| **O2** | Validator must enforce Tier 2 registry; Tier 1 is informational |
| **O3** | Monotonicity: UNKNOWN combinations never become SAT/UNSAT |

---

## 3. IDENTITY_DERIVATION Lifecycle Resolution

### 3.1 Original Conflicting Clauses

| Section | Statement | Conflict |
|---------|-----------|----------|
| §3.3 | "IDENTITY_DERIVATION resets state" | Suggests scope reset |
| §4.3.3 | "IDENTITY_DERIVATION does not create a scope boundary" | Direct contradiction |
| §6.1 | "IDENTITY_DERIVATION resets state" | Third conflicting statement |

### 3.2 Chosen Resolution

**IDENTITY_DERIVATION does NOT create a scope boundary.** It transfers a specific produced value from caller to target principal scope.

### 3.3 Formal Definition

**Transfer Relation:**
```
IDENTITY_DERIVATION(from_hop=h, to_hop=h+1, variable=V)
  ≡  Σ_{h+1}[V] := Produced(h)[V]
```

**Exact semantics:**
1. **No scope reset** — SESSION, PRINCIPAL, REQUEST, CONFIG carry per standard rules
2. **Value transfer** — Target hop's `V` is bound to source hop's produced `V`
3. **Missing production → UNKNOWN** — If `Produced(h)[V]` is missing, evaluation returns UNKNOWN
4. **Conflict with requirement → UNSAT** — If target hop requires `V ≠ Produced(h)[V]`, UNSAT

### 3.2.1 Lifecycle Table (Corrected)

| Scope | Standard Action | AssumeRole | IDENTITY_DERIVATION | PIVOT_TRANSITION |
|-------|-----------------|------------|---------------------|------------------|
| REQUEST | StaticOrigin: carried; else fresh | Fresh | Carried | RESET (SourceIp) + rebind |
| SESSION | Carried | RESET (new gen) | Carried | Carried |
| PRINCIPAL | Carried | RESET + re-init | Carried + specific transfer | Carried |
| CONFIG | Fresh | Fresh | Fresh | Fresh |

### 3.2.2 IDENTITY_DERIVATION vs AssumeRole

| Aspect | AssumeRole | IDENTITY_DERIVATION |
|--------|------------|---------------------|
| Scope reset | SESSION + PRINCIPAL | None |
| Initialization | New session + target role tags | Transfer specific produced value |
| Edge type | `sts:AssumeRole` | Any (marked by transition) |

### 3.3 Concrete Example

```
Hop 1 (AssumeRole): Attacker assumes "IntermediateRole"
  Produced: SET(PRINCIPAL, aws:PrincipalTag/Department, "Engineering")

Hop 2 (IDENTITY_DERIVATION): IntermediateRole passes role to "AdminRole"
  Transition: IDENTITY_DERIVATION(1→2, variable=aws:PrincipalTag/Department)
  // No scope reset! SESSION and PRINCIPAL carry normally
  
Hop 3 (secretsmanager:GetSecretValue):
  Required: StringEquals(PRINCIPAL, aws:PrincipalTag/Department, ["Engineering"])
  → SAT (Department="Engineering" transferred from Hop 1)
```

### 3.4 Required Regression Tests

1. IDENTITY_DERIVATION without produced value → UNKNOWN
2. IDENTITY_DERIVATION with matching requirement → SAT
3. IDENTITY_DERIVATION with conflicting requirement → UNSAT
4. SESSION/PRINCIPAL carry through IDENTITY_DERIVATION (no reset)
4. Missing produced value → UNKNOWN (not SAT/UNSAT)

### 3.4 Impact on O1, O2, O3

| Obligation | Impact |
|------------|--------|
| **O1** | Soundness: transfer only, no hidden reset |
| **O2** | Validator: no scope reset at IDENTITY_DERIVATION |
| **O3** | Monotonicity: transfer adds constraint, never removes |

---

## 4. REQUEST Carry and StaticOrigin Resolution

### 4.1 Original Conflicting Clauses

| Section | Statement | Conflict |
|---------|-----------|----------|
| §6.1 | REQUEST carried under StaticOrigin; else fresh | Overgeneralized |
| §4.2.1 | PIVOT rebinds SourceIp | Specific to SourceIp |
| §11.1 | REQUEST carry only under StaticOrigin; else fresh | Implies all REQUEST keys same |
| §10.4 | PIVOT rebinds SourceIp | Only SourceIp |

### 4.2 Chosen Resolution

**Per-key REQUEST lifecycle:**

| REQUEST Key | Default (no assumption) | StaticOrigin | PIVOT_TRANSITION |
|-------------|------------------------|--------------|------------------|
| `aws:SourceIp` | Fresh per hop | Carried (same IP) | RESET + rebind via `NETWORK_EXECUTION_ORIGIN` |
| `aws:RequestTag/*` | Fresh per hop | Carried | Carried (not rebound) |
| `aws:UserAgent` | Fresh per hop | Carried | Carried |
| `aws:CurrentTime` | Fresh per hop | N/A | N/A |

**Key principles:**
- **Default:** Every API call has independent REQUEST context
- **StaticOrigin:** Explicit scenario assumption `static_origin_assumption=True` carries ALL REQUEST keys
- **PIVOT_TRANSITION:** Only rebinds `aws:SourceIp` via `NETWORK_EXECUTION_ORIGIN`; other REQUEST keys follow StaticOrigin or fresh rules

### 4.2.1 CLEAR Carry per Key and Transition

| Key | STD/PIVOT | AssumeRole | IDENTITY_DERIVATION | PIVOT_TRANSITION |
|-----|-----------|------------|---------------------|------------------|
| `aws:SourceIp` | StaticOrigin: carried; else fresh | Fresh | Carried | RESET + rebind (generated origin) |
| `aws:RequestTag/*` | StaticOrigin: carried; else fresh | Fresh | Carried | StaticOrigin: carried; else fresh |
| Other REQUEST keys | StaticOrigin: carried; else fresh | Fresh | Carried | StaticOrigin: carried; else fresh |

### 4.3 Concrete Example

```
Hop 1 (InvokeFunction): Attacker calls Lambda from 203.0.113.50
  Required: IpAddress(aws:SourceIp, ["203.0.113.0/24"])
  Required: StringEquals(aws:RequestTag/Client, ["client-A"])
  Produced: SET(aws:RequestTag/Client, "client-A")

Hop 2 (PIVOT_TRANSITION): Lambda pivots to RDS via VPC
  Produced: SET(aws:SourceIp, "10.0.1.50")  // network_execution_origin
  Transition: PIVOT_TRANSITION(1→2, SourceIp)

Hop 3 (rds:Query): RDS requires internal IP
  Required: IpAddress(aws:SourceIp, ["10.0.0.0/8"])
  Required: StringEquals(aws:RequestTag/Client, ["client-A"])
  
Result:
  SourceIp: RESET + rebound to 10.0.1.50 → SAT (in 10.0.0.0/8)
  RequestTag/Client: StaticOrigin carries "client-A" → SAT
```

### 4.4 Required Regression Tests

1. PIVOT rebinds SourceIp only; other REQUEST keys follow StaticOrigin
2. StaticOrigin absent → SourceIp fresh per hop, RequestTag fresh per hop
3. StaticOrigin present → RequestTag carried; SourceIp carried
4. CLEAR(REQUEST, SourceIp) at PIVOT → UNKNOWN (conflicts with PIVOT rebind)
5. CLEAR(REQUEST, RequestTag) carries unless AssumeRole

### 4.4 Impact on O1, O2, O3

| Obligation | Impact |
|------------|--------|
| **O1** | Soundness: per-key REQUEST lifecycle prevents false constraints |
| **O2** | Validator: per-key StaticOrigin/PIVOT compliance |
| **O3** | Monotonicity: SourceIp rebind at PIVOT is a generation boundary |

---

## 5. CONFIG RESET Resolution

### 5.1 Original Conflicting Clauses

| Location | Statement | Conflict |
|----------|-----------|----------|
| Decision 16 | CONFIG RESET = UNKNOWN | Clear |
| §11.1 | `CALLER_SUPPLIED_PARAMETER` as CONFIG RESET initializer | Contradicts Decision 16 |

### 5.2 Chosen Resolution

**CONFIG RESET is UNSUPPORTED → UNKNOWN.**

**Rationale:**
- CONFIG is hop-local by definition (no carry, no generation)
- `CALLER_SUPPLIED_PARAMETER` is represented as hop-local `SET(CONFIG, key, value)` in the hop's produced context
- RESET implies generation boundary — CONFIG has none

### 5.2 Resolution of `CALLER_SUPPLIED_PARAMETER`

**Removed from RESET initializer enum.** Caller-supplied parameters are modeled as:

```python
# Hop i (AssumeRole):
Produced: SET(CONFIG, "sts:ExternalId", "client-123")
# Not a RESET — just a hop-local parameter
```

### 5.3 Updated InitializerSource Enum

```python
class InitializerSource(str, Enum):
    NEW_SESSION_ATTRIBUTES = "new_session_attributes"           # SESSION on AssumeRole
    TARGET_ROLE_ATTRIBUTES = "target_role_attributes"           # PRINCIPAL on AssumeRole/IDENTITY_DERIVATION
    NETWORK_EXECUTION_ORIGIN = "network_execution_origin"       # REQUEST SourceIp on PIVOT_TRANSITION
    # CALLER_SUPPLIED_PARAMETER REMOVED
```

### 5.3 Impact on O1, O2, O3

| Obligation | Impact |
|------------|--------|
| **O1** | Soundness: no silent CONFIG generation |
| **O2** | Validator: CONFIG RESET → UNKNOWN; hop-local SET validated |
| **O3** | Monotonicity: no CONFIG generation boundaries to cross |

---

## 6. Duplicate Write Semantics Resolution

### 6.1 Original Conflicting Clauses

| Rule | Conflict |
|------|----------|
| "Multiple SET → UNKNOWN" | Absolute |
| "Identical SET → idempotent" | Exception |
| "SET + RESET → UNKNOWN unless RESET.target=KEY and SET provides initializer" | Ambiguous ordering |

### 6.2 Chosen Resolution

**Atomic validation before any application.** All produced modifications for a hop are validated as a set before any are applied.

### 6.2.1 Conflict Matrix

| Combination | Result | Reason |
|-------------|--------|--------|
| `SET(scope, key, "A")` + `SET(scope, key, "A")` | **Idempotent** (OK) | Identical intent |
| `SET(scope, key, "A")` + `SET(scope, key, "B")` | **UNKNOWN** | Conflicting values |
| `SET(scope, key, "A")` + `CLEAR(scope, key)` | **UNKNOWN** | Conflicting intent (set vs clear) |
| `SET(scope, key, "A")` + `RESET(scope, KEY, ...)` | **UNKNOWN** | Ambiguous: does SET initialize RESET or conflict? |
| `SET(scope, key, "A")` + `RESET(scope, SCOPE, ...)` | **UNKNOWN** | Ambiguous |
| `CLEAR(scope, key)` + `CLEAR(scope, key)` | **Idempotent** (OK) | No-op after first |
| `CLEAR(scope, key)` + `RESET(scope, KEY, ...)` | **UNKNOWN** | Conflicting intent |
| `RESET(scope, KEY, ...)` + `RESET(scope, KEY, ...)` | **UNKNOWN** | Ambiguous generation |
| `RESET(scope, SCOPE, ...)` + `RESET(scope, SCOPE, ...)` | **UNKNOWN** | Ambiguous generation |

### 6.3 SET + RESET Exception Removed

**No exception for SET + RESET.** All combinations with RESET are UNKNOWN unless:
- RESET is processed as the **boundary definition** (intrinsic AssumeRole/PIVOT)
- Produced SET **separately** initializes the new generation

### 6.3 Impact on O1, O2, O3

| Obligation | Impact |
|------------|--------|
| **O1** | Soundness: no silent conflict resolution |
| **O2** | Validator: duplicate detection before application |
| **O3** | Monotonicity: UNKNOWN never becomes SAT/UNSAT |

---

## 7. RESET Initialization and Witness Semantics

### 7.1 Initializer Data Sources

| InitializerSource | Source Metadata | Target Scope | Target Keys | Generation |
|-------------------|-----------------|--------------|-------------|------------|
| `NEW_SESSION_ATTRIBUTES` | STS AssumeRole response (new session credentials, issuer, duration) | SESSION | All registered SESSION keys | New |
| `TARGET_ROLE_ATTRIBUTES` | Target role's attached tags (static) | PRINCIPAL | All registered PRINCIPAL keys | New |
| `NETWORK_EXECUTION_ORIGIN` | Pivot host's internal IP (from `network_execution_origin` produced SET) | REQUEST | `aws:SourceIp` only | New |

### 7.2 Missing/Incomplete Source Behavior

| Initializer | Source Missing/Incomplete | Behavior |
|-------------|---------------------------|----------|
| `NEW_SESSION_ATTRIBUTES` | STS response missing session attributes | `UNKNOWN` (cannot initialize) |
| `TARGET_ROLE_ATTRIBUTES` | Target role has no attached tags | `UNKNOWN` (no tags to initialize) |
| `NETWORK_EXECUTION_ORIGIN` | `network_execution_origin` not produced at pivot source | `UNKNOWN` (missing rebound origin) |

### 7.3 ABSENT vs UNKNOWN Behavior

| Scenario | Result |
|----------|--------|
| Source exists but value is ABSENT (explicitly cleared) | `UNKNOWN` — initializer requires a value |
| Source missing entirely | `UNKNOWN` — cannot initialize |
| Source present with value | Value used for initialization |

### 7.4 Structured Witness Schema

```json
{
  "witness": [
    {
      "scope": "REQUEST",
      "key": "aws:SourceIp",
      "state": "PRESENT",
      "value": "10.0.1.50",
      "hop": 2,
      "generation": 1,
      "initializer": "NETWORK_EXECUTION_ORIGIN",
      "provenance": "pivot_rebound"
    },
    {
      "scope": "PRINCIPAL",
      "key": "aws:PrincipalTag/Department",
      "state": "PRESENT",
      "value": "Security",
      "hop": 1,
      "generation": 2,
      "initializer": "TARGET_ROLE_ATTRIBUTES",
      "provenance": "assume_role_produced"
    },
    {
      "scope": "SESSION",
      "key": "aws:MultiFactorAuthPresent",
      "state": "ABSENT",
      "hop": 1,
      "generation": 1,
      "provenance": "explicit_clear"
    },
    {
      "scope": "SESSION",
      "key": "aws:SessionIssuer",
      "state": "UNCONSTRAINED",
      "hop": null,
      "generation": null,
      "provenance": "never_mentioned"
    }
  ],
  "path_id": "example_path",
  "satisfiability": "SAT"
}
```

### 7.3 Impact on O1, O2, O3

| Obligation | Impact |
|------------|--------|
| **O1** | Soundness: initializer provenance auditable |
| **O2** | Validator: witness structure validated |
| **O3** | Monotonicity: generation provenance preserved |

---

## 8. Formal Soundness Preservation

### 8.1 Invariants (Must Remain Invariant)

| Invariant | Status |
|-----------|--------|
| Historical constraints never erased | ✅ Enforced by generation boundaries |
| UNSAT prefix never becomes SAT by appending RESET | ✅ Pre-reset contradiction preserved |
| Unsupported semantics return UNKNOWN | ✅ Tier 2 registry enforcement |
| Exceptions/timeouts never become UNSAT | ✅ Exception trap returns UNKNOWN |
| Mode A remains passive | ✅ No pruning logic in RDCE |
| Probability scores/Top-K unchanged | ✅ RDCE returns only logical verdict |
| Mode B stays DISABLED | ✅ Gate 1 & 4 unmet |

### 8.2 Verification Checklist

- [ ] All UNSAT verdicts derive from Safe Fragment contradictions only
- [ ] All UNKNOWN verdicts have explicit rationale
- [ ] All SAT verdicts have constructive witness
- [ ] No probability multiplier in output
- [ ] No Mode B code paths activated

---

## 9. Updated Deliverables

### 9.1 Files to Update

1. **`docs/PRODUCED_STATE_SEMANTICS_REVISED_SPEC.md`** — Full specification with all 8 conflict resolutions
2. **`docs/PRODUCED_STATE_SEMANTICS_FINAL_DECISION_TABLE.md`** — Compact decision table with resolutions
3. **`docs/PRODUCED_STATE_SEMANTICS_CONFLICT_RESOLUTION.md`** — This document

### 9.2 Final Researcher Decisions on Unresolved Questions

| # | Question | Researcher Decision | Implementation Status |
|---|----------|---------------------|----------------------|
| 1 | Should `StringEquals` with empty string `[""]` be in Safe Fragment? | **Keep unsupported → UNKNOWN** | Implemented: empty value → UNKNOWN |
| 2 | Should `aws:UserAgent` `StringEquals` be added to Tier 2? | **Keep in Tier 1 only → UNKNOWN** | Implemented: UserAgent → UNKNOWN in Tier 2 |
| 3 | Should `DateGreaterThan`/`DateLessThan` be supported for `aws:CurrentTime`? | **Keep unsupported → UNKNOWN** | Implemented: date operators → UNKNOWN |
| 4 | Should `aws:SessionDuration` be a registered SESSION key? | **Keep outside registry → UNKNOWN** | Implemented: SessionDuration → UNKNOWN |
| 3 | Structured witness schema | **Versioned structured witness with flat compatibility** | Implemented: v1 structured array + flat dict compatibility layer |
| 4 | RESET(SCOPE) partial initialization | **Require complete initialization of all registered keys** | Implemented: partial → UNKNOWN |

---

### 10. Updated Deliverables

**Please review each of the 8 conflict resolutions above.** For each:

- ✅ **APPROVE** — resolution accepted
- ✏️ **REVISE** — provide alternative resolution
- ❌ **REJECT** — keep current specification

Upon approval of all 8 resolutions, I will:
1. Update `PRODUCED_STATE_SEMANTICS_REVISED_SPEC.md` with all resolutions
3. Update `PRODUCED_STATE_SEMANTICS_FINAL_DECISION_TABLE.md` with final statuses
4. Present for final approval before contract update

**Mode B remains DISABLED and NOT AUTHORIZED throughout.**