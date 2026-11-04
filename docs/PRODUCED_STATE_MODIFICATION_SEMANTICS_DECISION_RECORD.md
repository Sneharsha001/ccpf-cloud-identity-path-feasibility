# ProducedStateModification Semantics — Decision Record

**Status:** PROPOSED / RESEARCHER DECISION REQUIRED  
**Date:** 2026-11-01  
**Normative status:** This document does not amend or supersede `CCPF_EVALUATOR_CONTRACT.md`.  
**Implementation status:** RDCE supports `SET` only. `CLEAR`, `RESET`, and unknown operations return `UNKNOWN`.

## 1. Purpose

The evaluator contract exposes `ProducedStateModification.operation` with the values `SET`, `CLEAR`, and `RESET`, but it does not define enough information to interpret all three operations soundly. The current RDCE previously ingested every record as a value assignment, regardless of `operation`. That silent interpretation has been removed. This record identifies the gaps and proposes a decision-ready semantic model without changing production behavior.

## 2. Source-backed findings

### 2.1 Evaluator contract

`docs/CCPF_EVALUATOR_CONTRACT.md` §2.1 defines:

```python
@dataclass(frozen=True)
class ProducedStateModification:
    key: str
    operation: str  # "SET", "CLEAR", "RESET"
    value: str
    attributes: Dict[str, Any] = field(default_factory=dict)
    description: Optional[str] = None
```

The record has no explicit `ContextScope`, target scope, target lifetime, reset generation, or operation-specific payload schema. `value` is mandatory even for `CLEAR` and `RESET`; no sentinel or rule explains whether it is ignored or meaningful for those operations. `attributes` is untyped beyond `Dict[str, Any]` and has no operation-specific semantics in the contract.

### 2.2 Existing transition design

`docs/CCPF_PATH_LEVEL_INTEGRATION_DESIGN.md` §5.1–§5.2 states:

- REQUEST `aws:SourceIp` is EQUAL under `static_origin_assumption: True`, and its origin may change when reset by a produced modification.
- SESSION values persist until a `ProducedStateModification` with `operation: "RESET"` is encountered (TR-2).
- PRINCIPAL values persist until a PIVOT_TRANSITION produced modification resets `active_principal` (TR-4).
- CONFIG values are not inherited across hops (TR-3).

However, this section does not define which key or scope a RESET targets, whether a single RESET resets one variable or the entire scope, what value/state follows the reset, or whether a reset record applies before or after the current hop's requirements.

### 2.3 Formal state-transition design

`docs/CCPF_FORMAL_DESIGN_GATE.md` §4.1 describes an `sts:AssumeRole` identity pivot as resetting SESSION and PRINCIPAL scopes and producing a new session plus target-role principal attributes. This is broader than a simple key-level reset and does not specify how an individual `ProducedStateModification` encodes the new session or the target role's attributes.

The design gate also defines produced context as state modifications caused by successful traversal and represents the next context state through a transition function. It does not give an operation-by-operation state transformer for SET, CLEAR, and RESET.

### 2.4 Current implementation

`research/ccpf/rdce.py` prevalidates produced records before context-store construction. It accepts only `SET`, requires a non-empty string key and string value, and returns `UNKNOWN` for `CLEAR`, `RESET`, unknown operations, or invalid key/value shapes. Valid SET records are then ingested into the produced-state store. This is a deliberately restricted supported fragment, not full implementation of all operation names in the data model.

## 3. Unresolved semantic questions

| Question | Why it matters | Current status |
|---|---|---|
| What scope does a modification target? | A key alone is not a formal scope declaration; scope changes its carry/reset behavior. | OPEN |
| Is CLEAR key-local or scope-wide? | Clearing one attribute and clearing a whole session/principal context are different state transitions. | OPEN |
| Is RESET key-local or scope-wide? | TR-2 suggests SESSION-wide behavior; TR-4 describes active-principal pivot behavior. | OPEN |
| What does a cleared variable mean? | It may be absent, unconstrained, unknown, or rebound to a fresh value. These are not equivalent, especially for `Null`. | OPEN |
| What does a reset variable become? | A fresh session/principal/origin may require values from a role, host, caller, or new request. | OPEN |
| When does the modification take effect? | Requirements on the current hop may use incoming state, while produced state should affect successor hops. | OPEN |
| How do simultaneous modifications compose? | Multiple writes to the same key can be conflicting or order-dependent. | OPEN |
| How does RESET interact with built-in AssumeRole/PIVOT transitions? | Duplicate or differently ordered resets can change the meaning of a path. | OPEN |
| What is the role of `value` and `attributes` per operation? | Mandatory string `value` is not naturally meaningful for a scope reset; arbitrary attributes are not a safe substitute for a schema. | OPEN |

## 4. Proposed normative model for review (not yet approved)

The following is a conservative, implementable candidate. It must be reviewed and accepted as a research-contract decision before implementation.

### 4.1 Evaluation order

For hop `i`, distinguish incoming state from produced successor state:

1. Evaluate `RequiredContext(e_i)` against the incoming context `Σ_{i-1}` transformed by the transition into hop `i`.
2. If the hop is feasible under the supported model, apply the hop's produced modifications atomically.
3. The result is the outgoing state `Σ_i`, consumed only by later hops.
4. A produced modification on hop `i` must not retroactively change the requirements already evaluated for hop `i`.

