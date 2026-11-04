# Phase 6: Architecture and Algorithms

**Date:** 2026-11-04  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`

---

## 1. Overall Architecture

### 1.1 System Overview

```
+---------------------------------------------------------------+
|                    ARF-RT Attack-Path Engine                  |
+---------------------------------------------------------------+
|  +-------------+    +-------------+    +---------------------+ |
|  |   Ingest    |--->|  Best-First |--->|  CCPF Feasibility   | |
|  |  (Graph,    |    |  Search     |    |  Evaluator (RDCE)   | |
|  |  Constraints)|    |  (EIG, Q8)  |    |  (Mode A: Passive)  | |
|  +-------------+    +-------------+    +---------------------+ |
|         |                  |                    |              |
|         v                  v                    v              |
|  +-----------------------------------------------------------+ |
|  |              Temporal Evaluator (TC1-TC5)                 | |
|  +-----------------------------------------------------------+ |
+---------------------------------------------------------------+
```

### 1.2 Component Interaction

| Component | Role | Interface |
|-----------|------|-----------|
| `arf_rt/engine/paths.py` | Best-First Search with Q8 scoring | Calls CCPF via bridge |
| `arf_rt/ccpf_bridge.py` | Mode A integration layer | `evaluate_candidate_hop()`, `annotate_paths_feasibility()` |
| `research/ccpf/rdce.py` | CSP feasibility evaluator | `RestrictedDeterministicConstraintEvaluator.evaluate()` |
| `arf_rt/temporal/evaluator.py` | Temporal TC1-TC5 evaluation | Independent; orthogonal to CCPF |

---

## 2. Processing Pipeline

### 2.1 Ingestion Pipeline

```
Input (Scenario JSON)
        |
        v
+-----------------------------------+
|  Scenario Ingestion (arf_rt/      |
|  adapters/replay.py, seed_json.py)|
+-----------------------------------+
        |
        v
+-----------------------------------+
|  Constraint Extraction & Correlation |
|  (arf_rt/engine/correlation.py)     |
+-----------------------------------+
        |
        v
+-----------------------------------+
|  SQLite Storage (constraints,     |
|  edges)                            |
+-----------------------------------+
```

### 2.2 Search Pipeline (with CCPF)

```
Best-First Search Queue (heapq)
        |
        v
+-----------------------------------+
|  Pop Partial Path (p_worst_q8     |
|  order)                            |
+-----------------------------------+
        |
        v
+-----------------------------------+
|  Expand: Generate Child Paths     |
+-----------------------------------+
        |
        v
+-----------------------------------+
|  CCPF Evaluation (per candidate)  |
|  (arf_rt/ccpf_bridge.py)          |
+-----------------------------------+
        |
        v
+-----------------------------------+
|  Feasibility Factor F in {0.0, 1.0} |
|  (SAT/UNKNOWN->1.0, UNSAT->0.0)    |
+-----------------------------------+
        |
        v
+-----------------------------------+
|  Update p_worst_q8 with F factor  |
+-----------------------------------+
        |
        v
+-----------------------------------+
|  Push to Queue (if not UNSAT)      |
+-----------------------------------+
```

### 2.3 Post-Search Annotation

```
Top-K Paths Found
        |
        v
+-----------------------------------+
|  annotate_paths_feasibility()     |
|  (Full path CSP evaluation)        |
+-----------------------------------+
        |
        v
+-----------------------------------+
|  PathEvaluationResult per path    |
|  (SAT/UNSAT/UNKNOWN + witness)    |
+-----------------------------------+
```

---

## 3. CCPF Evaluator Architecture

### 3.1 Class Hierarchy

```
RestrictedDeterministicConstraintEvaluator
    |
    |-- __init__(no_lifecycle, no_clear, no_reset, no_generation)
    |
    |-- evaluate(input_data: PathEvaluationInput) -> PathEvaluationResult
    |
    |-- _apply_key_reset(...)
    |-- _apply_scope_reset(...)
    |
    |-- _normalize_reset_metadata(metadata) -> ResetMetadata
    |
    |-- (internal stores per hop):
        |-- hop_principal_keys[hop_num]
        |-- hop_session_keys[hop_num]
        |-- hop_request_keys[hop_num]
        |-- hop_config_keys[hop_num]
        |-- hop_session_bool_domains[hop_num]
        |-- hop_allowed_cidrs[hop_num]
        |-- hop_denied_cidrs[hop_num]
        |-- hop_null_assertions[hop_num]
        |-- produced_state[hop_num]
        |-- produced_attrs[hop_num]
        |-- reset_session_keys[hop_num]
        |-- diag metadata
