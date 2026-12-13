# Enterprise Case Study: CCPF Feasibility Analysis

**Date:** 2026-12-09  
**Scenario:** Developer → DeveloperRole → PrivilegedRole → S3 Resource  
**Graph ID:** `enterprise_case_study`

---

## 1. Scenario Overview

### 1.1 Attack Path Description

```
Developer User (dev_user)
    │
    ├── Hop 1: sts:AssumeRole → DeveloperRole
    │   ├── Requires: MFA=true, SourceIp ∈ 203.0.113.0/24
    │   └── Produces: SessionTag/Project=ProjectAlpha, SessionTag/Environment=Development, PrincipalTag/Team=Engineering
    │
    ├── Hop 2: sts:AssumeRole → PrivilegedRole
    │   ├── Requires: PrincipalTag/Team=Engineering, ExternalId=ext-dev-12345
    │   └── Produces: PrincipalTag/Team=Security, SessionTag/Clearance=High, PrincipalTag/Department=Security (RESET gen1)
    │
    └── Hop 3: s3:PutObject → S3 Bucket
        ├── Requires: SessionTag/Clearance=High, PrincipalTag/Team=Security
        └── Target: S3 Bucket (sensitive data)
```

### 1.2 Context Flow Summary

| Hop | Edge Type | Scope | Key | Operation | Value |
|-----|-----------|-------|-----|-----------|-------|
| 1 | sts:AssumeRole | session | aws:SessionTag/Project | SET | ProjectAlpha |
| 1 | sts:AssumeRole | session | aws:SessionTag/Environment | SET | Development |
| 1 | sts:AssumeRole | principal | aws:PrincipalTag/Team | SET | Engineering |
| 2 | sts:AssumeRole | principal | aws:PrincipalTag/Team | SET | Security |
| 2 | sts:AssumeRole | session | aws:SessionTag/Clearance | SET | High |
| 2 | sts:AssumeRole | principal | aws:PrincipalTag/Department | RESET (gen1) | Security |
| 3 | s3:PutObject | session | aws:SessionTag/Clearance | REQUIRED | High |
| 3 | s3:PutObject | principal | aws:PrincipalTag/Team | REQUIRED | Security |

---

## 2. CCPF Feasibility Analysis

### 2.1 Evaluation Results

| Path | CCPF Status | Rationale |
|------|-------------|-----------|
| enterprise_case_study_path | **SAT** | All constraints satisfied with concrete witness |

### 2.2 Constraint Satisfaction Details

#### Hop 1: sts:AssumeRole (dev_user → DeveloperRole)
- ✅ `aws:MultiFactorAuthPresent` = `true` (Bool satisfied)
- ✅ `aws:SourceIp` ∈ `203.0.113.0/24` (IpAddress satisfied)
- ✅ Session tags produced: `Project=ProjectAlpha`, `Environment=Development`
- ✅ Principal tag produced: `Team=Engineering`

#### Hop 2: sts:AssumeRole (DeveloperRole → PrivilegedRole)
- ✅ `aws:PrincipalTag/Team` = `Engineering` (IDENTITY_DERIVATION from Hop 1)
- ✅ `sts:ExternalId` = `ext-dev-12345` (CONFIG scope, caller config provided)
- ✅ Principal tag updated: `Team=Security` (new role attributes)
- ✅ Session tag produced: `Clearance=High`
- ✅ Principal tag RESET: `Department=Security` (gen1, TARGET_ROLE_ATTRIBUTES)

#### Hop 3: s3:PutObject (PrivilegedRole → S3 Bucket)
- ✅ `aws:SessionTag/Clearance` = `High` (EQUAL linkage from Hop 2)
- ✅ `aws:PrincipalTag/Team` = `Security` (IDENTITY_DERIVATION from Hop 2)
- ✅ All constraints satisfied — **SAT**

### 2.3 SAT Witness

```json
{
  "aws:SourceIp": "203.0.113.50",
  "hop_1_SourceIp": "203.0.113.50",
  "aws:MultiFactorAuthPresent": "true",
  "aws:SessionTag/Project": "ProjectAlpha",
  "aws:SessionTag/Environment": "Development",
  "aws:PrincipalTag/Team": "Security",
  "aws:SessionTag/Clearance": "High",
  "aws:PrincipalTag/Department": "Security",
  "sts:ExternalId": "ext-dev-12345"
}
```

---

## 3. Alternative Paths Analysis

### 3.1 Path Variants

| Variant | Modification | Expected CCPF Status | Rationale |
|---------|--------------|---------------------|-----------|
| **Original** | As described | **SAT** | All constraints satisfied |
| **No MFA** | Hop 1: MFA=false | **UNSAT** | Bool contradiction (true vs false) |
| **Wrong IP** | Hop 1: SourceIp=198.51.100.50 | **UNSAT** | CIDR disjoint (198.51.100.50 ∉ 203.0.113.0/24) |
| **Wrong Team** | Hop 2: Team=Sales | **UNSAT** | StringEquals contradiction (Engineering vs Sales) |
| **No ExternalId** | Hop 2: Missing ExternalId | **UNKNOWN** | CONFIG key unconstrained |
| **No RESET** | Hop 2: No RESET on Department | **SAT** (different) | No contradiction, but Department unconstrained |

---

## 4. CCPF Evaluation Trace

### 4.1 Hop-by-Hop Evaluation