This matches the design-gate statement that produced context is caused by successful traversal, while making the current-hop/successor-hop boundary explicit.

### 4.2 SET

`SET(scope, key, value)` binds exactly one key in exactly one declared scope to the supplied typed value for the outgoing state. The value must satisfy the scope/key's declared grammar. A scope/key mismatch, unsupported value type, or invalid value returns UNKNOWN. SET is the only currently implemented operation; the present RDCE implementation accepts its existing string-valued fragment.

### 4.3 CLEAR

Candidate meaning: `CLEAR(scope, key)` marks exactly one key as **ABSENT** in the outgoing state. It does not mean an arbitrary unconstrained value, a contradiction, or UNKNOWN by itself. The formal state must distinguish at least `PRESENT(value)` from `ABSENT`; `UNKNOWN` remains a separate evaluator verdict/state. Predicate behavior over ABSENT must be defined by the supported operator semantics. In particular, `Null` must test presence explicitly; other operators must follow a documented missing-key rule or return UNKNOWN if that rule is outside the supported fragment.

CLEAR should not erase unrelated keys in the same scope. A scope-wide clear should be a separate, explicitly named operation if the project needs one.

### 4.4 RESET

Candidate meaning: RESET starts a new **generation** of a declared scope or a single declared key, rather than merely deleting a value. The record must explicitly identify whether the reset target is a key or a whole scope and identify the generation's source/initializer. Examples include:

- SESSION reset on AssumeRole, followed by initialization from the newly created session attributes.
- PRINCIPAL reset on identity pivot, followed by initialization from the target role's principal attributes.
- REQUEST reset on a network pivot, followed by initialization from the newly established execution origin.

A RESET without a defined target, scope, reset trigger, and initialization source must return UNKNOWN. A generation change must prevent equality constraints from accidentally linking pre-reset and post-reset values.

### 4.5 Atomicity and duplicate writes

All produced modifications for a hop should be validated before any are applied. Conflicting modifications to the same `(scope, key)` in one hop should return UNKNOWN unless the contract explicitly adopts and tests a deterministic ordering rule. No partially applied produced-state store may escape on malformed input.

### 4.6 Built-in transitions versus explicit modifications

The contract should decide whether AssumeRole and PIVOT_TRANSITION intrinsically create scope generations, with `ProducedStateModification` carrying only the new produced values, or whether those transitions require explicit RESET records. Avoid a hybrid in which the same scope is reset implicitly and explicitly with different ordering. The simpler proposed model is: the transition establishes the generation boundary; produced SET records initialize values in the new generation; explicit RESET is reserved for a separately specified reset event.

## 5. Required schema decision

Before implementing CLEAR/RESET, choose one of these schema approaches:

**Option A — Explicit scope field (preferred for auditability):** add `scope: ContextScope` and a typed operation-specific payload. RESET additionally specifies target (`KEY` or `SCOPE`) and initializer/source. CLEAR requires no value. SET requires a validated value.

**Option B — Canonical key registry:** infer scope from a closed, versioned key registry and define operation-specific payload schemas. Unknown keys or ambiguous key mappings return UNKNOWN. This avoids duplicating scope in records but makes registry completeness critical.

Do not use the current untyped `attributes` dictionary as an undocumented control channel.

## 6. Minimum acceptance tests before enabling these operations

1. SET affects the successor hop but not the current hop's requirements.
2. CLEAR makes exactly one key absent; unrelated keys remain unchanged.
3. `Null` detects an absent key correctly.
4. Non-Null predicates over absent keys follow the documented missing-key semantics.
5. SESSION RESET creates a new generation; pre-reset session values do not carry forward.
6. AssumeRole creates exactly one SESSION and PRINCIPAL generation boundary.
7. Target-role principal tags initialize the new PRINCIPAL generation.
8. Network pivot REQUEST reset uses an explicit produced origin and cannot be confused with StaticOrigin.
9. CONFIG remains hop-local and does not require a produced reset.
10. Conflicting duplicate modifications are rejected conservatively.
11. Unsupported scopes, keys, payload shapes, and initializer sources return UNKNOWN.
12. Property-based transition tests compare the implementation to a small reference state machine.

## 7. O3 Claim 3 consequences

Until these semantics are accepted and implemented:

- The proof domain must explicitly restrict produced operations to SET.
- I1-P must state the SET-only precondition.
- I2 (store/constraint monotonicity) cannot claim correctness for the declared but unsupported CLEAR/RESET operations.
- I3 (UNSAT soundness) must show that all UNSAT branches are valid within the SET-only supported fragment.
- I4 (UNKNOWN conservativeness) must show that malformed/unsupported operation records cannot produce SAT or UNSAT.
- O3 Claim 3 remains OPEN, and Mode B remains disabled and unauthorized.

## 8. Recommended decision

Adopt **Option A (explicit scope plus typed operation-specific payload)** if the research prioritizes transparent formal semantics and auditability. Adopt the evaluation order in §4.1, key-local CLEAR in §4.3, generation-aware RESET in §4.4, atomic duplicate-write rejection in §4.5, and intrinsic scope-boundary handling for AssumeRole/PIVOT as described in §4.6.

This is a recommendation for researcher review, not a claim that the current approved contract already says so. Until an explicit approval updates the normative contract, keep the existing RDCE fail-closed guard: SET only; CLEAR/RESET => UNKNOWN.
