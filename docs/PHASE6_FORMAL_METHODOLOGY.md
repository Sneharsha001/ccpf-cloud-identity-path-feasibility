# Phase 6: Formal Methodology

**Date:** 2026-11-04  
**Workspace:** `C:\\SNEHARSHA\\CCPF\\CCPF_UPDATED`

---

## 1. Cloud Identity Graph Model

### 1.1 Graph Definition

A cloud identity attack graph is a directed graph $G = (V, E)$ where:
- $V = V_U \cup V_R \cup V_A$ (Users, Roles, Actions)
- $E \subseteq V \times V$ (directed edges representing allowed transitions)

Each edge $e \in E$ has attributes:
- $e.\text{edge\_type} \in \{\text{sts:AssumeRole}, \text{S3:PutObject}, \text{EC2:RunInstances}, \dots\}$
- $e.\text{properties\_json}$: IAM condition constraints
- $e.\text{constraints}$: Set of constraint IDs from correlation components

### 1.2 Path Definition

A path $P_n = \langle e_1, e_2, \dots, e_n \rangle$ is a sequence of edges where $\text{dst}(e_i) = \text{src}(e_{i+1})$.

---

## 2. Context Scopes and State Model

### 2.1 Four-Scope Context Tuple

The context state at step $i$ is a tuple $\Sigma_i = (\mathcal{R}_i, \mathcal{S}_i, \mathcal{P}_i, \mathcal{C}_i)$:

| Scope | Symbol | Semantics | Continuity Rule |
|-------|--------|-----------|-----------------|
| Request | $\mathcal{R}_i$ | Per-hop network/call origin | Static origin assumption; else fresh |
| Session | $\mathcal{S}_i$ | STS token lifetime | Carried across session; reset at AssumeRole |
| Principal | $\mathcal{P}_i$ | Active identity attributes | Reset at AssumeRole; new role's attributes |
| Config | $\mathcal{C}_i$ | Action parameters | Per-hop; consumed, not carried |

### 2.2 State Transition Function

For transition $e_{i-1} \to e_i$:
$$\Sigma_i = \tau(\Sigma_{i-1}, e_i) = \text{Frame}(\Sigma_{i-1}, e_i) \cup \text{Prod}(e_i)$$

Where:
- $\text{Frame}(\Sigma_{i-1}, e_i)$: Preserved variables per scope continuity rules
- $\text{Prod}(e_i)$: New state produced by edge traversal

---

## 3. Constraint Store Formalism

### 3.1 Required Context

For edge $e_i$ with constraints $\text{Cond}(e_i)$:
$$\text{Req}(e_i, \Sigma_i) \equiv \bigwedge_{c \in \text{Cond}(e_i)} \text{Eval}(c, \Sigma_i)$$

Each condition $c$ has:
- $c.\text{key}$: Context key (e.g., `aws:SourceIp`)
- $c.\text{operator}$: IAM operator (e.g., `IpAddress`, `StringEquals`, `Bool`, `Null`)
- $c.\text{values}$: Required values
- $c.\text{scope}$: Target scope $\in \{\mathcal{R}, \mathcal{S}, \mathcal{P}, \mathcal{C}\}$

### 3.2 Transition Constraints

For transition $e_{i-1} \to e_i$:
$$\text{Trans}(e_{i-1}, e_i, \Sigma_{i-1}, \Sigma_i) \equiv \bigwedge_{t \in \text{Transitions}(e_{i-1}, e_i)} \text{Eval}(t, \Sigma_{i-1}, \Sigma_i)$$

Transition types:
- **EQUAL**: $\Sigma_{i-1}[v] = \Sigma_i[v]$ for variable $v$
- **PIVOT_TRANSITION**: $\mathcal{R}_i(\text{SourceIp}) = \text{Prod}(e_{i-1})[\text{network\_execution\_origin}]$
- **IDENTITY_DERIVATION**: $\mathcal{P}_i[v] = \text{Prod}(e_{i-1})[v]$ for principal variables
- **ROLE_ASSUMPTION**: Same as IDENTITY_DERIVATION for principal variables

### 3.3 Path Constraint Store

For path $P_n = \langle e_1, \dots, e_n \rangle$:
$$\Phi(P_n) = \bigwedge_{i=1}^n \text{Req}(e_i, \Sigma_i) \land \bigwedge_{i=2}^n \text{Trans}(e_{i-1}, e_i, \Sigma_{i-1}, \Sigma_i)$$

**Incremental Property**: $\Phi(P_{n+1}) = \Phi(P_n) \land \text{Trans}(e_n, e_{n+1}) \land \text{Req}(e_{n+1})$

---

## 4. Feasibility Semantics

### 4.1 Three-Valued Logic

$$\text{EvalFeasibility}(\Phi(P)) \in \{\text{SAT}, \text{UNSAT}, \text{UNKNOWN}\}$$