```
Hop 1 (sts:AssumeRole): dev_user → DeveloperRole
├── Preconditions:
│   ├── aws:MultiFactorAuthPresent = true [Bool: true] ✅
│   └── aws:SourceIp ∈ 203.0.113.0/24 [IpAddress] ✅
├── Produced:
│   ├── aws:SessionTag/Project = "ProjectAlpha" [SET]
│   ├── aws:SessionTag/Environment = "Development" [SET]
│   └── aws:PrincipalTag/Team = "Engineering" [SET]
└── Status: CONTINUE

Hop 2 (sts:AssumeRole): DeveloperRole → PrivilegedRole
├── Transitions:
│   ├── IDENTITY_DERIVATION: aws:PrincipalTag/Team ← Hop 1 (Engineering) ✅
├── Preconditions:
│   ├── aws:PrincipalTag/Team = "Engineering" [StringEquals] ✅
│   └── sts:ExternalId = "ext-dev-12345" [StringEquals] ✅
├── Produced:
│   ├── aws:PrincipalTag/Team = "Security" [SET]
│   ├── aws:SessionTag/Clearance = "High" [SET]
│   └── aws:PrincipalTag/Department = "Security" [RESET gen1] ✅
└── Status: CONTINUE

Hop 3 (s3:PutObject): PrivilegedRole → S3 Bucket
├── Transitions:
│   ├── EQUAL: aws:SessionTag/Clearance ← Hop 2 (High) ✅
│   └── IDENTITY_DERIVATION: aws:PrincipalTag/Team ← Hop 2 (Security) ✅
├── Preconditions:
│   ├── aws:SessionTag/Clearance = "High" [StringEquals] ✅
│   └── aws:PrincipalTag/Team = "Security" [StringEquals] ✅
└── Status: SAT ✅
```

---

## 5. Graph Visualization (DOT)

```dot
digraph EnterpriseCaseStudy {
    rankdir=LR;
    node [shape=box, style=filled, fontname="Arial"];
    edge [fontname="Arial", fontsize=10];
    
    // Nodes
    dev_user [label="dev_user\n(Developer)", fillcolor="#e8f5e9"];
    developer_role [label="DeveloperRole\n(Engineering)", fillcolor="#fff3e0"];
    privileged_role [label="PrivilegedRole\n(Security)", fillcolor="#ffebee"];
    s3_bucket [label="S3 Bucket\n(Sensitive Data)", fillcolor="#fce4ec"];
    
    // Edges with constraints
    dev_user -> developer_role [
        label="Hop 1: sts:AssumeRole\nMFA=true\nSourceIp∈203.0.113.0/24\nProduces: Team=Engineering\nProject=ProjectAlpha\nEnv=Development",
        color="#2e7d32",
        penwidth=2.0
    ];
    
    developer_role -> privileged_role [
        label="Hop 2: sts:AssumeRole\nRequires: Team=Engineering\nExternalId=ext-dev-12345\nProduces: Team=Security\nClearance=High\nRESET Department=Security (gen1)",
        color="#1565c0",
        penwidth=2.0
    ];
    
    privileged_role -> s3_bucket [
        label="Hop 3: s3:PutObject\nRequires: Clearance=High\nTeam=Security\nSAT ✅",
        color="#c62828",
        penwidth=2.0
    ];
    
    // Legend
    subgraph cluster_legend {
        label="Legend";
        style=dashed;
        sat [label="SAT Path", fillcolor="#c8e6c9", shape=box];
        unsat [label="UNSAT Path", fillcolor="#ffcdd2", shape=box];
        unknown [label="UNKNOWN Path", fillcolor="#fff9c4", shape=box];
    }
}
```

---

## 6. Variant Analysis

### 6.1 UNSAT Variant: No MFA
```
Hop 1: MFA=false
→ Bool contradiction: requires true, got false
→ CCPF: UNSAT (Bool contradiction)
```

### 6.2 UNSAT Variant: Wrong Source IP
```
Hop 1: SourceIp=198.51.100.50 (∉ 203.0.113.0/24)
→ CIDR disjoint under static origin
→ CCPF: UNSAT (CIDR intersection empty)
```

### 6.3 UNSAT Variant: Wrong Principal Tag
```
Hop 2: Team=Sales (requires Engineering)
→ StringEquals contradiction
→ CCPF: UNSAT (StringEquals contradiction)
```

### 6.4 UNKNOWN Variant: Missing ExternalId
```
Hop 2: Missing sts:ExternalId caller config
→ CONFIG key unconstrained
→ CCPF: UNKNOWN (Decision 9: UNCONSTRAINED → UNKNOWN)
```

---

## 7. Summary

| Metric | Value |
|--------|-------|
| Path Feasibility | **SAT** |
| Constraints Satisfied | 8/8 |
| Witness Generated | Yes |
| Contradictions Found | 0 |
| UNCONSTRAINED Keys | 0 |
| RESET Operations | 1 (gen1) |
| Transitions Applied | 3 (IDENTITY_DERIVATION ×2, EQUAL ×1) |

**Conclusion:** The enterprise attack path from Developer to S3 Resource via PrivilegedRole is **feasible (SAT)** under the given IAM policies and context constraints. The CCPF evaluator correctly identifies all constraints as satisfied and produces a valid witness demonstrating a concrete execution path.

---

## 7. Files

- `enterprise_scenario.json` — Complete scenario specification
- `case_study_report.md` — This report
- `graph.dot` — Graphviz DOT visualization
- `graph.png` — Rendered graph (generate with `dot -Tpng graph.dot -o graph.png`)

---

**Report Generated:** 2026-12-09  
**CCPF Evaluator:** RestrictedDeterministicConstraintEvaluator (baseline)  
**Status:** ✅ SAT — Path feasible with concrete witness