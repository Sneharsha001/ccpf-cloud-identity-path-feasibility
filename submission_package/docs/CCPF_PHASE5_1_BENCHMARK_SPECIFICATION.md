# CCPF Phase 5.1: Benchmark Specification

**Version:** 1.0  
**Date:** 2026-11-04

---

## 1. Dataset Categories

### 1.1 Size Tiers

| Tier | Graph Nodes | Graph Edges | Max Path Length | Target Count |
|---|---|---|---|---|
| **Small** | 10-20 | 15-30 | 2-3 | 50 |
| **Medium** | 50-100 | 100-200 | 4-6 | 50 |
| **Large** | 200-500 | 500-1000 | 8-12 | 20 |

**Total:** 120 graphs

### 1.2 Structural Coverage Requirements

Each graph must satisfy minimum structural coverage:

| Feature | Minimum per Graph |
|---|---|
| AssumeRole edges | ≥ 1 (multi-hop graphs) |
| PIVOT edges | ≥ 1 (50% of multi-hop) |
| EQUAL linkages | ≥ 1 (50% of multi-hop) |
| Node types | ≥ 3 types |
| Edge types | ≥ 2 types |

### 1.3 Context Coverage Requirements

| Context Category | Minimum per Graph |
|---|---|
| REQUEST scope constraints | ≥ 1 |
| SESSION scope constraints | ≥ 1 |
| PRINCIPAL scope constraints | ≥ 1 |
| CONFIG scope constraints | ≥ 0.5 (50% of graphs) |
| PRESENT state | ≥ 1 |
| ABSENT state | ≥ 0.5 (50% of graphs) |
| UNCONSTRAINED | ≥ 0.5 (50% of constraints) |
| SET operations | ≥ 1 |
| CLEAR operations | ≥ 0.5 (50% of graphs) |
| RESET operations | ≥ 0.3 (30% of graphs) |

---

## 2. Outcome Distribution Targets

| Outcome | Target Proportion | Tolerance |
|---|---|---|
| SAT | 35% | ±5% |
| UNSAT | 35% | ±5% |
| UNKNOWN | 30% | ±5% |

---

## 2. Benchmark Dataset Specification

### 2.1 Existing Validation Fixtures (Ground Truth)

Located in `tests/fixtures/research_context_feasibility/`:

| Fixture | ID | Expected | Purpose |
|---|---|---|---|
| `ce1_compatible_persistent.context.json` | CE1 | SAT | Compatible CIDR under static origin |
| `ce2_contradictory_persistent.context.json` | CE2 | UNSAT | Disjoint CIDR under static origin |
| `ce3_transition_permitted.context.json` | CE3 | SAT | PIVOT transition with valid rebound |
| `ce4_unsupported_metadata.context.json` | CE4 | UNKNOWN | Unsupported operator |
| `ce5_baseline_compatibility.context.json` | CE5 | UNKNOWN | Absent context |
| `ce6_principal_scope_boundary.context.json` | CE6 | UNKNOWN | Principal scope reset (Decision 9) |

**Status:** Used as ground-truth regression fixtures. Not part of experimental benchmark pool.

### 2.2 New Experimental Datasets (To Be Generated)

| Dataset | Size | Count | Purpose |
|---|---|---|---|
| `exp_small_v1.json` | Small | 50 | Fast iteration, regression |
| `exp_medium_v1.json` | Medium | 50 | Core evaluation |
| `exp_large_v1.json` | Large | 20 | Scaling validation |
| `exp_edge_v1.json` | Mixed | 20 | Edge cases (missing init, incomplete RESET, etc.) |

**Total Experimental:** 140 graphs

---

## 3. Graph Generation Specification

### 3.1 Node Types

| Type | Prefix | Description |
|---|---|---|
| IAMUser | `user:` | Human or service identity |
| IAMRole | `role:` | Assumable role |
| S3Bucket | `s3:` | Storage resource |
| SecretsManagerSecret | `secret:` | Secret store |
| LambdaFunction | `lambda:` | Compute |
| IAMGroup | `group:` | Identity group |
| IAMPolicy | `policy:` | Permission policy |