### 4.2 Formal Definitions

**SAT**:
$$\text{EvalFeasibility}(\Phi) = \text{SAT} \iff \exists \sigma \in \mathcal{D}_\Sigma : \sigma \models \Phi$$

**UNSAT**:
$$\text{EvalFeasibility}(\Phi) = \text{UNSAT} \iff \neg \exists \sigma \in \mathcal{D}_\Sigma : \sigma \models \Phi \iff \Phi \vdash \bot$$

**UNKNOWN**:
$$\text{EvalFeasibility}(\Phi) = \text{UNKNOWN} \iff \text{neither SAT nor UNSAT can be soundly established}$$

Reasons for UNKNOWN:
- Missing `properties_json` or sidecar context
- Unsupported condition operators
- Free variables with unbounded external degrees of freedom
- Missing RESET metadata

### 4.3 Decision 9 Semantics (UNCONSTRAINED Handling)

For any key $k$ that is UNCONSTRAINED in the current context:
- $\text{StringEquals}(k, V) \to \text{UNKNOWN}$
- $\text{Bool}(k, V) \to \text{UNKNOWN}$
- $\text{Null}(k, V) \to \text{UNKNOWN}$
- $\text{IpAddress}(k, V) \to \text{UNKNOWN}$ (if no IP constraint established)

**Rationale**: Cannot verify constraints on never-mentioned keys. Conservative fallback to baseline.

---

## 4. Context Scopes and Continuity Rules

### 4.1 Request Scope ($\mathcal{R}$)
- **Variables**: `aws:SourceIp`, `aws:CurrentTime`, `aws:UserAgent`, `aws:RequestTag/*`
- **Continuity**: Static origin assumption (explicit fixture assumption)
  - With assumption: $\forall i,j: \mathcal{R}_i(\text{IP}) = \mathcal{R}_j(\text{IP})$
  - Without assumption: Independent free variables per hop
- **Transition**: Preserved under static origin; else fresh per hop

### 4.2 Session Scope ($\mathcal{S}$)
- **Variables**: `aws:MultiFactorAuthPresent`, `aws:SessionIssuer`, `aws:SessionTag/*`
- **Continuity**: Carried across session until STS token expiry
- **Transition**: 
  - Standard action: Carried
  - AssumeRole: Reset ($\mathcal{S}_{new}$ minted); RESET session keys with provenance carry over

### 4.3 Principal Scope ($\mathcal{P}$)
- **Variables**: `aws:PrincipalArn`, `aws:PrincipalTag/*`, `aws:PrincipalType`
- **Continuity**: Carried until identity transition
- **Transition**:
  - Standard action: Carried
  - AssumeRole: Reset ($\mathcal{P}_{new}$ = assumed role attributes)

### 4.4 Config Scope ($\mathcal{C}$)
- **Variables**: `sts:ExternalId`
- **Continuity**: Per-hop parameter; consumed, not carried
- **Transition**: Consumed per hop; no carry-over; separate params never contradict

---

## 5. RESET Operations

### 5.1 RESET Types

| Type | Target | Provenance Required |
|------|--------|---------------------|
| KEY | Single key $k$ in scope $s$ | Value for $k$ from initializer source |
| SCOPE | All registered keys in scope $s$ | Values for all keys in scope |

### 5.2 RESET Metadata

```json
{
  "target_type": "KEY" | "SCOPE",
  "target_key": "aws:SessionTag/Dept",  // for KEY
  "target_scope": "session",             // for SCOPE
  "initializer_source": "CALLER_CONTEXT" | "PRODUCED_CONTEXT" | "STATIC",
  "generation_boundary": 1, 2, 3, ...,
  "provenance": {"aws:SessionTag/Dept": "Engineering"},
  "validation_result": "VALID" | "INVALID"
}
```

### 5.3 Generation Tracking

- Each RESET creates a new generation: $g_{new} = g_{prev} + 1$
- Generation metadata recorded in diagnostic output
- Historical contradiction: RESET gen1 sets $k=A$, gen2 sets $k=B$, requirement checks gen1 value $\implies$ UNSAT
- `no_generation` ablation forces generation = 0 for all RESETs

### 5.4 AssumeRole Boundary RESET Carry-Over

- Session keys with RESET provenance carry over AssumeRole boundary
- Implementation: `reset_session_keys[hop_num][key] = initializer_value`
- On AssumeRole transition: `hop_session_keys[new_hop][key] = make_present(value)`

---

## 6. Transition Types

### 6.1 EQUAL Linkage
$$\text{EQUAL}(v): \quad \Sigma_i[v] = \Sigma_{i-1}[v]$$
- Used for: `aws:SourceIp`, `aws:SessionTag/*`, `sts:ExternalId`, etc.
- Static origin assumption makes `aws:SourceIp` EQUAL by default