```

### 3.2 Key Data Structures

| Structure | Type | Purpose |
|-----------|------|---------|
| `hop_principal_keys` | `Dict[int, Dict[str, KeyStatus]]` | Principal-scoped keys per hop |
| `hop_session_keys` | `Dict[int, Dict[str, KeyStatus]]` | Session-scoped keys per hop |
| `hop_request_keys` | `Dict[int, Dict[str, KeyStatus]]` | Request-scoped keys per hop |
| `hop_config_keys` | `Dict[int, Dict[str, KeyStatus]]` | Config-scoped keys per hop |
| `hop_session_bool_domains` | `Dict[int, Dict[str, Set[bool]]]` | Bool domains per hop |
| `hop_allowed_cidrs` | `Dict[int, List[IPNetwork]]` | Allowed CIDRs per hop |
| `hop_denied_cidrs` | `Dict[int, List[IPNetwork]]` | Denied CIDRs per hop |
| `hop_null_assertions` | `Dict[int, Dict[str, bool]]` | Null assertions per hop |
| `produced_state` | `Dict[int, Dict[str, Any]]` | Produced values per hop |
| `produced_attrs` | `Dict[int, Dict[str, Any]]` | Produced attributes per hop |
| `reset_session_keys` | `Dict[int, Dict[str, str]]` | RESET session keys for AssumeRole carry-over |

---

## 3. Core Algorithms

### 3.1 Constraint Evaluation (Per Hop)

```
EvaluateHop(hop_num):
    # 1. Frame/Carry from previous hop
    if hop_num > 1:
        if no_lifecycle:
            # All scopes fresh
            clear_all_stores()
        elif is_assume_role_boundary(prev_hop):
            # AssumeRole boundary
            carry_relevant_session_keys()
            reset_principal_and_config()
        else:
            # Standard action: full carry-over
            carry_all_scopes()
    
    # 2. Apply Transition Constraints
    for trans in transitions where trans.to_hop == hop_num:
        if trans.relation_type == "EQUAL":
            apply_equality(trans.variable)
        elif trans.relation_type == "PIVOT_TRANSITION":
            apply_pivot_rebind()
        elif trans.relation_type in ["IDENTITY_DERIVATION", "ROLE_ASSUMPTION"]:
            apply_identity_derivation(trans.variable)
    
    # 3. Evaluate Required Context Predicates
    for pred in hop.required_context:
        if pred.operator == "IpAddress":
            evaluate_cidr(pred)
        elif pred.operator == "NotIpAddress":
            evaluate_not_cidr(pred)
        elif pred.operator in ["StringEquals", "StringLike"]:
            evaluate_string_equals(pred)
        elif pred.operator == "Bool":
            evaluate_bool(pred)
        elif pred.operator == "Null":
            evaluate_null(pred)
        else:
            return UNKNOWN("Unsupported operator")
    
    # 4. Apply Produced Context
    for prod in hop.produced_context:
        if prod.operation == "SET":
            apply_set(prod)
        elif prod.operation == "CLEAR":
            if not no_clear: apply_clear(prod)
        elif prod.operation == "RESET":
            if not no_reset: apply_reset(prod)
    
    # 5. Post-Hop Commutativity Check
    verify_null_commutativity()
    verify_bool_commutativity()
    
    return CONTINUE
```

### 3.2 CIDR Evaluation

```
evaluate_cidr(pred: ContextPredicate):
    # Parse CIDR values
    allowed = parse_cidr_list(pred.values)
    
    # Check intersection with existing allowed CIDRs
    if hop_allowed_cidrs[hop_num]:
        new_allowed = intersect(allowed, hop_allowed_cidrs[hop_num])
        if not new_allowed:
            return UNSAT("CIDR intersection empty")
        hop_allowed_cidrs[hop_num] = new_allowed
    else:
        hop_allowed_cidrs[hop_num] = allowed
    
    # Check against denied CIDRs
    for denied in hop_denied_cidrs[hop_num]:
        if intersects(allowed, denied):
            return UNSAT("Allowed CIDR intersects denied")
    
    return CONTINUE