### 3.2 Edge Types

| Edge Type | Source | Target | Context Scopes |
|---|---|---|---|
| `sts:AssumeRole` | User/Role | Role | PRINCIPAL, SESSION, CONFIG |
| `s3:GetObject` | Role/User | Bucket | REQUEST, PRINCIPAL |
| `s3:PutObject` | Role/User | Bucket | REQUEST, PRINCIPAL |
| `secretsmanager:GetSecretValue` | Role | Secret | PRINCIPAL, SESSION |
| `lambda:InvokeFunction` | Role/User | Function | REQUEST, PRINCIPAL |
| `sts:GetSessionToken` | User | Session | SESSION |
| `sts:GetFederationToken` | User | Session | SESSION, CONFIG |

### 3.2 Context Variable Catalog

| Variable | Scope | Type | RESET Support |
|---|---|---|---|
| `aws:SourceIp` | REQUEST | IPv4 CIDR | No |
| `aws:UserAgent` | REQUEST | String | ✅ RESET (NETWORK_EXECUTION_ORIGIN) |
| `aws:RequestTag/*` | REQUEST | String | No |
| `aws:PrincipalTag/*` | PRINCIPAL | String | ❌ No RESET initializer |
| `aws:PrincipalArn` | PRINCIPAL | ARN | ✅ RESET (TARGET_ROLE_ATTRIBUTES) |
| `aws:SessionTag/*` | SESSION | String | ✅ RESET (NEW_SESSION_ATTRIBUTES) |
| `aws:SessionIssuer` | SESSION | String | ✅ RESET (NEW_SESSION_ATTRIBUTES) |
| `aws:MultiFactorAuthPresent` | SESSION | Bool | ❌ No RESET initializer |
| `aws:PrincipalArn` | PRINCIPAL | ARN | ✅ RESET |
| `aws:SessionIssuer` | SESSION | String | ✅ RESET |
| `aws:UserAgent` | REQUEST | String | ✅ RESET |
| `sts:ExternalId` | CONFIG | String | ❌ (SET/CLEAR only) |
| `aws:CurrentTime` | REQUEST | Timestamp | ❌ Not implemented |

---

## 4. Fixture Format Specification

### 4.1 Context File Schema

```json
{
  "fixture_id": "string",
  "name": "string",
  "research_question": "string",
  "scenario_file": "string",
  "path_under_evaluation": [
    {
      "hop": 1,
      "edge_type": "sts:AssumeRole",
      "src": {"provider": "aws", "node_type": "IAMUser", "provider_id": "string", "region": "string"},
      "dst": {"provider": "aws", "node_type": "IAMRole", "provider_id": "string", "region": "string"}
    }
  ],
  "context_variables": [
    {
      "key": "aws:SourceIp",
      "scope": "request",
      "persistence_model": "persistent_under_static_origin_assumption",
      "data_type": "ipv4_cidr"
    }
  ],
  "edge_context_specifications": [
    {
      "hop": 1,
      "required_context": [
        {
          "key": "aws:SourceIp",
          "operator": "IpAddress",
          "values": ["10.0.0.0/8"],
          "scope": "request"
        }
      ],
      "produced_context": [
        {
          "key": "active_principal",
          "operation": "SET",
          "value": "arn:aws:iam::123456789012:role/RoleName"
        }
      ]
    }
  ],
  "transition_constraints": [
    {
      "from_hop": 1,
      "to_hop": 2,
      "variable": "aws:SourceIp",
      "relation": "EQUAL",
      "formula": "SourceIp(hop1) == SourceIp(hop2)",
      "rationale": "Static origin assumption"
    }
  ],
  "complete_constraint_system": "string",
  "expected_csp_outcome": "SAT|UNSAT|UNKNOWN",
  "witness": {},
  "expected_feasibility_multiplier": 1.0,
  "expected_path_score_effect": "UNCHANGED",
  "formal_rationale": "string",
  "falsification_criteria": "string"
}
```