### 6.2 PIVOT_TRANSITION
$$\text{PIVOT}(\text{SourceIp}): \quad \mathcal{R}_i(\text{SourceIp}) = \text{Prod}(e_{i-1})[\text{network\_execution\_origin}]$$
- Rebinds request-scoped IP from network execution origin
- Requires `network_execution_origin` produced at previous hop

### 6.3 IDENTITY_DERIVATION / ROLE_ASSUMPTION
$$\text{IDENTITY}(v): \quad \mathcal{P}_i[v] = \text{Prod}(e_{i-1})[v]$$
- Principal attributes derived from assumed role
- Principal tags reset; new role's tags become $\mathcal{P}_i$

---

## 6. Feasibility Evaluation Algorithm

### 6.1 Restricted Deterministic Constraint Evaluator (RDCE)

**Input**: `PathEvaluationInput` with hops, transitions, scenario assumptions  
**Output**: `PathEvaluationResult` with status, witness, rationale

### 6.2 Evaluation Procedure

1. **Validate Input**: Hop sequence, transition endpoints, supported transition types
2. **Initialize Stores**: Per-hop $\mathcal{R}, \mathcal{S}, \mathcal{P}, \mathcal{C}$, boolean domains, CIDR constraints
3. **For each hop $i = 1 \to n$**:
   a. Apply frame/carry from $i-1$ (with AssumeRole boundary logic)
   b. Apply transition constraints (EQUAL, PIVOT, IDENTITY)
   c. Evaluate required context predicates (cidr, bool, string, null)
   d. Apply produced context (SET, CLEAR, RESET with metadata validation)
   e. Post-hop commutativity verification (Null, Bool)
4. **Apply IP Resolution**: Static origin, PIVOT rebound, CIDR intersection
5. **Return Result**: SAT (with witness), UNSAT (with contradiction rationale), UNKNOWN (with rationale)

### 6.3 Ablation Flags

| Flag | Effect |
|------|--------|
| `no_lifecycle` | All scopes fresh per hop; no carry-over |
| `no_clear` | Skip CLEAR operations |
| `no_reset` | Skip RESET operations |
| `no_generation` | Force generation=0; skip generation metadata |

---

## 7. Search Integration

### 7.1 Feasibility Factor

$$F(\Phi) = \begin{cases} 1.0 & \text{if SAT or UNKNOWN} \\\\ 0.0 & \text{if UNSAT} \end{cases}$$

### 7.2 Path Score Update

$$p_{\text{worst\_q8}}(P_{n+1}) = \frac{p_{\text{worst\_q8}}(P_n) \times \text{edge\_p\_q8}}{Q8} \times F(\Phi(P_{n+1}))$$

### 7.3 Critical Invariants

1. **Q8 underflow $\neq$ UNSAT**: $p_{\text{worst\_q8}} = 0 \not\implies \text{UNSAT}$
2. **UNKNOWN preserves probability**: $F = 1.0$ for UNKNOWN
3. **Zero pruning in Mode A**: UNSAT logged but not pruned

---

## 8. Soundness and Completeness

### 8.1 Soundness (Mandatory)

$$\text{RDCE}(\Phi) = \text{UNSAT} \implies \Phi \vdash \bot$$

Every UNSAT verdict is a mathematically indisputable contradiction.

### 8.2 Incompleteness (Permitted)

$$\Phi \vdash \bot \;\not\implies\; \text{RDCE}(\Phi) = \text{UNSAT}$$

RDCE returns UNKNOWN for:
- Unsupported operators/keys
- Missing metadata
- Complex/unmodeled constraints

### 8.3 Tier 2 Safe Fragment Registry

| Scope | Key Pattern | Supported Operators |
|-------|-------------|---------------------|
| request | aws:SourceIp | IpAddress, NotIpAddress |
| request | aws:RequestTag/* | StringEquals, Null |
| session | aws:MultiFactorAuthPresent | Bool |
| session | aws:SessionIssuer | StringEquals |
| principal | aws:PrincipalTag/* | StringEquals, Null |
| principal | aws:PrincipalArn | StringEquals |
| config | sts:ExternalId | StringEquals |

---

## 8. Counterexample Definitions (CE1-CE6)

| CE | Description | Expected | Validates |
|----|-------------|----------|-----------|
| CE1 | Compatible CIDR chain | SAT | Static origin, CIDR intersection |
| CE2 | Contradictory CIDR | UNSAT | Disjoint CIDR under static origin |
| CE3 | PIVOT transition | SAT | SourceIp rebinding |
| CE4 | Unsupported metadata | UNKNOWN | Fallback behavior |
| CE5 | Baseline compatibility | UNKNOWN | Zero perturbation |
| CE6 | Principal scope boundary | UNKNOWN | Principal tag reset at AssumeRole |

---

**Document Status**: Complete - Formal methodology documented  
**Date**: 2026-11-04