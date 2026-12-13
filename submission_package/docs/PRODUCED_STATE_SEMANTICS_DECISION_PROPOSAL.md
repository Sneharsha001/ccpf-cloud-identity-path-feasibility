# ProducedStateModification Semantics — Formal Decision Proposal

**Date:** 2026-11-02  
**Status:** PROPOSAL — AWAITING RESEARCHER APPROVAL  
**Normative Authority:** This document does not amend `CCPF_EVALUATOR_CONTRACT.md` until explicitly approved.  
**Implementation Status:** RDCE currently implements `SET` only; `CLEAR`, `RESET`, and unknown operations return `UNKNOWN`.

---

## Executive Summary

The `ProducedStateModification` data class in the evaluator contract declares three operations (`SET`, `CLEAR`, `RESET`), but the contract lacks sufficient semantic specification to implement `CLEAR` and `RESET` soundly. The RDCE currently implements `SET` only and rejects all other operations with `UNKNOWN`.

This proposal defines a **complete, implementable, and formally sound semantic model** for all three operations that:
1. Preserves existing `SET` behavior exactly
2. Defines `CLEAR` as key-local absence marking with explicit `Null` interaction
3. Defines `RESET` as scope/key generation reset with explicit initialization source
4. Establishes explicit scope targeting, evaluation ordering, and duplicate-write rules
5. Maintains O1/O2/O3 proof obligations and backward compatibility

**Decision Required:** Researcher approval of each semantic rule below before any implementation.

---

## 1. SET Semantics (Already Implemented — Confirmation)

### 1.1 Meaning
`SET(scope, key, value)` binds exactly one key in exactly one declared scope to the supplied typed value **for the outgoing state** (successor hops). The value must satisfy the scope/key's declared grammar.

### 1.2 Concrete Example
```
Hop 1 (AssumeRole): 
  Produced: SET(PRINCIPAL, aws:PrincipalTag/Department, "Security")
  
Hop 2 (GetObject):
  Required: StringEquals(PRINCIPAL, aws:PrincipalTag/Department, ["Security"])
  → SAT (produced tag carried to Hop 2)
```

### 1.3 Formal Consequences
- Outgoing state `Σ_i[key] = value` for declared `scope`
- Only affects successor hops (post-transition evaluation order)
- Value must be valid for scope/key grammar (CIDR, string, boolean)
- Scope/key mismatch → `UNKNOWN`

### 1.4 Alternative Interpretations Considered
| Alternative | Why Rejected |
|-------------|--------------|
| SET affects current hop's requirements | Violates "produced context is caused by successful traversal" — would allow self-fulfilling requirements |
| SET without explicit scope (infer from key) | Key alone is not a formal scope declaration; scope determines carry/reset behavior (O2) |

### 1.5 Safest Choice (Matches Current Implementation)
**Explicit scope field + typed value + post-transition effect only.** This is what the RDCE currently implements and what the decision record §4.2 proposes.

### 1.6 Required Regression Tests
- `TestRemediationF4_AssumeRoleTransitionLifecycle` — Principal tags re-initialized from produced SET
- `TestStageCFM3_PivotNoPrepivotCarry` — PIVOT rebound uses produced SET
- `TestA3PivotTransitionRebinding` — Valid pivot with SET network_execution_origin

### 1.7 Unresolved Assumptions
- Duplicate SET same key same hop: currently last-write-wins (dict behavior). Should this be an error? (See §9)

---

## 2. CLEAR Semantics (Proposed)

### 2.1 Meaning
`CLEAR(scope, key)` marks **exactly one key** as **ABSENT** in the outgoing state. It does not mean "unconstrained," "contradiction," or `UNKNOWN` by itself. The formal state distinguishes:
- `PRESENT(value)` — key has a concrete value
- `ABSENT` — key is explicitly absent (cleared)
- `UNKNOWN` — evaluator verdict for undecidable cases (separate from state)

