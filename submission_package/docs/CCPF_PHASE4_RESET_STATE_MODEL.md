# CCPF Phase 4: RESET State Model

**Version:** 1.0  
**Date:** 2026-11-04

---

## Overview

This document specifies the formal state model for the RESET operation in the CCPF evaluator. RESET is a first-class produced context operation that establishes a new context generation with explicit initializer provenance.

---

## 1. State Model

### 1.1 Key States (Extended)

The existing three-state model is extended with generation tracking:

```
KeyState ::= PRESENT(value: String, generation: Int, provenance: Provenance)
           | ABSENT(generation: Int)
           | UNCONSTRAINED
```

- **PRESENT**: Concrete value with generation number and provenance
- **ABSENT**: Explicitly cleared (via CLEAR or RESET to ABSENT)
- **UNCONSTRAINED**: Never mentioned; no constraints

### 1.2 Generation Tracking

Each RESET increments a generation counter for the targeted key:

```
Generation ::= Int (monotonically increasing per key)
```

- Generation 0: Initial state (no RESET applied)
- Generation N: N-th RESET applied to this key
- Generation tracked per (hop, key) in `diag["reset_generations"]`

### 1.3 Provenance Tracking

```python
Provenance ::= Dict[String, String]  # key -> initializer_value
```

- Maps each RESET-targeted key to its initializer value
- Populated from `ResetMetadata.provenance`
- Used for audit trail and witness generation

### 1.4 RESET Session Keys (AssumeRole Carry-Over)

```python
ResetSessionKeys ::= Dict[Int, Dict[String, String]]  # hop_num -> {key: value}
```

- Tracks SESSION-scoped RESET keys per hop
- Carried over at AssumeRole boundaries
- Cleared on non-AssumeRole transitions (standard action continuation preserves)

---

## 2. RESET Operation Semantics

### 2.1 KEY-Level RESET

```
RESET(KEY, key, scope, initializer_source, generation, provenance)
```

**Preconditions:**
- `key` in RESET_REGISTRY for `scope`
- `initializer_source` matches registry entry for `(scope, key)`
- `provenance[key]` exists and is a string
- No conflicting operations (SET/CLEAR/RESET) on same `(hop, key)`

**Effects:**
1. `store[key] := PRESENT(provenance[key], generation, provenance)`
2. `reset_session_keys[hop][key] := provenance[key]` (if scope == SESSION)
3. `diag["reset_generations"][hop_key] := {generation, initializer_source, provenance, is_reset: true}`
4. `reset_operations` audit log entry

**Failure Modes:**
- Missing provenance → UNKNOWN ("RESET missing initializer value")
- Unsupported key → UNKNOWN ("Key does not support RESET")
- Initializer mismatch → UNKNOWN ("Initializer does not match required")
- Conflicting operations → UNKNOWN ("RESET conflict")

### 2.2 SCOPE-Level RESET

```
RESET(SCOPE, scope, initializer_source, generation, provenance)
```

**Preconditions:**
- `scope` in SCOPE_KEY_REGISTRY
- All registered keys for `scope` have initializers in `provenance`
- `initializer_source` matches all targeted keys' registry entries

**Effects:**
- For each matching key in `provenance` matching scope patterns:
  - Apply KEY-level RESET
  - If any fails, return first error (atomic)

**Failure Modes:**
- No matching keys → UNKNOWN ("no matching keys in provenance")
- Incomplete initialization → UNKNOWN ("missing initializer for key")
- Initializer mismatch → UNKNOWN

---

## 3. Generation Model

### 3.1 Generation Semantics

- **Generation 0**: Initial state (no RESET)
- **Generation N**: Result of N-th RESET on this key
- Monotonically increasing per key across hops
- Reset to 0 on CLEAR (if implemented)

### 3.2 Generation Tracking

```python
reset_generations: Dict[String, Dict] = {
    "hop_{hop}_{key}": {
        "generation": Int,
        "initializer_source": String,
        "provenance": Dict,
        "is_reset": Boolean
    }
}
```

- Keyed by `hop_{hop_num}_{key}`
- Used for witness generation and audit

### 3.3 Generation at AssumeRole Boundaries

- RESET on AssumeRole hop → generation increments for target role session
- Carried over via `reset_session_keys` to next hop
- Next hop starts with inherited generation
- Subsequent RESET on same key increments generation

---

## 4. RESET Registry

### Static Registry (Normative)

| Scope | Key Pattern | Initializer Source | Operators |
|---|---|---|---|
| SESSION | `aws:SessionTag/*` | NEW_SESSION_ATTRIBUTES | StringEquals, Null |
| SESSION | `aws:SessionIssuer` | NEW_SESSION_ATTRIBUTES | StringEquals |
| PRINCIPAL | `aws:PrincipalArn` | TARGET_ROLE_ATTRIBUTES | StringEquals |
| REQUEST | `aws:UserAgent` | NETWORK_EXECUTION_ORIGIN | StringEquals |

### Scope Key Registry (for SCOPE-level RESET)

| Scope | Registered Keys |
|---|---|
| SESSION | `aws:SessionTag/*`, `aws:SessionIssuer` |
| PRINCIPAL | `aws:PrincipalArn`, `aws:PrincipalTag/*` |
| REQUEST | `aws:UserAgent` |
| CONFIG | `sts:ExternalId` |

---

## 3. State Transitions

### 3.1 RESET State Transitions

```
UNCONSTRAINED ──RESET──► PRESENT(gen=1)
PRESENT(gen=N) ──RESET──► PRESENT(gen=N+1)
PRESENT(gen=N) ──CLEAR──► ABSENT(gen=0)
ABSENT ──RESET──► PRESENT(gen=1)
```

### 3.2 AssumeRole Boundary Effects

| Operation | Standard Action | AssumeRole Boundary |
|---|---|---|
| SET | Carries forward | Carries (principal) / Reset (session) |
| CLEAR | Carries forward | Reset (session) |
| RESET | Carries forward | **Carries (RESET session keys)** |
| RESET (SESSION) | Carries forward | **Carries via reset_session_keys** |

---

## 4. Diagnostic Metadata

### 3.1 Reset Operations Log

```python
diag["reset_operations"] = [
    {
        "target_type": "key" | "scope",
        "key": String,
        "scope": String,
        "generation": Int,
        "initializer_source": String,
        "provenance": Dict,
        "hop": Int,
    },
    ...
]
```

### 3.2 Reset Generations

```python
diag["reset_generations"] = {
    "hop_{hop}_{key}": {
        "generation": Int,
        "initializer_source": String,
        "provenance": Dict,
        "is_reset": True
    }
}
```

### 3.3 Reset Session Keys

```python
diag["reset_session_keys"] = {
    "hop_{hop}": {
        "key": "value"
    }
}
```

---

## 5. Decision 9 Compliance

### 4.1 StringEquals on UNCONSTRAINED

- Returns UNKNOWN (not SAT via requirement establishment)
- Applies to RESET-targeted keys that remain UNCONSTRAINED

### 4.2 Null on UNCONSTRAINED

- Null(true) on UNCONSTRAINED → UNKNOWN
- Null(false) on UNCONSTRAINED → UNKNOWN

### 4.3 Bool on UNCONSTRAINED

- Returns UNKNOWN (per Decision 9 §4.5)

### 4.3 RESET on UNCONSTRAINED

- RESET with missing provenance → UNKNOWN
- RESET with valid provenance → PRESENT (generation++) 

---

## 5. Version History

| Version | Date | Changes |
|---|---|---|
| 1.0 | 2026-11-04 | Initial RESET state model |