# ProducedStateModification Semantics — Researcher Review Guide

**Date:** 2026-11-02  
**Status:** REVIEW GUIDE FOR DECISION MAKING  
**Source Proposal:** `docs/PRODUCED_STATE_SEMANTICS_DECISION_PROPOSAL.md`  
**Normative Contract:** `docs/CCPF_EVALUATOR_CONTRACT.md` v1.1.0  

---

## How to Use This Guide

This guide breaks down each of the 17 decision points from the formal proposal into a standardized review format. For each decision point, you will find:

1. **Exact proposed rule** — verbatim from the proposal
2. **Simple explanation** — what it means in plain language
3. **Realistic cloud identity example** — multi-hop AWS IAM scenario
4. **If APPROVED** — what changes
5. **If REVISED** — what you'd need to specify differently
6. **If REJECTED** — what stays the same
7. **Impact on SAT/UNSAT/UNKNOWN** — verdict consequences
8. **Impact on O1/O2/O3** — proof obligation consequences
9. **Recommendation with justification** — my technical assessment
10. **Essential vs. Optional** — for current research scope

At the end: **Compact decision table** for your annotations.

---

## Decision Point Reference Map

| # | Decision Point | Section in Proposal | Page |
|---|----------------|---------------------|------|
| 1 | SET semantics | §1 | 3 |
| 2 | CLEAR = key-local ABSENT marker | §2 | 5 |
| 3 | CLEAR + Null interaction | §2.3 | 6 |
| 4 | RESET = generation boundary with initializer | §3 | 8 |
| 5 | RESET target: KEY vs SCOPE | §3.3 | 9 |
| 6 | RESET initializer mandatory | §3.3, §7 | 9, 19 |
| 7 | Explicit `scope` field required | §4 | 12 |
| 8 | Key restrictions per scope | §4.2 | 12 |
| 9 | ABSENT vs UNCONSTRAINED distinction | §5 | 14 |
| 10 | Post-transition evaluation order | §6 | 16 |
| 11 | RESET initializer source specification | §7 | 19 |
| 12 | Built-in boundaries vs explicit RESET | §8 | 20 |
| 13 | Duplicate write conflict → UNKNOWN | §9 | 21 |
| 14 | CLEAR/RESET carry behavior | §10, §11 | 22, 24 |
| 15 | RESET blocks EQUAL/static-origin | §10.4 | 23 |
| 16 | CONFIG RESET = UNKNOWN | §11.1 | 24 |
| 17 | Witness construction for CLEAR/RESET | §12 | 24 |

---

## DETAILED DECISION POINT REVIEWS

---

### DECISION 1: SET Semantics (Confirmation)

> **Proposed Rule:** `SET(scope, key, value)` binds exactly one key in exactly one declared scope to the supplied typed value **for the outgoing state** (successor hops). Post-transition effect only. Explicit scope field required.

#### 1. Simple Explanation
SET writes a value that becomes visible to **later hops only** — not the current hop. The scope must be explicitly declared.

#### 2. Realistic Cloud Identity Example
```
Hop 1 (sts:AssumeRole): Caller assumes "SecurityRole"
  Produced: SET(PRINCIPAL, aws:PrincipalTag/Department, "SecurityOps")

Hop 2 (secretsmanager:GetSecretValue): Access "ProdDBSecret"
  Required: StringEquals(PRINCIPAL, aws:PrincipalTag/Department, ["SecurityOps"])
  → SAT (produced tag carried to Hop 2)
```

#### 3. If APPROVED
- Current RDCE behavior is formally ratified
- No code changes needed
- Contract §2.1 updated with formal semantics

#### 4. If REVISED
- You'd specify different timing (e.g., SET affects current hop) or scope inference
- Would require RDCE changes and re-validation of all 69,560 O2 instances

#### 5. If REJECTED
- SET remains implemented but without formal contract backing
- Contract ambiguity persists

#### 6. Impact on SAT/UNSAT/UNKNOWN
- No change to verdict logic
- Witness construction unchanged (SET values included)

#### 7. Impact on O1/O2/O3
- O1: Already proven for SET
- O2: 69,560 validated instances confirm
- O3 Claim 1: SET only adds constraints → monotonic ✓

#### 8. Recommendation: **APPROVE**
**Justification:** This ratifies existing, tested behavior. The post-transition timing is causally sound (produced context = result of successful traversal). Explicit scope field is necessary for O2 scope isolation.

#### 9. Essential: **YES** — ratifies current working behavior

