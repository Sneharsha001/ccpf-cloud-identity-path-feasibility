# CCPF Config Input Semantics

**Date:** 2026-11-02  
**Status:** NORMATIVE SPECIFICATION — AWAITING FINAL APPROVAL  
**Normative Authority:** This document amends `CCPF_EVALUATOR_CONTRACT.md` §2.1 and §4.  

---

## 1. Problem Statement

The original `CCPF_EVALUATOR_CONTRACT.md` §2.1 defines `ContextPredicate.values` as "Literal comparison values" for context requirements. However, it does not distinguish between:

- **Expected comparison values** — the values specified in `ContextPredicate.values` that the caller-supplied value must match
- **Actual caller-supplied CONFIG values** — the values actually provided by the caller in the API request
- **Missing caller-supplied values** — no value provided by the caller for a given CONFIG key
- **Invalid values** — values that fail validation (wrong type, malformed, etc.)

This document defines a separate, typed per-hop caller-input representation that makes these distinctions explicit.

---

## 2. Per-Hop Caller Input Representation

### 2.1 Data Structures

```python
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

class ConfigInputStatus(str, Enum):
    """Status of a caller-supplied CONFIG value for a given hop."""
    PRESENT = "present"          # Caller provided a value
    MISSING = "missing"          # No value supplied by caller
    INVALID = "invalid"          # Value provided but fails validation

@dataclass(frozen=True)
class CallerConfigInput:
    """Actual caller-supplied CONFIG value for a single hop."""
    key: str                          # e.g., "sts:ExternalId"
    status: ConfigInputStatus
    value: Optional[str] = None       # Actual value if PRESENT
    validation_error: Optional[str] = None  # Error details if INVALID

@dataclass(frozen=True)
class HopCallerInputs:
    """All caller-supplied CONFIG inputs for a single hop."""
    hop: int
    inputs: Dict[str, CallerConfigInput]  # key -> CallerConfigInput
```

### 2.2 Input Bundle Extension

The `PathEvaluationInput` is extended with a per-hop caller-input mapping:

```python
@dataclass(frozen=True)
class PathEvaluationInput:
    path_id: str
    hops: List[HopContextSpec]
    transition_constraints: List[TransitionRelation] = field(default_factory=list)
    scenario_assumptions: Dict[str, Any] = field(default_factory=dict)
    # NEW: Per-hop caller-supplied CONFIG inputs
    caller_config_inputs: Dict[int, HopCallerInputs] = field(default_factory=dict)
```

---

## 3. CONFIG Evaluation Semantics

### 3.1 Distinction: Requirements vs. Actuals

| Concept | Representation | Purpose |
|---------|----------------|---------|
| **Expected values** | `ContextPredicate.values` in `required_context` | What the policy requires (e.g., `["client-123"]`) |
| **Actual caller input** | `HopCallerInputs.inputs[key].value` | What the caller actually supplied |
| **Input status** | `CallerConfigInput.status` | `PRESENT` / `MISSING` / `INVALID` |

### 3.2 CONFIG Requirement Evaluation

For each `ContextPredicate` with `scope == CONFIG` in `RequiredContext(e_i)`:

1. **Look up caller input:** `input = hop_caller_inputs[hop].inputs.get(predicate.key)`
2. **If input missing or status != PRESENT:** → `UNKNOWN` (cannot verify requirement)
3. **If status == INVALID:** → `UNKNOWN` (cannot validate against malformed input)
3. **If status == PRESENT:** Evaluate `predicate.operator(input.value, predicate.values)`:
   - `StringEquals`: `input.value in predicate.values`
   - Other operators: per their semantics

### 3.3 CONFIG Evaluation Rules

| Caller Input Status | Evaluation Result |
|---------------------|-------------------|
| `MISSING` | `UNKNOWN` — cannot verify requirement |
| `INVALID` | `UNKNOWN` — cannot validate against malformed input |
| `PRESENT` + matches predicate | `SAT` (for that predicate) |
| `PRESENT` + does not match predicate | `UNSAT` |