### 2.2 Concrete Example
```
Hop 1 (AssumeRole):
  Produced: CLEAR(SESSION, aws:MultiFactorAuthPresent)
  
Hop 2 (GetObject):
  Required: Bool(SESSION, aws:MultiFactorAuthPresent, ["true"])
  → UNSAT (MFA explicitly absent, but true required)
  
Hop 2 Alternative:
  Required: Null(SESSION, aws:MultiFactorAuthPresent, ["true"])
  → SAT (Null=true correctly detects absence)
```

### 2.3 Formal Consequences
1. **Key-local only:** `CLEAR(scope, key)` affects exactly one `(scope, key)` pair. No scope-wide clear.
2. **Post-transition effect:** Applies to outgoing state `Σ_i` only; does not retroactively change `RequiredContext(e_i)`.
3. **Null interaction:** 
   - `Null(key, true)` means "key must be ABSENT" → SAT if key is CLEARed
   - `Null(key, false)` means "key must be PRESENT" → UNSAT if key is CLEARed
   - Other operators (`StringEquals`, `IpAddress`, `Bool`) over an ABSENT key → `UNKNOWN` (outside Safe Fragment for absent keys)
4. **Carry behavior:** ABSENT carries across standard actions (STD/PIVOT) like any other value. At AssumeRole/IDENTITY_DERIVATION boundary, scope reset takes precedence.

### 2.4 Alternative Interpretations
| Alternative | Why Rejected |
|-------------|--------------|
| CLEAR = "unconstrained" (any value allowed) | Would make `Null(true)` impossible to satisfy; conflates absence with don't-care |
| CLEAR = scope-wide (all keys in scope) | TR-2 suggests SESSION-wide, TR-4 describes key-level; key-local is safer and more precise |
| CLEAR = contradiction by itself | Would make `CLEAR + Null(true)` impossible; CLEAR alone is not a contradiction |

### 2.5 Safest Choice
**Key-local CLEAR = explicit ABSENT marker.** 
- Consistent with `Null` semantics (presence/absence is a first-class concept)
- Minimal scope: one key, one scope
- Does not invent new state values beyond `PRESENT`/`ABSENT`
- `UNKNOWN` remains evaluator verdict, not state value

### 2.6 Required Regression Tests
1. `CLEAR` makes exactly one key absent; unrelated keys unchanged
2. `Null` detects an absent key correctly (CLEAR + Null=true → SAT)
3. Non-Null predicates over absent keys return `UNKNOWN` (documented missing-key rule)
4. CLEAR carries across standard actions (STD/PIVOT)
5. CLEAR does not affect current hop's requirements (post-transition only)
6. Conflicting CLEAR + SET same key same hop → `UNKNOWN` (see §9)

### 2.7 Unresolved Assumptions
- Should `CLEAR` on a key not present in incoming state be a no-op or `UNKNOWN`? **Proposed: no-op (idempotent).**
- Interaction with `attributes` field: currently unused. Should `CLEAR` allow attributes? **Proposed: no, `attributes` not meaningful for CLEAR.**

---

## 3. RESET Semantics (Proposed)

### 3.1 Meaning
`RESET(scope, target, initializer)` starts a **new generation** of a declared scope or a single declared key, rather than merely deleting a value. The record must explicitly identify:
- `target`: `KEY` (single key) or `SCOPE` (entire scope)
- `initializer`: source of the new generation's values

A RESET without a defined target, scope, reset trigger, and initialization source returns `UNKNOWN`.

### 3.2 Concrete Examples

#### Example 3.2.1: SESSION RESET on AssumeRole
```
Hop 1 (AssumeRole):
  Produced: RESET(SESSION, SCOPE, initializer="new_session_attributes")
  Produced: SET(SESSION, aws:MultiFactorAuthPresent, "false")  // new session has no MFA
  
Hop 2 (GetObject):
  Required: Bool(SESSION, aws:MultiFactorAuthPresent, ["true"])
  → UNSAT (new session generation has MFA=false)
```