---

### DECISION 2: CLEAR = Key-Local ABSENT Marker

> **Proposed Rule:** `CLEAR(scope, key)` marks **exactly one key** as **ABSENT** in the outgoing state. Key-local only (not scope-wide). Not "unconstrained" or contradiction. Creates explicit ABSENT state distinct from PRESENT and UNKNOWN.

#### 1. Simple Explanation
CLEAR explicitly says "this key does not exist" for the next hop. It's not the same as "any value works" — it's a definite absence that `Null` can detect.

#### 2. Realistic Cloud Identity Example
```
Hop 1 (sts:AssumeRole): Attacker assumes "DevRole" with session tagging disabled
  Produced: CLEAR(SESSION, aws:MultiFactorAuthPresent)

Hop 2 (s3:GetObject): Requires MFA
  Required: Bool(SESSION, aws:MultiFactorAuthPresent, ["true"])
  → UNSAT (MFA explicitly absent)

Hop 2 Alt (s3:GetObject): Just checks if MFA was passed
  Required: Null(SESSION, aws:MultiFactorAuthPresent, ["true"])
  → SAT (Null=true correctly detects absence)
```

#### 3. If APPROVED
- CLEAR implemented as ABSENT state
- Key-local (not scope-wide)
- Null interaction: CLEAR + Null=true → SAT; CLEAR + Null=false → UNSAT
- Other operators on ABSENT key → UNKNOWN

#### 4. If REVISED
- You'd specify: scope-wide CLEAR, or CLEAR = "unconstrained", or CLEAR = contradiction
- Would change Null interaction and carry behavior

#### 5. If REJECTED
- CLEAR stays UNKNOWN (current behavior)
- No way to explicitly model "key absent" in produced state

#### 6. Impact on SAT/UNSAT/UNKNOWN
| Combination | Verdict |
|-------------|---------|
| CLEAR + Null(key, true) | **SAT** (key correctly absent) |
| CLEAR + Null(key, false) | **UNSAT** (key must be present) |
| CLEAR + StringEquals/IpAddress/Bool | **UNKNOWN** (absent key outside Safe Fragment) |
| CLEAR alone (no predicate) | No direct effect; key is ABSENT in state |

#### 7. Impact on O1/O2/O3
- **O1:** Needs extension — prove ABSENT state soundness with Null
- **O2:** Needs validator extension — ABSENT must carry correctly across boundaries
- **O3 Claim 2:** CLEAR adds ABSENT constraint → must not allow SAT after UNSAT

#### 8. Recommendation: **APPROVE**
**Justification:** 
- Only interpretation that makes `Null` semantics work correctly (presence/absence is first-class in AWS IAM)
- Key-local is minimal and precise (matches TR-4 key-level behavior)
- "Unconstrained" alternative breaks Null semantics; scope-wide is too coarse
- Conservative: non-Null predicates on ABSENT → UNKNOWN (safe fallback)

#### 9. Essential: **YES** — enables explicit absence modeling for Null constraints

---

### DECISION 3: CLEAR + Null Interaction

> **Proposed Rule:** 
> - `Null(key, true)` means "key must be ABSENT" → SAT if key is CLEARed
> - `Null(key, false)` means "key must be PRESENT" → UNSAT if key is CLEARed
> - Other operators (`StringEquals`, `IpAddress`, `Bool`) over ABSENT key → `UNKNOWN`

#### 1. Simple Explanation
This defines exactly how CLEAR interacts with the `Null` operator. CLEAR satisfies Null=true but violates Null=false. Other operators can't work on absent keys.

#### 2. Realistic Cloud Identity Example
```
Scenario: Attacker assumes role where trust policy forbids session tags
Hop 1 (sts:AssumeRole): Trust policy has Null(aws:RequestTag/Dept)=true
  Produced: CLEAR(SESSION, aws:RequestTag/Dept)

Hop 2 (secretsmanager:GetSecretValue): 
  Required: Null(SESSION, aws:RequestTag/Dept, ["true"])
  → SAT (Null=true satisfied by CLEAR)
  
Hop 2 Alt: 
  Required: Null(SESSION, aws:RequestTag/Dept, ["false"])
  → UNSAT (Null=false requires presence)
```

#### 3. If APPROVED
- Null/CLEAR interaction formally defined
- CLEAR + Null=true → SAT (only way to satisfy Null=true via produced state)
- CLEAR + Null=false → UNSAT
- Other operators on ABSENT → UNKNOWN