**Never return `SAT` or `UNSAT` when the caller input is `MISSING` or `INVALID`.** Return `UNKNOWN` with appropriate rationale.

---

## 4. Evaluation Sequence (Corrected)

For each hop `i` in the path:

```python
def evaluate_hop(i: int, Σ_in: State, hop: HopContextSpec, 
                 transitions: List[TransitionRelation],
                 caller_inputs: HopCallerInputs) -> State:
    
    # 1. Establish incoming state from previous hop (after transition)
    Σ_in = apply_transition(Σ_in, transitions, i)
    
    # 2. LOAD actual caller-supplied CONFIG parameters for this hop
    hop_caller_config = caller_inputs.get(i, HopCallerInputs(hop=i, inputs={}))
    
    # 3. APPLY the incoming transition (assume role, pivot, etc.)
    Σ_in = apply_transition(Σ_in, transitions, i)
    
    # 4. EVALUATE RequiredContext against complete incoming context
    #    This includes merging hop_caller_config into Σ_in's CONFIG store
    Σ_complete = merge_caller_config(Σ_in, hop_caller_config)
    
    if not check_required(hop.required_context, Σ_complete):
        return EvaluationResult(status=UNSAT/UNKNOWN, ...)
    
    # 5. ATOMICALLY apply produced modifications to outgoing state
    Σ_out = apply_produced(Σ_complete, hop.produced_context)
    
    return Σ_out
```

### 4.1 Caller Config Merge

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

---

## 5. CONFIG Hop-Local Semantics (Preserved)

| Property | Behavior |
|----------|----------|
| **Carry to next hop** | Never — CONFIG is strictly hop-local |
| **Carry across AssumeRole** | No — fresh per hop |
| **Carry across PIVOT** | No — fresh per hop |
| **Carry across IDENTITY_DERIVATION** | No — fresh per hop |
| **RESET(CONFIG, ...)** | → `UNKNOWN` (no generation concept) |
| **Produced SET on CONFIG** | Allowed (hop-local fact) but does not carry |

---

## 6. Required Regression Tests

| Test Case | Expected Result |
|-----------|-----------------|
| Actual ExternalId matches required value | `SAT` |
| Actual ExternalId conflicts with required value | `UNSAT` |
| Missing caller-supplied ExternalId | `UNKNOWN` (rationale: "missing caller config") |
| Invalid caller-supplied value (malformed) | `UNKNOWN` (rationale: "invalid caller config") |
| Hop 1: ExternalId="A", Hop 2: ExternalId="B" | Both evaluated independently (hop-local) |
| No CONFIG carry from Hop 1 to Hop 2 | Verified — Hop 2 CONFIG store is fresh |

---

## 7. Integration with Existing Structures

### 7.1 HopContextSpec Extension

```python
@dataclass(frozen=True)
class HopContextSpec:
    hop: int
    edge_type: str
    src_node_id: str
    dst_node_id: str
    required_context: List[ContextPredicate] = field(default_factory=list)
    produced_context: List[ProducedStateModification] = field(default_factory=list)
    # NEW: Optional caller-supplied CONFIG inputs for this hop
    caller_config_inputs: Optional[HopCallerInputs] = None
```

### 7.2 ProducedStateModification on CONFIG

`ProducedStateModification` with `scope=CONFIG` is **permitted** but creates only a **hop-local fact** in the current hop's evaluation. It **does not carry** to successor hops. This allows the evaluator to record facts like "caller supplied ExternalId=X" within the hop's evaluation without implying cross-hop persistence.

---

## 8. Backward Compatibility

- Existing fixtures without `caller_config_inputs` are treated as having **no caller-supplied CONFIG values** → all CONFIG predicates evaluate to `UNKNOWN`
- This preserves the existing CE5 baseline behavior (no constraints → UNKNOWN)
- Existing `ProducedStateModification` on CONFIG remains valid but is explicitly hop-local

---

*End of Specification*