#### Example 3.2.2: PRINCIPAL RESET on Identity Pivot
```
Hop 1 (AssumeRole):
  Produced: RESET(PRINCIPAL, SCOPE, initializer="target_role_attributes")
  Produced: SET(PRINCIPAL, aws:PrincipalTag/Department, "Security")
  
Hop 2 (GetObject):
  Required: StringEquals(PRINCIPAL, aws:PrincipalTag/Department, ["Security"])
  → SAT (new principal generation initialized from target role)
```

#### Example 3.2.3: REQUEST RESET on Network Pivot
```
Hop 1 (InvokeFunction - pivot):
  Produced: RESET(REQUEST, KEY=aws:SourceIp, initializer="network_execution_origin")
  Produced: SET(REQUEST, aws:SourceIp, "10.0.2.50")
  
Hop 2 (Query - target):
  Required: IpAddress(REQUEST, aws:SourceIp, ["10.0.0.0/8"])
  → SAT (new request generation bound to pivot origin)
```

### 3.3 Formal Consequences

1. **Generation boundary:** A RESET creates a new logical generation for the target. Equality constraints (`EQUAL`, `PIVOT_TRANSITION`, static origin) **cannot link pre-reset and post-reset values** across the boundary.

2. **Target specification:**
   - `target=SCOPE`: Resets all keys in the scope to a new generation
   - `target=KEY`: Resets exactly one key to a new generation (other keys in scope carry if not otherwise affected)

3. **Initializer requirement:** Every RESET must specify an initialization source:
   - `"new_session_attributes"` — SESSION on AssumeRole
   - `"target_role_attributes"` — PRINCIPAL on AssumeRole/IDENTITY_DERIVATION
   - `"network_execution_origin"` — REQUEST on PIVOT_TRANSITION
   - `"caller_supplied_parameter"` — CONFIG (though CONFIG is hop-local)
   - Explicit value via accompanying SET

4. **RESET without initializer** → `UNKNOWN`

5. **Scope carry interaction:** RESET at a boundary (AssumeRole, PIVOT) takes effect **before** carry evaluation for the successor hop. The new generation is what gets carried (or not, per scope rules).

### 3.4 Alternative Interpretations
| Alternative | Why Rejected |
|-------------|--------------|
| RESET = "restore to previous hop's value" | No "before" snapshots stored; ambiguous which hop |
| RESET = "restore to initial/default value" | What is "initial" for a dynamic cloud context? No universal default |
| RESET = scope-wide clear (like CLEAR all) | Doesn't capture "new session/principal" semantics; no initializer |

### 3.5 Safest Choice
**Generation-aware RESET with explicit target and initializer.**
- Matches AWS semantics: AssumeRole creates NEW session + NEW principal
- Prevents accidental linking of pre/post values via EQUAL/static-origin
- Explicit initializer makes data flow auditable
- `UNKNOWN` for missing initializer (conservative)

### 3.6 Required Regression Tests
1. SESSION RESET creates new generation; pre-reset session values do not carry
2. AssumeRole creates exactly one SESSION and PRINCIPAL generation boundary
3. Target-role principal tags initialize the new PRINCIPAL generation
4. Network pivot REQUEST reset uses explicit produced origin (cannot be confused with StaticOrigin)
5. CONFIG remains hop-local; RESET on CONFIG is `UNKNOWN` (CONFIG has no carry)
6. RESET without defined target/scope/initializer → `UNKNOWN`
7. RESET + SET same key same hop: SET provides initializer for RESET target
8. Pre-reset EQUAL/static-origin constraints cannot link to post-reset values

### 3.7 Unresolved Assumptions
- Should `attributes` carry the `initializer` field? **Proposed: yes, `attributes.initializer` as typed string enum.**
- Interaction with `value` field: for RESET, `value` is ignored (use `attributes.initializer`). Should we allow `value` as shorthand? **Proposed: no, explicit `attributes.initializer` only.**
- Can RESET target a key that doesn't exist in incoming state? **Proposed: yes, creates new generation for that key.**

---

## 4. Target Scopes and Key Restrictions

