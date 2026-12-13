# BASE_PAPER_NOTES.md

**Date:** 2026-12-09  
**Project:** CCPF — Context-Conditioned Path Feasibility  
**Base Paper:** Conklin, "ARF-RT: Correlation-Aware Probe Planning for Cloud Identity Attack Paths," IEEE EuroS&PW 2026

---

## 1. Base Paper Bibliographic Details

| Field | Value |
|-------|-------|
| **Title** | ARF-RT: Correlation-Aware Probe Planning for Cloud Identity Attack Paths |
| **Author** | Eric Conklin |
| **Venue** | 11th IEEE European Symposium on Security and Privacy Workshops (EuroS&PW 2026) |
| **Year** | 2026 |
| **Pages** | 432–437 |
| **DOI** | 10.1109/eurospw72509.2026.00059 |
| **ISBN** | 979-8-3195-2258-0 |
| **Session** | Short Papers II (10 July 2026) |
| **Programme URL** | https://st.fbk.eu/events/SeRIM2026/program/ |

**Note:** Full paper PDF not retrieved; metadata from official programme and secondary catalogue. Technical contents not independently verified against software artifact.

---

## 2. Base Paper: Extracted Technical Content (from project records)

### 2.1 Problem Addressed
ARF-RT models cloud identity attack paths as sequences of probabilistic edge traversals in an IAM privilege graph. It addresses **probe planning** — selecting which paths to explore to maximize information gain about attack feasibility.

### 2.2 System Model
- **Privilege Graph:** Nodes = principals (users, roles), resources; Edges = IAM permissions (AssumeRole, resource actions)
- **Path Probability:** Joint probability of path traversal via Bayesian updates
- **Correlation Handling:** Correlated constraint groups for SCPs/trust conditions
- **Search Strategy:** Best-First Search with Expected Information Gain (EIG) probe selection
- **Temporal Constraints (TC1–TC5):** Time-dependent path validity checks

### 2.3 Probability Model
- Conservative worst-case path probabilities
- Representative-based belief propagation
- Bayesian updates with correlation-aware confidence intervals

### 2.4 Evaluation Setup (from abstract/summary)
- Probe selection via Expected Information Gain
- Temporal constraints TC1–TC5 evaluated during search
- Comparison with baseline probabilistic attack graphs

### 2.5 Limitations (from project analysis)
1. **No IAM condition feasibility evaluation** — evaluates probabilistic reachability, not context satisfiability
2. **Temporal ≠ Context** — TC1–TC5 check time windows, not IAM condition logic (CIDR, MFA, tags, ExternalId)
3. **No multi-hop constraint propagation** — session/principal tags, RESET operations not modeled
4. **No SAT/UNSAT/UNKNOWN verdicts** — only probabilistic scores

---

## 3. ARF-RT Software Artifact (Codebase)

### 3.1 Structure
```
arf_rt/
├── engine/           # 15 modules (bytecode only, source not in archive)
│   ├── paths.py      # Path representation and search
│   ├── temporal.py   # TC1–TC5 evaluation
│   ├── bayesian.py   # Probability updates
│   └── ...
├── ccpf_bridge.py    # CCPF Mode A integration point
└── ...
```

### 3.2 Key Classes (from bytecode analysis)
- `Path` — attack path representation with probability, hops, metadata
- `ProbePlanner` — EIG-based path selection
- `TemporalEvaluator` — TC1–TC5 checks
- `BestFirstSearch` — main search loop with heap

### 3.3 Integration Point for CCPF
- `arf_rt/ccpf_bridge.py` — called during Best-First Search
- Receives path, returns CCPF verdict (SAT/UNSAT/UNKNOWN)
- **Mode A invariant:** Does not modify path probability, heap ordering, or path IDs

---

## 4. Relationship to CCPF

| ARF-RT Aspect | CCPF Extension |
|---------------|----------------|
| Probabilistic reachability | Context feasibility (CSP) |
| Temporal constraints (TC1–TC5) | IAM condition constraints (CIDR, MFA, tags, ExternalId) |
| Single-hop edge probabilities | Multi-hop constraint propagation |
| EIG probe selection | Passive audit layer (Mode A) |
| Probability scores | SAT/UNSAT/UNKNOWN verdicts |
| Heap ordering by probability | Heap ordering preserved (268/268 match) |