---

## 5. Dataset Generation Rules

### 5.1 Deterministic Generation

- All randomness from fixed seed `0xCCPF2026`
- Graph topology: seeded random graph
- Constraints: seeded random selection from catalog
- Values: seeded from seeded PRNG

### 5.2 Outcome Balance Enforcement

During generation, enforce outcome distribution:
- SAT: 35% ±5%
- UNSAT: 35% ±5%
- UNKNOWN: 30% ±5%

Use rejection sampling or constraint solving to achieve targets.

### 5.3 Dataset Versioning

```
exp_small_v1.json     # 50 small graphs
exp_medium_v1.json    # 50 medium graphs
exp_large_v1.json     # 20 large graphs
exp_edge_v1.json      # 20 edge cases
```

Version format: `{size}_v{version}.json`

---

## 5. Output Format

### 5.1 Dataset File Format

```json
{
  "version": "1.0",
  "generated": "2026-11-04T00:00:00Z",
  "seed": "0xCCPF2026",
  "generator_version": "1.0",
  "graphs": [
    { /* graph object */ }
  ]
}
```

### 5.2 Graph Object Schema

```json
{
  "graph_id": "exp_small_001",
  "size_tier": "small",
  "nodes": [
    {"id": "user:Attacker", "type": "IAMUser", "region": "us-east-1"},
    {"id": "role:JumpRole", "type": "IAMRole", "region": "us-east-1"}
  ],
  "edges": [
    {"from": "user:Attacker", "to": "role:JumpRole", "edge_type": "sts:AssumeRole"}
  ],
  "paths": [
    {
      "path_id": "exp_small_001_p1",
      "hops": [1, 2],
      "expected_outcome": "SAT"
    }
  ],
  "context_specifications": { /* per hop specs */ },
  "transitions": [ /* transition constraints */ ],
  "expected_outcome": "SAT",
  "ground_truth": "SAT"
}
```

---

## 6. Edge Case Dataset

### 6.1 Edge Case Categories

| Category | Description | Count |
|---|---|---|
| Missing RESET initializer | RESET without provenance value | 5 |
| Incomplete SCOPE RESET | Missing keys in provenance | 5 |
| Invalid RESET key | Key not in RESET_REGISTRY | 3 |
| Mismatched initializer | Wrong initializer source | 3 |
| Missing caller config | Required context without caller input | 3 |
| Malformed RESET metadata | Invalid/missing reset_metadata | 3 |
| RESET on unsupported key | PrincipalTag/* etc. | 3 |

**Total Edge Cases:** 20

---

## 7. Fixture Validation

### 7.1 Validation Rules

1. **Schema validation** against JSON schema
2. **Semantic validation** - constraints internally consistent
3. **Outcome achievability** - expected outcome reachable
4. **No circular dependencies** in transitions
5. **Unique path IDs** within dataset
6. **Valid CIDR notation** for IP constraints
7. **Valid ARN format** for principal ARNs
8. **Valid ISO timestamps** if time used

### 7.2 Validation Pipeline

```
generate → validate schema → validate semantics → verify outcome → package
```

---

## 8. Dataset Storage

```
research-results/
├── v1.0/
│   ├── datasets/
│   │   ├── exp_small_v1.json
│   │   ├── exp_medium_v1.json
│   │   ├── exp_large_v1.json
│   │   └── exp_edge_v1.json
│   └── ground_truth/
│       ├── exp_small_ground_truth_v1.json
│       ├── exp_medium_ground_truth_v1.json
│       ├── exp_large_ground_truth_v1.json
│       └── exp_edge_ground_truth_v1.json
```

---

## 8. Version Control

| Version | Date | Changes |
|---|---|---|
| 1.0 | 2026-11-04 | Initial release |

---