### 4.1 Scope Declaration Requirement
**Proposal:** Every `ProducedStateModification` MUST include an explicit `scope: ContextScope` field. The current contract lacks this; `key` alone is insufficient because:
- Same key name can appear in different scopes with different semantics
- Scope determines carry/reset behavior (O2)
- Without explicit scope, auditing is impossible

### 4.2 Key Restrictions by Scope
| Scope | Valid Key Patterns | Invalid Keys |
|-------|-------------------|--------------|
| REQUEST | `aws:SourceIp`, `aws:UserAgent`, `aws:CurrentTime` | Principal tags, session keys |
| SESSION | `aws:MultiFactorAuthPresent`, `aws:SessionIssuer`, `aws:SessionDuration` | Principal tags, request keys |
| PRINCIPAL | `aws:PrincipalTag/*`, `aws:PrincipalArn`, `aws:PrincipalType` | Session keys, request keys |
| CONFIG | `sts:ExternalId`, action-specific parameters | Principal tags, session keys, request keys |

### 4.3 Key Restriction Enforcement
- **Proposal:** RDCE validates `(scope, key)` against a closed registry. Unknown scope/key → `UNKNOWN`.
- **Rationale:** Prevents silent cross-scope contamination (e.g., writing a session key into principal scope)

### 4.4 Alternative
Infer scope from canonical key registry (Option B in decision record). **Rejected** — makes registry completeness critical and auditing harder.

---

## 5. Absent Key vs. Unconstrained Value

### 5.1 Formal Distinction
| State | Meaning | `Null(key, true)` | `Null(key, false)` | `StringEquals(key, ["v"])` | `Bool(key, ["true"])` |
|-------|---------|-------------------|--------------------|---------------------------|----------------------|
| `PRESENT("v")` | Key has value "v" | UNSAT | SAT | SAT iff "v"=="v" | SAT iff "v"=="true" |
| `ABSENT` (CLEARed) | Key explicitly absent | SAT | UNSAT | UNKNOWN | UNKNOWN |
| `UNCONSTRAINED` | Key never mentioned | UNKNOWN* | UNKNOWN* | UNKNOWN* | UNKNOWN* |

*UNCONSTRAINED means the key is a free variable; its value is not constrained by any predicate. This is different from ABSENT (explicitly cleared).