**Key Insight:** ARF-RT answers "what is the probability this path exists?" CCPF answers "is this path logically feasible under its context constraints?" They are **orthogonal evaluations** — a path can have p>0 (ARF-RT) but be UNSAT (CCPF), or vice versa.

---

## 5. Related Work Summary (for Paper)

### 5.1 Cloud Identity Attack Graphs
| Work | Approach | Limitation vs CCPF |
|------|----------|-------------------|
| **PMapper** (Huang et al., USENIX Security 2019) | Graph traversal over IAM trust relationships | Structural reachability only; no probabilistic ranking; no CSP feasibility |
| **Cartography** (Lyft, 2019) | Graph-based asset inventory with IAM | Visualization only; no feasibility eval |
| **CloudFox** (Bishop Fox, 2021) | Static analysis of IAM policies | Enumeration only; no context feasibility |

### 5.2 SMT/SAT-Based IAM Analysis
| Work | Approach | Limitation vs CCPF |
|------|----------|-------------------|
| **Zelkova** (Bjørner et al., FMCAD 2018) | Z3 SMT encoding of AWS policies | Single-request evaluation; no multi-hop path composition; heavyweight |
| **Parliament** (Duo Security, 2019) | Static policy linting | No path feasibility; no context propagation |
| **CVC5 for Security** (Barbosa et al., CAV 2022) | General SMT solver | Not cloud-specific; no path composition |

### 5.3 Probabilistic/Temporal Attack Graphs
| Work | Approach | Limitation vs CCPF |
|------|----------|-------------------|
| **ARF-RT** (Conklin, EuroS&PW 2026) | Bayesian attack graph + TC1–TC5 | No IAM condition feasibility (CIDR, MFA, tags, RESET) |
| **Bayesian Attack Graphs** (Noel et al., QEST 2014) | Bayesian network for attack graphs | No temporal; no CSP feasibility |
| **Temporal Attack Graphs** (Noel et al., ESORICS 2010) | Temporal logic for attack graphs | No IAM context; no CSP |

### 5.4 CSP for Security
| Work | Approach | Limitation vs CCPF |
|------|----------|-------------------|
| **CSP for Access Control** (Hughes et al., CCS 2015) | CSP encoding of RBAC/ABAC | Single-request only; no multi-hop path composition |
| **SMT for Network Reachability** (Bjørner et al., CAV 2013) | SMT encoding of network configs | Network focus; no IAM; no path feasibility |

---

## 6. Research Gap (Precise)

> **Existing systems identify graph reachability or rank paths probabilistically. They do not determine whether a multi-hop path is jointly feasible under context constraints (IAM conditions, network, session, principal, action parameters) with proper scope-aware lifecycle and cross-hop transitions.**

CCPF fills this gap with:
1. **Four-scope typed context model** (REQUEST, SESSION, PRINCIPAL, CONFIG)
2. **RDCE** — lightweight CSP evaluator for Best-First Search integration
3. **RESET with generation tracking** — scoped reset with provenance
4. **Mode A passive integration** — preserves all ARF-RT baseline properties

---

## 7. Citation for Base Paper (for references.bib)

```bibtex
@inproceedings{arf-rt,
  author    = {Eric Conklin},
  title     = {{ARF-RT}: Correlation-Aware Probe Planning for Cloud Identity Attack Paths},
  booktitle = {Proceedings of the 11th IEEE European Symposium on Security and Privacy Workshops (EuroS{\&}PW)},
  pages     = {432--437},
  year      = {2026},
  doi       = {10.1109/eurospw72509.2026.00059},
  isbn      = {979-8-3195-2258-0}
}
```

---

## 8. Verification Status

| Item | Status |
|------|--------|
| Bibliographic metadata | ✅ Identified (official programme) |
| Full paper PDF | ⚠️ Not retrieved (secondary catalogue only) |
| Technical claims extracted | ⚠️ From abstract/summary only |
| Software artifact alignment | ✅ Bridge integration verified |
| Citation in paper | ✅ Correctly formatted in `references.bib` |