#### 4. If REVISED
- Could make CLEAR + Null=true → UNKNOWN (more conservative)
- Could make other operators work on ABSENT (e.g., StringEquals with empty set)
- Would change witness construction and O1 proof

#### 5. If REJECTED
- Null/CLEAR interaction undefined
- CLEAR stays UNKNOWN → Null can't be satisfied by produced state

#### 6. Impact on SAT/UNSAT/UNKNOWN
- Directly determines verdicts for Null predicates on CLEARed keys
- No impact on other operators (already UNKNOWN)

#### 7. Impact on O1/O2/O3
- **O1:** Core proof obligation — must prove this interaction is sound
- **O2:** Must validate ABSENT carries correctly for Null detection
- **O3:** Must ensure CLEAR+Null doesn't break monotonicity

#### 8. Recommendation: **APPROVE**
**Justification:**
- This is the **only** interpretation that makes Null work as specified in AWS IAM
- Null=true = "key absent"; Null=false = "key present" — CLEAR provides the mechanism
- Other operators → UNKNOWN is conservative (Safe Fragment doesn't define behavior on absent keys)
- Matches CE6 semantics (trust policy Null constraint on request tags)

#### 9. Essential: **YES** — without this, Null constraints can't be satisfied by produced state

---

### DECISION 4: RESET = Generation Boundary with Initializer

> **Proposed Rule:** `RESET(scope, target, initializer)` starts a **new generation** of a declared scope or single key. Every RESET must specify `target` (KEY or SCOPE) and `initializer` source. RESET without initializer → UNKNOWN.

#### 1. Simple Explanation
RESET doesn't just clear a value — it creates a **new generation** that breaks continuity with the past. Like AssumeRole creating a brand new session. Every RESET must say where the new generation gets its initial values.

#### 2. Realistic Cloud Identity Example
```
Hop 1 (sts:AssumeRole): Attacker assumes "AdminRole"
  Produced: RESET(SESSION, SCOPE, initializer="new_session_attributes")
  Produced: RESET(PRINCIPAL, SCOPE, initializer="target_role_attributes")
  Produced: SET(PRINCIPAL, aws:PrincipalTag/Department, "Security")

Hop 2 (secretsmanager:GetSecretValue):
  Required: StringEquals(PRINCIPAL, aws:PrincipalTag/Department, ["Security"])
  → SAT (new principal generation initialized from target role)
  
  // Pre-reset history is severed:
  // EQUAL(SESSION, Hop 0, Hop 2) → UNKNOWN (different generations)
```

#### 3. If APPROVED
- RESET = generation boundary with mandatory initializer
- Prevents EQUAL/static-origin from linking across reset
- RESET without initializer → UNKNOWN

#### 4. If REVISED
- Could make initializer optional (default to "empty")
- Could make RESET = simple clear (no generation concept)
- Could allow RESET without explicit target/scope

#### 5. If REJECTED
- RESET stays UNKNOWN
- No way to model "new session/principal" semantics
- AssumeRole/PIVOT boundaries must be hardcoded, not modeled via produced state

#### 6. Impact on SAT/UNSAT/UNKNOWN
- RESET + initializer + SET → normal SAT/UNSAT evaluation
- RESET without initializer → UNKNOWN
- RESET without target → UNKNOWN
- Pre-reset constraints severed from post-reset

#### 7. Impact on O1/O2/O3
- **O1:** Needs proof that generation boundaries prevent unsound linking
- **O2:** Must validate generation boundaries at AssumeRole/PIVOT
- **O3 Claim 2:** Critical — must prove pre-reset UNSAT can't be "fixed" by post-reset
- **O3 Claim 3:** Must prove initializer mandatory for soundness

#### 8. Recommendation: **APPROVE**
**Justification:**
- Only model that correctly captures AWS AssumeRole/PIVOT semantics
- Generation boundary is the formal mechanism for "fresh session/principal"
- Mandatory initializer prevents silent misconfiguration
- Conservative: missing initializer → UNKNOWN (not silent failure)

#### 9. Essential: **YES** — without this, AssumeRole/PIVOT boundaries can't be modeled in produced state

---

### DECISION 5: RESET Target — KEY vs SCOPE

> **Proposed Rule:** RESET must specify `target`:
> - `target=SCOPE`: Resets all keys in the scope to a new generation
> - `target=KEY`: Resets exactly one key to a new generation (other keys carry)

#### 1. Simple Explanation
RESET can reset the whole scope (like AssumeRole resetting entire session) or just one key (like a network pivot resetting only SourceIp).

#### 2. Realistic Cloud Identity Example
```
SCOPE reset (AssumeRole):
  RESET(SESSION, SCOPE, initializer="new_session_attributes")
  → Entire new session: MFA, issuer, duration all reset

KEY reset (Network Pivot):
  RESET(REQUEST, KEY=aws:SourceIp, initializer="network_execution_origin")
  → Only SourceIp reset; UserAgent, CurrentTime unaffected
```

#### 3. If APPROVED
- Both targets supported with explicit declaration
- SCOPE reset = new generation for all keys in scope
- KEY reset = new generation for one key only

#### 4. If REVISED
- Could restrict to SCOPE-only (simpler but less expressive)
- Could restrict to KEY-only (more granular but verbose)
- Could infer target from initializer type

#### 5. If REJECTED
- RESET target undefined → ambiguous semantics

#### 6. Impact on SAT/UNSAT/UNKNOWN
- SCOPE reset: all keys in scope become new generation
- KEY reset: only specified key becomes new generation; others carry
- Affects which pre-reset constraints are severed

#### 7. Impact on O1/O2/O3
- **O2:** Must validate both target types carry correctly
- **O3:** SCOPE reset severs more constraints; KEY reset is more surgical

#### 8. Recommendation: **APPROVE**
**Justification:**
- AWS AssumeRole = SCOPE reset (entire session + principal)
- AWS Network Pivot = KEY reset (only SourceIp)
- Both needed for accurate modeling
- Explicit target prevents ambiguity

#### 9. Essential: **YES** — both patterns occur in real AWS scenarios

---

### DECISION 6: RESET Initializer Mandatory

> **Proposed Rule:** Every RESET record MUST include `attributes.initializer` specifying the source. If missing → UNKNOWN.

#### 1. Simple Explanation
RESET must say where the new generation gets its values. No default, no guessing.

#### 2. Realistic Cloud Identity Example
```
VALID:
  RESET(SESSION, SCOPE, initializer="new_session_attributes")

INVALID (→ UNKNOWN):
  RESET(SESSION, SCOPE)  // no initializer — where do values come from?
```

#### 3. If APPROVED
- Missing initializer → UNKNOWN (conservative)
- Valid initializers: "new_session_attributes", "target_role_attributes", "network_execution_origin", "caller_supplied_parameter", or accompanying SET

#### 4. If REVISED
- Could provide defaults (e.g., SCOPE reset defaults to "empty")
- Could allow initializer in `value` field instead of attributes

#### 5. If REJECTED
- RESET without initializer allowed → silent semantic gap

#### 6. Impact on SAT/UNSAT/UNKNOWN
- Missing initializer → UNKNOWN (never SAT/UNSAT)
- Prevents silent misconfiguration

#### 7. Impact on O1/O2/O3
- **O3 Claim 3:** Mandatory initializer is a soundness requirement
- **O1:** Must prove initializer is checked before evaluation

#### 8. Recommendation: **APPROVE**
**Justification:**
- Conservative: missing initializer → UNKNOWN (never silent failure)
- Makes data flow explicit and auditable
- Matches AWS: new session always has attributes from STS

#### 9. Essential: **YES** — soundness requirement for RESET

---

### DECISION 7: Explicit `scope` Field Required

> **Proposed Rule:** Every `ProducedStateModification` MUST include an explicit `scope: ContextScope` field. The current contract lacks this.

#### 1. Simple Explanation
Every produced modification must say which scope it targets. Key name alone is ambiguous (same key can exist in multiple scopes with different semantics).

#### 2. Realistic Cloud Identity Example
```
AMBIGUOUS WITHOUT SCOPE:
  key="aws:SourceIp" → REQUEST? or custom key in PRINCIPAL?

EXPLICIT:
  scope=REQUEST, key="aws:SourceIp"  // clear
  scope=PRINCIPAL, key="aws:SourceIp"  // different semantics!
```

#### 3. If APPROVED
- Schema change: add `scope: ContextScope` field
- RDCE validates scope/key against registry
- Cross-scope writes → UNKNOWN

#### 4. If REVISED
- Could infer scope from key registry (Option B)
- Would require maintaining canonical key registry

#### 5. If REJECTED
- Scope inferred from key → auditing impossible, silent cross-scope bugs

#### 6. Impact on SAT/UNSAT/UNKNOWN
- Cross-scope write → UNKNOWN
- Enables correct carry/reset behavior per scope

#### 8. Recommendation: **APPROVE**
**Justification:**
- Critical for O2 scope isolation
- Key alone is not a formal scope declaration
- Registry validation prevents silent cross-scope contamination

#### 9. Essential: **YES** — required for O2 scope isolation

---

### DECISION 8: Key Restrictions per Scope

> **Proposed Rule:** RDCE validates `(scope, key)` against a closed registry. Cross-scope writes → UNKNOWN.

#### 1. Simple Explanation
Each scope has a defined set of valid keys. Writing a session key into principal scope → UNKNOWN.

#### 2. Realistic Cloud Identity Example
```
VALID:
  SET(PRINCIPAL, aws:PrincipalTag/Department, "Security")
  SET(SESSION, aws:MultiFactorAuthPresent, "true")
  SET(REQUEST, aws:SourceIp, "10.0.0.0/8")
  SET(CONFIG, sts:ExternalId, "client-123")

INVALID (→ UNKNOWN):
  SET(PRINCIPAL, aws:SourceIp, "10.0.0.0/8")  // SourceIp is REQUEST
  SET(SESSION, aws:PrincipalTag/Dept, "Sec")  // PrincipalTag is PRINCIPAL
```

#### 3. If APPROVED
- Closed registry of valid (scope, key) pairs
- Cross-scope → UNKNOWN

#### 4. If REVISED
- Open registry (allow any key in any scope)
- Would require runtime scope inference

#### 8. Recommendation: **APPROVE**
**Justification:**
- Prevents silent cross-scope contamination
- Enables correct carry/reset per scope
- Registry can be extended as new keys are modeled

#### 9. Essential: **YES** — required for scope isolation

---

### DECISION 9: ABSENT vs UNCONSTRAINED Distinction

> **Proposed Rule:** Three distinct key states:
> - `PRESENT(value)` — key has concrete value
> - `ABSENT` (CLEARed) — key explicitly absent
> - `UNCONSTRAINED` — key never mentioned (free variable)
> 
> Missing-key rule for Safe Fragment:
> | Operator | PRESENT | ABSENT | UNCONSTRAINED |
> |----------|---------|--------|---------------|
> | Null(true) | UNSAT | SAT | SAT (vacuously) |
> | Null(false) | SAT | UNSAT | UNSAT |
> | StringEquals | set membership | UNKNOWN | UNKNOWN |
> | IpAddress | CIDR membership | UNKNOWN | UNKNOWN |
> | Bool | boolean match | UNKNOWN | UNKNOWN |

#### 1. Simple Explanation
Three distinct states for a key. CLEAR creates ABSENT (explicit absence). No predicate = UNCONSTRAINED (free variable). This distinction is critical for Null semantics.

#### 2. Realistic Cloud Identity Example
```
Hop 1: CLEAR(SESSION, MFA)
Hop 2: Null(SESSION, MFA, ["true"])      → SAT (ABSENT satisfies Null=true)
Hop 2: Null(SESSION, MFA, ["false"])     → UNSAT (ABSENT violates Null=false)
Hop 2: StringEquals(SESSION, MFA, ["x"]) → UNKNOWN (can't match on absent)
Hop 2: Bool(SESSION, MFA, ["true"])      → UNKNOWN (can't evaluate on absent)

Hop 1: (no MFA predicate, no CLEAR)
Hop 2: Null(SESSION, MFA, ["true"])      → SAT (UNCONSTRAINED = vacuously absent)
Hop 2: Null(SESSION, MFA, ["false"])     → UNSAT (UNCONSTRAINED can't satisfy Null=false)
```

#### 3. If APPROVED
- Three-state model formalized
- Missing-key rule table becomes normative
- CLEAR creates ABSENT; no predicate = UNCONSTRAINED

#### 4. If REVISED
- Could collapse ABSENT + UNCONSTRAINED (but breaks Null semantics)
- Could make StringEquals work on ABSENT (empty set = UNSAT)

#### 8. Recommendation: **APPROVE**
**Justification:**
- Only model that makes Null work correctly for both CLEARed and unconstrained keys
- Null(true) = "key absent" — satisfied by both ABSENT and UNCONSTRAINED
- Null(false) = "key present" — only PRESENT satisfies it
- Other operators on absent/unconstrained → UNKNOWN is conservative

#### 9. Essential: **YES** — required for Null soundness

---

### DECISION 10: Post-Transition Evaluation Order

> **Proposed Rule:** For hop `i`:
> 1. Incoming state `Σ_{i-1}` transformed by transition into hop `i` → `Σ_i^in`
> 2. Evaluate `RequiredContext(e_i)` against `Σ_i^in`
> 3. If feasible, apply produced modifications atomically → outgoing state `Σ_i`
> 4. `Σ_i` consumed only by later hops

#### 1. Simple Explanation
Produced state applies **after** checking current hop's requirements. You can't satisfy a requirement by producing the value in the same hop.

#### 2. Realistic Cloud Identity Example
```
Hop 1: Required: StringEquals(PRINCIPAL, Tag, ["A"])
       Produced: SET(PRINCIPAL, Tag, "B")

Hop 2: Required: StringEquals(PRINCIPAL, Tag, ["B"])

Result:
  Hop 1 evaluates against incoming Tag="A" → SAT
  Produced SET(Tag="B") applies to OUTGOING state
  Hop 2 receives Tag="B" → SAT
```

#### 3. If APPROVED
- Post-transition timing formally ratified
- Matches "produced context is caused by successful traversal"

#### 4. If REVISED
- Pre-transition timing (apply before checking) — would allow self-fulfilling requirements

#### 8. Recommendation: **APPROVE**
**Justification:**
- Causal soundness: produced = result of traversal, not prerequisite
- Matches AWS: AssumeRole produces new session AFTER trust policy evaluation
- Current RDCE implementation already does this

#### 9. Essential: **YES** — causal soundness requirement

---

### DECISION 11: RESET Initializer Source Specification

> **Proposed Rule:** Every RESET must specify `attributes.initializer` from a closed set:
> - `new_session_attributes` — SESSION on AssumeRole
> - `target_role_attributes` — PRINCIPAL on AssumeRole/IDENTITY_DERIVATION
> - `network_execution_origin` — REQUEST on PIVOT_TRANSITION
> - `caller_supplied_parameter` — CONFIG
> - Or accompanying SET provides the value

#### 1. Simple Explanation
The initializer says exactly where the new generation's values come from. Closed set prevents ambiguity.

#### 2. Realistic Cloud Identity Example
```
RESET(SESSION, SCOPE, initializer="new_session_attributes")
  → STS mints brand new session with its own attributes

RESET(PRINCIPAL, SCOPE, initializer="target_role_attributes")
  → Role's static attached tags become new principal

RESET(REQUEST, KEY=aws:SourceIp, initializer="network_execution_origin")
  → Pivot host's internal IP becomes new request origin
```

#### 8. Recommendation: **APPROVE**
**Justification:**
- Closed set makes data flow auditable
- Matches AWS service semantics exactly
- Prevents "magic" values appearing without source

#### 9. Essential: **YES** — required for RESET soundness

---

### DECISION 12: Built-in Boundaries vs Explicit RESET

> **Proposed Model:** 
> - AssumeRole edge type **intrinsically** creates SESSION/PRINCIPAL generation boundaries
> - PIVOT_TRANSITION **intrinsically** creates REQUEST generation boundary for SourceIp
> - Produced SET provides initialization for new generations
> - Explicit RESET records reserved for non-built-in reset events
> - Explicit RESET on built-in boundary → UNKNOWN

#### 1. Simple Explanation
AssumeRole and PIVOT already mean "new generation." Explicit RESET is for other reset events. Don't double-reset.

#### 2. Realistic Cloud Identity Example
```
Hop 1 (AssumeRole):
  // Intrinsic boundaries: SESSION reset, PRINCIPAL reset
  Produced: SET(SESSION, MFA, "false")  // initializes new session
  Produced: SET(PRINCIPAL, Dept, "Sec")  // initializes new principal

EXPLICIT RESET ON ASSUMEROLE (→ UNKNOWN):
  RESET(SESSION, SCOPE, ...)  // redundant with intrinsic boundary
```

#### 8. Recommendation: **APPROVE**
**Justification:**
- Avoids hybrid implicit/explicit confusion
- AssumeRole/PIVOT semantics are the boundary definitions
- Explicit RESET for custom reset events only

#### 9. Essential: **YES** — prevents double-reset ambiguity

---

### DECISION 13: Duplicate Write Conflict → UNKNOWN

> **Proposed Rule:** Conflicting modifications to same `(scope, key)` same hop → UNKNOWN:
> - Multiple SET → UNKNOWN
> - SET + CLEAR → UNKNOWN
> - SET + RESET → UNKNOWN (unless RESET.target=KEY and SET provides initializer)
> - Multiple CLEAR → idempotent
> - Multiple RESET → UNKNOWN

#### 1. Simple Explanation
If you write to the same key twice in one hop ambiguously, evaluator says UNKNOWN rather than guessing.

#### 2. Realistic Cloud Identity Example
```
CONFLICT (→ UNKNOWN):
  SET(PRINCIPAL, Dept, "A")
  SET(PRINCIPAL, Dept, "B")

CONFLICT (→ UNKNOWN):
  SET(PRINCIPAL, Dept, "A")
  CLEAR(PRINCIPAL, Dept)

OK (idempotent):
  CLEAR(PRINCIPAL, Dept)
  CLEAR(PRINCIPAL, Dept)
```

#### 8. Recommendation: **APPROVE**
**Justification:**
- Deterministic ordering would be arbitrary
- UNKNOWN forces modeler to resolve explicitly
- Consistent with conservative contract

#### 9. Essential: **YES** — prevents silent misconfiguration

---

### DECISION 14: CLEAR/RESET Carry Behavior

> **Proposed Rule:**
> - CLEAR: ABSENT carries across standard actions (STD/PIVOT) like any value. At AssumeRole/IDENTITY_DERIVATION, scope reset takes precedence.
> - RESET: New generation persists until next RESET or built-in boundary (AssumeRole for SESSION/PRINCIPAL, PIVOT for REQUEST).

#### 1. Simple Explanation
ABSENT is a value that carries like any other. RESET creates a generation that lasts until the next reset or built-in boundary.

#### 2. Realistic Cloud Identity Example
```
CLEAR carry:
  Hop 1: CLEAR(SESSION, MFA)
  Hop 2 (Std): MFA still ABSENT (carried)
  Hop 3 (AssumeRole): SESSION reset → ABSENT cleared, new generation

RESET lifetime:
  Hop 1: RESET(SESSION, SCOPE, initializer="new_session")
  Hop 2 (Std): New session generation carried
  Hop 3 (AssumeRole): SESSION reset again → another new generation
```

#### 8. Recommendation: **APPROVE**
**Justification:**
- Consistent with O2 carry rules
- ABSENT is a first-class state value
- RESET generation naturally bounded by next reset/boundary

#### 9. Essential: **YES** — required for O2/O3 compliance

---

### DECISION 15: RESET Blocks EQUAL/Static-Origin

> **Proposed Rule:** EQUAL/static-origin constraints **cannot link pre-reset and post-reset values** across a RESET generation boundary. Different generations = different variables.

#### 1. Simple Explanation
RESET creates a hard boundary. EQUAL(static-origin) can't jump across it.

#### 2. Realistic Cloud Identity Example
```
Hop 1: IpAddress(REQUEST, ["10.0.0.0/8"])
Hop 2 (AssumeRole): RESET(REQUEST, SCOPE, initializer="network_execution_origin")
                    SET(REQUEST, "10.1.0.0/16")
Hop 3: EQUAL(REQUEST, Hop 1, Hop 3)  // Links Hop 1 and Hop 3 SourceIp

Result: UNKNOWN (different generations)
- EQUAL cannot link Hop 1 (pre-reset) with Hop 3 (post-reset)
```

#### 8. Recommendation: **APPROVE**
**Justification:**
- Prevents unsound linking across generation boundaries
- Critical for O3 monotonicity (pre-reset UNSAT can't be fixed post-reset)
- Matches AWS: AssumeRole breaks IP continuity

#### 9. Essential: **YES** — required for O3 Claim 2

---

### DECISION 16: CONFIG RESET = UNKNOWN

> **Proposed Rule:** RESET on CONFIG scope → UNKNOWN. CONFIG is hop-local, no generation concept.

#### 1. Simple Explanation
CONFIG is per-hop parameters (like ExternalId). No carry, no generations, so RESET makes no sense.

#### 8. Recommendation: **APPROVE**
**Justification:**
- CONFIG has no carry semantics (verified in O2)
- RESET implies generation — CONFIG has none
- Consistent with O2 scope model

#### 9. Essential: **YES** — prevents semantic nonsense

---

### DECISION 17: Witness Construction for CLEAR/RESET

> **Proposed Rule:**
> - SET: Witness includes SET value
> - CLEAR: Key **excluded** from witness (ABSENT); Null=true verified against absence
> - RESET: Witness shows post-reset values (from SET initializer); pre-reset values not shown

#### 1. Simple Explanation
Witness reflects what the state actually looks like after modifications. ABSENT keys don't appear.

#### 2. Realistic Cloud Identity Example
```
Hop 1: CLEAR(SESSION, MFA)
Hop 2: Null(SESSION, MFA, ["true"])
       StringEquals(SESSION, Issuer, ["role/A"])

Witness:
  { "hop_2_Issuer": "role/A" }
  // MFA absent from witness
  // Null=true verified against absence internally
```

#### 8. Recommendation: **APPROVE**
**Justification:**
- Witness reflects actual satisfying assignment
- ABSENT keys don't have values to show
- Pre-reset values irrelevant to current satisfaction

#### 9. Essential: **YES** — required for contract compliance (witness required for SAT)

---

## CONFLICTS WITH EXISTING CONTRACT

| Proposal | Existing Contract | Conflict | Resolution |
|----------|-------------------|----------|------------|
| Explicit `scope` field | Contract §2.1 lacks `scope` field | **YES** — schema change needed | Proposal adds field; contract must be updated |
| RESET initializer mandatory | Contract doesn't specify RESET semantics | **NO** — contract is silent | Proposal fills gap |
| Key restrictions per scope | Contract §3.1 lists valid keys per operator | **NO** — consistent | Proposal formalizes as registry |
| Post-transition timing | Design Gate §4.1 proposes this | **NO** — consistent | Proposal ratifies |
| ABSENT vs UNCONSTRAINED | Contract doesn't distinguish | **YES** — new concept | Proposal adds formal state |
| CLEAR/RESET operations | Contract declares them but no semantics | **YES** — fills gap | Proposal provides semantics |

---

## COMPACT DECISION TABLE FOR ANNOTATION

| # | Decision Point | Proposed Rule Summary | Your Vote<br>(✅/✏️/❌) | Notes / Alternative |
|---|----------------|----------------------|------------------------|---------------------|
| 1 | SET semantics | Post-transition, explicit scope, key-local | | Confirm current impl |
| 2 | CLEAR = ABSENT marker | Key-local, explicit absence | | |
| 3 | CLEAR + Null | CLEAR+Null=true→SAT; CLEAR+Null=false→UNSAT; others→UNKNOWN | | |
| 4 | RESET = generation boundary | New generation, mandatory initializer | | |
| 5 | RESET target | KEY vs SCOPE explicit | | |
| 6 | RESET initializer mandatory | Missing → UNKNOWN | | |
| 7 | Explicit `scope` field | Add to schema, validate registry | | |
| 8 | Key restrictions per scope | Closed registry, cross-scope→UNKNOWN | | |
| 9 | ABSENT vs UNCONSTRAINED | Three-state model with missing-key table | | |
| 10 | Post-transition order | Requirements checked before produced applied | | |
| 11 | RESET initializer sources | Closed enum in attributes.initializer | | |
| 12 | Built-in boundaries | AssumeRole/PIVOT intrinsic; explicit RESET separate | | |
| 13 | Duplicate write conflict | Conflicting same key → UNKNOWN | | |
| 14 | CLEAR/RESET carry | ABSENT carries; RESET generation until next reset | | |
| 15 | RESET blocks EQUAL | Generation boundary severs linkage | | |
| 16 | CONFIG RESET = UNKNOWN | No generations for CONFIG | | |
| 17 | Witness construction | CLEAR excluded; RESET shows post-reset only | | |

---

## YOUR ANNOTATION INSTRUCTIONS

1. **Copy the table above** into your response
2. **Mark each row** with:
   - ✅ **APPROVE** — accept as proposed
   - ✏️ **REVISE** — accept concept but change specifics (provide alternative in Notes)
   - ❌ **REJECT** — reject; keep current UNKNOWN behavior
3. **Add any alternative semantics** in the Notes column
4. **Return annotated table** — I will then update the contract and implement

---

## SCIENTIFIC DEFENSIBILITY CHECKLIST

Before finalizing, verify each APPROVED decision satisfies:

- [ ] **Soundness:** Does not enable false SAT/UNSAT
- [ ] **Conservativeness:** Returns UNKNOWN when semantics uncertain
- [ ] **AWS fidelity:** Matches actual IAM/STS behavior
- [ ] **Formal consistency:** No contradictions with O1/O2/O3
- [ ] **Implementation feasibility:** Can be coded in RDCE without major refactor
- [ ] **Testability:** Regression tests can be written
- [ ] **Backward compatibility:** SET behavior unchanged

---

*End of Review Guide. Awaiting your annotated decision table.*