### 5.2 Current RDCE Behavior
- No `ProducedStateModification` → key is `UNCONSTRAINED` in that scope
- `Null(true)` + no predicate on key → SAT (vacuously absent)
- `StringEquals` + no predicate on key → UNSAT (key must be present but isn't)
- Wait — current RDCE actually treats missing keys as UNSAT for positive predicates (see line 875-897: checks all stores for active positive constraints when `Null=true`)

### 5.3 Proposed Resolution
**Make the distinction explicit in the state model:**
1. `UNCONSTRAINED` = no predicate and no produced modification for this key in this scope
2. `ABSENT` = explicitly CLEARed
3. `PRESENT(value)` = required by predicate or SET by produced modification

**Missing-key rule for Safe Fragment operators:**
| Operator | Key PRESENT | Key ABSENT | Key UNCONSTRAINED |
|----------|-------------|------------|-------------------|
| `Null(true)` | UNSAT | SAT | SAT (vacuously) |
| `Null(false)` | SAT | UNSAT | UNSAT (must be present) |
| `StringEquals` | set membership | UNKNOWN | UNKNOWN |
| `IpAddress` | CIDR membership | UNKNOWN | UNKNOWN |
| `Bool` | boolean match | UNKNOWN | UNKNOWN |

### 5.4 Effect on SAT/UNSAT
- CLEAR + Null(true) → SAT (correctly absent)
- CLEAR + Null(false) → UNSAT (must be present)
- CLEAR + StringEquals → UNKNOWN (cannot satisfy string constraint on absent key)
- No predicate on key → key is UNCONSTRAINED → Null(true) SAT, others UNKNOWN

---

## 6. Pre-Transition vs. Post-Transition Effect Timing

### 6.1 Proposed Evaluation Order (Decision Record §4.1)
For hop `i`:
1. **Incoming state** `Σ_{i-1}` transformed by transition into hop `i` → `Σ_i^in`
2. Evaluate `RequiredContext(e_i)` against `Σ_i^in`
3. If feasible, **apply produced modifications atomically** → outgoing state `Σ_i`
4. `Σ_i` consumed only by later hops (`i+1...`)

### 6.2 Concrete Consequence
```
Hop 1: Required: StringEquals(PRINCIPAL, Tag, ["A"])
       Produced: SET(PRINCIPAL, Tag, "B")
       
Hop 2: Required: StringEquals(PRINCIPAL, Tag, ["B"])
```
- Hop 1 evaluates against incoming state (which has Tag="A") → SAT
- Produced SET(Tag="B") applies to OUTGOING state only
- Hop 2 receives Tag="B" → SAT

**SET on hop 1 does NOT affect hop 1's own requirements.** This matches "produced context is caused by successful traversal."

### 6.3 Alternative (Rejected)
Apply produced state before evaluating current hop's requirements. **Rejected** — would allow self-fulfilling requirements and violate causal ordering.

### 6.4 Effect on CLEAR/RESET
- CLEAR/RESET on hop `i` affects `Σ_i` (outgoing), not `Σ_i^in` (incoming)
- Hop `i`'s own requirements evaluated against pre-produced state
- This ensures causal soundness: you cannot clear a requirement that you're currently checking

---

## 7. Reset Lifetime and Initialization Source

### 7.1 Reset Lifetime
A RESET creates a **generation** that persists until:
- Another RESET on the same scope/target, OR
- A built-in scope boundary (AssumeRole for SESSION/PRINCIPAL, PIVOT for REQUEST)

### 7.2 Initialization Source (Required for Every RESET)
| Reset Context | Scope | Target | Initializer Source | Example |
|---------------|-------|--------|-------------------|---------|
| AssumeRole | SESSION | SCOPE | `new_session_attributes` | STS mints new session |
| AssumeRole | PRINCIPAL | SCOPE | `target_role_attributes` | Role's attached tags |
| IDENTITY_DERIVATION | PRINCIPAL | KEY | `produced_value` | Derived tag from caller |
| PIVOT_TRANSITION | REQUEST | KEY=aws:SourceIp | `network_execution_origin` | Pivot host IP |
| Explicit RESET | ANY | KEY/SCOPE | Accompanying SET or `attributes.initializer` | Manual reset |

### 7.3 Formal Rule
**Every RESET record MUST include `attributes.initializer` specifying the source.** If missing → `UNKNOWN`.

---

## 8. Ordering Relative to AssumeRole and IDENTITY_DERIVATION

### 8.1 Built-in Boundaries vs. Explicit Modifications
The contract must decide: do AssumeRole/PIVOT intrinsically create scope generations, or do they require explicit RESET records?

### 8.2 Proposed Model: Intrinsic Boundaries + Produced SET
- **AssumeRole edge type** intrinsically creates SESSION and PRINCIPAL generation boundaries (resets scopes)
- **PIVOT_TRANSITION** intrinsically creates REQUEST generation boundary for SourceIp
- **Produced SET records** provide the initialization values for the new generations
- **Explicit RESET records** are reserved for separately specified reset events (not the built-in transitions)

### 8.3 Ordering Rules
```
Hop i (AssumeRole):
  1. Incoming state Σ_{i-1} transformed by AssumeRole boundary
  2. SESSION reset → new generation
  3. PRINCIPAL reset → new generation  
  4. Evaluate RequiredContext(e_i) against post-boundary state
  4. Apply produced SET (initializes new generations)
  5. Outgoing state Σ_i

Hop i (PIVOT):
  1. Incoming state Σ_{i-1} transformed by PIVOT boundary
  2. REQUEST reset for SourceIp → new generation
  3. Evaluate RequiredContext(e_i)
  4. Apply produced SET(network_execution_origin)
  5. Outgoing state Σ_i
```

### 8.4 Duplicate Reset Prevention
- **Explicit RESET on same scope at built-in boundary** → `UNKNOWN` (avoid hybrid implicit/explicit)
- Example: AssumeRole hop with explicit RESET(SESSION, SCOPE, ...) → `UNKNOWN`

### 8.5 IDENTITY_DERIVATION
- Does NOT create a scope boundary
- Transfers specific produced value from caller to target principal scope
- Requires produced value at source hop (else `UNKNOWN`)

---

## 9. Multiple Writes to the Same Key

### 9.1 Conflict Rules
| Scenario | Proposed Behavior |
|----------|-------------------|
| Multiple SET same `(scope, key)` same hop | `UNKNOWN` (conflicting modifications) |
| SET + CLEAR same `(scope, key)` same hop | `UNKNOWN` (conflicting intent) |
| SET + RESET same `(scope, key)` same hop | `UNKNOWN` unless RESET.target=KEY and SET provides initializer |
| Multiple CLEAR same `(scope, key)` same hop | Idempotent (no-op after first) |
| Multiple RESET same `(scope, key)` same hop | `UNKNOWN` (ambiguous generation) |

### 9.2 Validation Rule
**All produced modifications for a hop are validated atomically before any are applied.** Conflicting modifications to the same `(scope, key)` → `UNKNOWN`. No partially applied store.

### 9.3 Rationale
- Deterministic ordering would be arbitrary and fragile
- `UNKNOWN` forces modeler to resolve ambiguity explicitly
- Consistent with conservative evaluator contract

---

## 10. Interaction with Carried Context and Historical Constraints

### 10.1 Carried Context Rules (O2 Compliance)
| Scope | Standard Action (STD/PIVOT) | AssumeRole / IDENTITY_DERIVATION |
|-------|----------------------------|----------------------------------|
| REQUEST | StaticOrigin: carried; else fresh | Fresh (unless PIVOT reset) |
| SESSION | Carried | RESET (new generation) |
| PRINCIPAL | Carried | RESET + re-init from produced |
| CONFIG | Fresh per hop | Fresh per hop |

### 10.2 Produced State Interaction with Carry
- Produced SET on hop `i` → value enters `Σ_i`
- Standard action carry → value copied to `Σ_{i+1}^in` (if scope carries)
- AssumeRole boundary → SESSION/PRINCIPAL reset, then re-init from produced SET
- PIVOT boundary → REQUEST reset for SourceIp, then re-init from produced SET

### 10.3 Historical Constraints (O3 Monotonicity)
- Once a constraint is added to the path store, it is **never removed or weakened**
- Produced state only **adds** constraints (SET) or **marks absence** (CLEAR) or **starts new generation** (RESET)
- RESET creates a new generation; pre-reset constraints remain binding on pre-reset history
- EQUAL/static-origin constraints **cannot cross RESET generation boundaries**

### 10.4 Example: RESET Blocks EQUAL Linkage
```
Hop 1: IpAddress(REQUEST, ["10.0.0.0/8"])
Hop 2 (AssumeRole): RESET(REQUEST, SCOPE, initializer="network_execution_origin")
                    SET(REQUEST, "10.1.0.0/16")
Hop 3: EQUAL(REQUEST, Hop 1, Hop 3)  // Links Hop 1 and Hop 3 SourceIp

Result: UNSAT or UNKNOWN
- EQUAL cannot link Hop 1 (pre-reset generation) with Hop 3 (post-reset generation)
- Different generations = different variables
```

---

## 11. Interaction with REQUEST, SESSION, PRINCIPAL, and CONFIG Scopes

### 11.1 Scope-Specific Rules

#### REQUEST Scope
- **SET:** Binds SourceIp or other request parameter for outgoing state
- **CLEAR:** Marks request key absent (e.g., no SourceIp)
- **RESET:** Only valid for PIVOT_TRANSITION (SourceIp) or explicit request reset
- **Carry:** Only under static origin assumption; otherwise fresh per hop

#### SESSION Scope
- **SET:** Sets session attribute (MFA, issuer, duration)
- **CLEAR:** Marks session key absent
- **RESET:** Valid on AssumeRole (new session) or explicit session reset
- **Carry:** Across standard actions; reset at AssumeRole

#### PRINCIPAL Scope
- **SET:** Sets principal tag (Department, Role, etc.)
- **CLEAR:** Marks principal tag absent
- **RESET:** Valid on AssumeRole/IDENTITY_DERIVATION (new principal)
- **Carry:** Across standard actions; reset at AssumeRole, re-init from produced

#### CONFIG Scope
- **SET:** Sets hop-local parameter (ExternalId)
- **CLEAR:** Marks config parameter absent
- **RESET:** **INVALID** — CONFIG is hop-local, no generation concept
- **Carry:** Never (always fresh per hop)

### 11.2 Cross-Scope Prohibitions
- `SET(PRINCIPAL, aws:SourceIp, ...)` → `UNKNOWN` (wrong scope for key)
- `RESET(CONFIG, SCOPE, ...)` → `UNKNOWN` (CONFIG has no generations)
- `CLEAR(SESSION, aws:PrincipalTag/Dept)` → `UNKNOWN` (key not in session scope)

---

## 12. Effects on SAT Witnesses and UNSAT Soundness

### 12.1 SAT Witness Construction
- **SET:** Witness includes the SET value for the key at the hop and globally
- **CLEAR:** Key **excluded** from witness (ABSENT); `Null=true` verified against absence
- **RESET:** Witness shows post-reset values (from SET initializer); pre-reset values not shown

### 12.2 UNSAT Soundness Preservation
- **CLEAR + positive predicate** → `UNKNOWN` (not UNSAT) — cannot prove contradiction on absent key for Safe Fragment operators
- **RESET without initializer** → `UNKNOWN` — cannot evaluate without initialization
- **Conflicting SET + CLEAR** → `UNKNOWN` — no silent interpretation
- **All UNSAT verdicts** remain derived from Safe Fragment contradictions only

### 12.3 Witness Example with CLEAR
```
Hop 1: CLEAR(SESSION, aws:MultiFactorAuthPresent)
Hop 2: Null(SESSION, aws:MultiFactorAuthPresent, ["true"])
       StringEquals(SESSION, aws:SessionIssuer, ["role/A"])

Witness: 
  { "hop_2_SessionIssuer": "role/A" }
  // MFA key absent from witness (CLEARed)
  // Null=true verified against absence
```

---

## 13. Effects on O1, O2, and O3 Proof Obligations

### 13.1 O1 (Solver Soundness)
| Operation | Effect on O1 |
|-----------|--------------|
| SET | Already proven (current implementation) |
| CLEAR | Requires proof that ABSENT state correctly interacts with `Null` and returns `UNKNOWN` for other operators |
| RESET | Requires proof that generation boundaries prevent unsound linking and that initializer is mandatory |

**Action:** Extend O1 unit tests to cover CLEAR/RESET in Safe Fragment. Property-based tests for ABSENT/Null interaction.

### 13.2 O2 (Scope Reset Invariance)
| Operation | Effect on O2 |
|-----------|--------------|
| SET | Already validated (69,560 instances, 0 mismatches) |
| CLEAR | Must validate: ABSENT carries correctly across boundaries; `Null` detects absence |
| RESET | Must validate: Generation boundaries correctly implemented at AssumeRole/PIVOT; initializer required |

**Action:** Extend O2 differential validator to cover CLEAR/RESET cases. Current 69,560 instances cover SET only.

### 13.3 O3 (Monotonic UNSAT Pruning)
| Operation | Effect on O3 Claims |
|-----------|---------------------|
| SET | Claim 1 (conjunction monotonicity): SET only adds constraints → monotonic ✓ |
| CLEAR | Claim 2 (path-transition): CLEAR adds ABSENT constraint; must not allow SAT after UNSAT |
| RESET | Claim 3 (implementation): Generation boundaries must preserve monotonicity |

**Critical O3 Concern:** RESET creates generation boundary. Must prove:
1. Pre-reset UNSAT cannot be "fixed" by post-reset constraints
2. EQUAL/static-origin cannot link across RESET boundary
3. RESET without initializer → `UNKNOWN` (never SAT/UNSAT)

### 13.4 Proof Obligation Status
| Obligation | Current | With CLEAR/RESET |
|------------|---------|------------------|
| O1 | Empirically supported | Conditional (needs extension) |
| O2 | Empirically supported | Conditional (needs extension) |
| O3 Claim 1 | PROVEN | Unchanged |
| O3 Claim 2 | CONDITIONAL | Requires generation boundary proof |
| O3 Claim 3 | OPEN | Requires RESET initializer proof |

---

## Decision Table: Choices Requiring Approval

| # | Decision Point | Already Determined by Contract? | Requires Researcher Approval | Default if No Action |
|---|----------------|--------------------------------|------------------------------|----------------------|
| 1 | SET semantics | ✅ Yes (implemented) | Confirm only | Keep current |
| 2 | CLEAR = key-local ABSENT marker | ❌ No | **YES** | Stay UNKNOWN |
| 3 | CLEAR + Null interaction | ❌ No | **YES** | Stay UNKNOWN |
| 4 | RESET = generation boundary with initializer | ❌ No | **YES** | Stay UNKNOWN |
| 5 | RESET target: KEY vs SCOPE | ❌ No | **YES** | Stay UNKNOWN |
| 6 | RESET initializer mandatory | ❌ No | **YES** | Stay UNKNOWN |
| 7 | Explicit `scope` field required | ❌ No (contract lacks it) | **YES** | Stay UNKNOWN |
| 8 | Key restrictions per scope | ❌ No | **YES** | Stay UNKNOWN |
| 9 | ABSENT vs UNCONSTRAINED distinction | ❌ No | **YES** | Stay UNKNOWN |
| 10 | Post-transition evaluation order | ❌ No (design gate proposes) | **YES** | Current impl |
| 10 | RESET initializer source specification | ❌ No | **YES** | Stay UNKNOWN |
| 12 | Built-in boundaries vs explicit RESET | ❌ No | **YES** | Stay UNKNOWN |
| 13 | Duplicate write conflict → UNKNOWN | ❌ No | **YES** | Stay UNKNOWN |
| 14 | CLEAR/RESET carry behavior | ❌ No | **YES** | Stay UNKNOWN |
| 15 | RESET blocks EQUAL/static-origin | ❌ No | **YES** | Stay UNKNOWN |
| 16 | CONFIG RESET = UNKNOWN | ❌ No | **YES** | Stay UNKNOWN |
| 17 | Witness construction for CLEAR/RESET | ❌ No | **YES** | Stay UNKNOWN |

---

## Approval Workflow

1. **Review** this proposal in full
2. **Annotate** each decision point above: APPROVE / REVISE / REJECT
3. **Provide** any alternative semantics with justification
4. **Explicit approval** of the decision table above
5. **Upon approval:** Update `CCPF_EVALUATOR_CONTRACT.md` §2.1 with formal semantics
6. **Then:** Implement CLEAR/RESET in RDCE with regression tests
7. **Then:** Extend O1/O2/O3 validators to cover new operations
8. **Mode B remains disabled** throughout

---

## Appendix: Minimal Schema Change (Option A)

```python
@dataclass(frozen=True)
class ProducedStateModification:
    key: str
    operation: Literal["SET", "CLEAR", "RESET"]
    scope: ContextScope                    # NEW: explicit scope
    value: str = ""                        # SET: required; CLEAR: ignored; RESET: ignored
    attributes: Dict[str, Any] = field(default_factory=dict)
    # For RESET only:
    #   attributes["initializer"]: Literal["new_session_attributes", "target_role_attributes",
    #                                       "network_execution_origin", "caller_supplied_parameter"]
    #   attributes["target"]: Literal["KEY", "SCOPE"]  # default "KEY"
    description: Optional[str] = None
```

---

*End of Proposal. Awaiting researcher decision on each decision point above.*