```

### 3.3 PIVOT Transition Handling

```
apply_pivot_rebind():
    # PIVOT rebinds SourceIp from network_execution_origin
    origin = produced_state[from_hop].get("network_execution_origin")
    
    if origin and origin != "":
        # Concrete rebound IP
        hop_request_keys[to_hop]["aws:SourceIp"] = make_present(origin)
    else:
        # No concrete origin -> free variable (UNKNOWN later if constrained)
        pass
```

### 3.3 RESET Application

```
apply_reset(prod, hop_num):
    metadata = _normalize_reset_metadata(prod.attributes.get("reset_metadata"))
    
    if metadata.target_type == "KEY":
        return _apply_key_reset(
            hop_num, metadata.target_key, metadata.target_scope,
            metadata.initializer_source, metadata.generation_boundary,
            metadata.provenance, reset_session_keys
        )
    elif metadata.target_type == "SCOPE":
        return _apply_scope_reset(
            hop_num, metadata.target_scope,
            metadata.initializer_source, metadata.generation_boundary,
            metadata.provenance, reset_session_keys
        )

_apply_key_reset(hop_num, key, scope, init_source, generation, provenance, reset_session_keys):
    if no_generation: generation = 0
    
    initializer_value = provenance.get(key)
    if initializer_value:
        # Initialize with provided value - new generation
        store[key] = make_present(initializer_value)
        
        # Record generation info
        if not no_generation:
            diag["reset_generations"][f"hop_{hop_num}_{key}"] = {
                "generation": generation,
                "initializer_source": init_source.value,
                "provenance": provenance,
                "is_reset": True
            }
        
        # Track for AssumeRole boundary carry-over
        if scope == ContextScope.SESSION:
            reset_session_keys[hop_num][key] = initializer_value
    else:
        return UNKNOWN("Missing initializer value for RESET")
    
    return CONTINUE
```

### 3.4 IP Resolution (Post-Hop)

```
resolve_ip_constraints():
    # Static Origin Assumption
    if scenario_assumptions.get("static_origin_assumption"):
        # All hops share same SourceIp
        for hop in all_hops:
            if hop in hop_allowed_cidrs:
                intersect_all_allowed_cidrs()
    
    # PIVOT Rebound Resolution
    for pivot_hop in pivot_rebound_hops:
        # Concrete rebound IP already applied via PIVOT transition
        # Discharge constraints against concrete IP
        discharge_cidr_against_concrete_ip(pivot_hop)
    
    # Final SAT/UNSAT/UNKNOWN determination
    for hop in all_hops:
        if hop in hop_allowed_cidrs:
            if not hop_allowed_cidrs[hop]:
                return UNSAT("CIDR intersection empty")
            # Check witness exists in intersection
            witness_ip = pick_witness(hop_allowed_cidrs[hop])
            # Check against denied CIDRs
            if intersects(witness_ip, hop_denied_cidrs[hop]):
                return UNSAT("Witness IP in denied range")
    
    return SAT (with witness) or UNKNOWN (if unconstrained)
```

---

## 4. CCPF Bridge (Mode A Integration)

### 4.1 Bridge Functions

| Function | Purpose |
|----------|---------|
| `extract_predicates_from_constraint()` | Parse `properties_json` -> `ContextPredicate` list |
| `build_constraint_index()` | Build `edge_id` -> `ContextPredicate[]` mapping |
| `evaluate_candidate_hop()` | Evaluate single hop during search |
| `annotate_paths_feasibility()` | Evaluate full paths post-search |
| `evaluate_hop_feasibility()` | Internal: single hop RDCE evaluation |

### 4.2 Mode A Invariants

```python
# In evaluate_candidate_hop():
# CRITICAL INVARIANT (MODE A):
# This evaluation is strictly observational. The caller must NEVER prune
# on UNSAT or alter path probabilities / ranking based on this return value.

# The evaluator returns PathEvaluationResult with:
# - status: SAT/UNSAT/UNKNOWN
# - witness, rationale
# - diagnostic_metadata
# NO probability multiplier, NO pruning decision
```

### 4.3 Baseline Preservation

```python
# In annotate_paths_feasibility():
# 1. Search completes FIRST (baseline ARF-RT)
# 2. THEN CCPF annotates Top-K paths
# 3. Search results (heap, probabilities, rankings) UNCHANGED
# 4. Path IDs match: 268/268 verified
```

---

## 5. Temporal Evaluator (Orthogonal)

### 5.1 Temporal Constraints (TC1-TC5)

| TC | Constraint | Verdict if Violated |
|----|------------|---------------------|
| TC-1 | Causal Order (curr.earliest >= prev.latest) | INFEASIBLE |
| TC-2 | Session Validity (credential expiry) | INFEASIBLE |
| TC-3 | Minimum Velocity (min hop delta) | INFEASIBLE |
| TC-4 | Stale Credential (max age) | INFEASIBLE |
| TC-5 | Concurrent Session Reuse | INFEASIBLE |

### 5.2 Orthogonality

- ARF-RT Temporal: Evaluates timestamp/credential constraints
- CCPF Context: Evaluates IAM condition constraints
- **Orthogonal**: Different constraint domains; low agreement expected (44.8%)

---

## 6. Data Flow Summary

```
Input Scenario JSON
        |
        v
+---------------------+
|  Ingestion          |
|  (adapters/replay)  |
+---------------------+
        |
        v
+---------------------+
|  Correlation &      |
|  Storage (SQLite)   |
+---------------------+
        |
        v
+--------------------------------------------------+
|  Best-First Search (arf_rt/engine/paths)         |
|                                                  |
|  While heap not empty:                           |
|    Pop path P                                    |
|    If P reaches target: add to results          |
|    For each child edge e:                       |
|      P' = P + e                                 |
|      Evaluate CCPF (bridge)                     |
|      F = feasibility_factor(CCPF)               |
|      p_worst = p_worst * edge_p * F             |
|      Push P' to heap                            |
+--------------------------------------------------+
        |
        v
+--------------------------------------------------+
|  Post-Search Annotation                          |
|  (annotate_paths_feasibility)                    |
|                                                  |
|  For each Top-K path:                           |
|    Full CCPF evaluation                         |
|    Record PathEvaluationResult                  |
+--------------------------------------------------+
```

---

## 6. Ablation Integration

### 6.1 Ablation Flag Propagation

```python
# In run_experiments.py:
evaluator = RestrictedDeterministicConstraintEvaluator(
    no_lifecycle=config_params.get("no_lifecycle", False),
    no_clear=config_params.get("no_clear", False),
    no_reset=config_params.get("no_reset", False),
    no_generation=config_params.get("no_generation", False),
)
```

### 6.2 Ablation Effects

| Flag | Code Path Affected |
|------|-------------------|
| `no_lifecycle` | Frame/carry logic skipped; all scopes fresh per hop |
| `no_clear` | CLEAR operations skipped in produced context |
| `no_reset` | RESET operations skipped entirely |
| `no_generation` | Generation forced to 0; metadata skipped |

---

## 7. Data Structures Reference

### 7.1 Key RDCE Classes

```python
@dataclass(frozen=True)
class PathEvaluationInput:
    path_id: str
    hops: List[HopContextSpec]
    transition_constraints: List[TransitionRelation]
    scenario_assumptions: Dict[str, Any]
    caller_config_inputs: Dict[int, HopCallerInputs]

@dataclass(frozen=True)
class PathEvaluationResult:
    path_id: str
    status: FeasibilityStatus  # SAT/UNSAT/UNKNOWN
    witness: Optional[Dict[str, Any]]
    contradiction_rationale: Optional[str]
    unknown_rationale: Optional[str]
    evaluated_hops: int
    solver_duration_ms: float
    timeout_occurred: bool
    diagnostic_metadata: Dict[str, Any]
```

### 7.2 Key State Classes

```python
@dataclass(frozen=True)
class KeyStatus:
    state: KeyState  # PRESENT/ABSENT/UNCONSTRAINED
    value: Optional[str]

@dataclass(frozen=True)
class ResetMetadata:
    target_type: TargetType  # KEY/SCOPE
    target_key: Optional[str]
    target_scope: Optional[ContextScope]
    initializer_source: Optional[InitializerSource]
    generation_boundary: int
    provenance: Dict[str, Any]
    validation_result: str
```

---

**Document Status**: Complete - Architecture and Algorithms documented  
**Date**: 2026-11-04