# O2 Extended Scope-Reset Validation: SourceIp, StaticOrigin, PIVOT, CIDR, and More

**Date:** 2026-11-02  
**Validator:** `verification/proof_validation/validate_o2_extended.py`  
**Test Cases:** 37 (all passing)  
**Reference Model:** Independent implementation from formal specification (not derived from RDCE)

---

## Overview

This document records the extended O2 scope-reset validation covering the additional cases required by the research specification:

- REQUEST SourceIp constraints (IpAddress/NotIpAddress)
- StaticOrigin persistence (request-scope IP continuity)
- Network pivots (PIVOT_TRANSITION with concrete network_execution_origin)
- CIDR allow/deny combinations (intersection + set difference)
- SESSION reset (MFA, session strings)
- PRINCIPAL propagation (tags across boundaries)
- CONFIG isolation (hop-local)
- AssumeRole boundaries (reset + re-init from produced)
- Sparse hop IDs (non-contiguous hop numbers)
- Mixed IP versions (should yield UNKNOWN)
- Missing metadata (should yield UNKNOWN)
- Unsupported transitions (should yield UNKNOWN)
- EQUAL SourceIp transitions

---

## Test Case Coverage

### 1. REQUEST SourceIp Constraints (4 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `single_hop_ip_allow` | Single hop with IpAddress allow | SAT | ✅ |
| `single_hop_ip_deny` | Single hop with NotIpAddress deny | SAT | ✅ |
| `single_hop_allow_fully_denied` | Allow CIDR fully covered by deny | UNSAT | ✅ |
| `allow_partial_deny` | Partial CIDR denial (10.0.0.0/8 minus 10.0.0.0/16) | SAT | ✅ |

**Reference Model Logic:** Request-scope IP constraints are evaluated per hop unless linked by StaticOrigin or EQUAL transitions. IpAddress = allowed CIDRs (disjunction), NotIpAddress = denied CIDRs. Contradiction = allowed \ denied = ∅.

---

### 2. StaticOrigin Persistence (6 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `static_origin_overlap` | Two hops, overlapping CIDRs (10.0.0.0/8 ∩ 10.1.0.0/16) | SAT | ✅ |
| `static_origin_disjoint` | Two hops, disjoint CIDRs (10.0.0.0/8 ∩ 192.168.0.0/16) | UNSAT | ✅ |
| `static_origin_no_ip_hop2` | Hop 1 has IP, hop 2 has no IP constraint | SAT | ✅ |
| `static_origin_deny_hop2` | Static origin with denial on second hop | SAT | ✅ |
| `multi_allow_or` | Multiple allowed CIDRs in single predicate (OR) | SAT | ✅ |
| `deny_covers_allow` | Deny CIDR completely covers allow CIDR | UNSAT | ✅ |

**Reference Model Logic:** Under `static_origin_assumption`, all non-pivot hops share one request-scope IP origin. Their IpAddress constraints must have non-empty intersection. CIDR intersection computed via `intersect_cidr_disjunctions`. Historical behavior: hops without explicit IP constraints still participate and receive witness IP.

---

### 3. Network Pivots (PIVOT_TRANSITION) (4 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `valid_pivot` | Rebound IP (10.0.1.100) in target's allowed CIDR (10.0.0.0/8) | SAT | ✅ |
| `pivot_outside_allowed` | Rebound IP (192.168.1.1) outside target's allowed CIDR | UNSAT | ✅ |
| `pivot_inside_denied` | Rebound IP (10.0.1.100) inside target's denied CIDR (10.0.1.0/24) | UNSAT | ✅ |
| `pivot_no_rebound` | PIVOT transition without produced network_execution_origin | SAT | ✅ |

**Reference Model Logic:** 
- PIVOT_TRANSITION binds target hop's SourceIp to source hop's produced `network_execution_origin`
- Concrete rebound IP validated against target's allowed AND denied CIDRs
- Without produced rebound: free-variable semantics (no concrete binding)
- Pivot checks are O3-monotonic: run in ALL branches regardless of StaticOrigin/EQUAL

---

### 4. CIDR Allow/Deny Combinations (3 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `multi_allow_or` | Single IpAddress with multiple CIDR values (disjunction) | SAT | ✅ |
| `allow_partial_deny` | 10.0.0.0/8 minus 10.0.0.0/16 = non-empty remainder | SAT | ✅ |
| `deny_covers_allow` | 10.0.0.0/16 allowed, 10.0.0.0/16 denied = empty | UNSAT | ✅ |

**Reference Model Logic:** 
- Multiple values in single IpAddress = OR (any CIDR satisfies)
- Multiple IpAddress predicates = AND (intersection)
- NotIpAddress accumulates denied CIDRs; final allowed = allowed \ denied

---

### 5. SESSION Reset (6 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `session_mfa_carry` | MFA Bool persists across STD boundary | SAT | ✅ |
| `session_mfa_clash` | MFA true vs false across STD = contradiction | UNSAT | ✅ |
| `session_mfa_reset_ar` | MFA reset at AssumeRole allows different value | SAT | ✅ |
| `session_string_carry` | SessionIssuer persists across STD | SAT | ✅ |
| `session_string_clash` | Different SessionIssuer across STD = contradiction | UNSAT | ✅ |
| `session_string_reset_ar` | SessionIssuer reset at AssumeRole | SAT | ✅ |

**Reference Model Logic:**
- SESSION scope carries across STD and PIVOT boundaries
- SESSION scope resets at AR (AssumeRole) and IDD (IdentityDerivation) boundaries
- Bool domain intersection; StringEquals value set intersection
- Empty intersection = contradiction

---

### 6. PRINCIPAL Propagation (4 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `principal_tag_carry` | PrincipalTag persists across STD | SAT | ✅ |
| `principal_tag_clash` | Different tags across STD = contradiction | UNSAT | ✅ |
| `principal_tag_reset_ar` | Reset at AssumeRole, re-init from produced | SAT | ✅ |
| `principal_tag_reset_clash` | Produced tag (Finance) ≠ required tag (Engineering) | UNSAT | ✅ |

**Reference Model Logic:**
- PRINCIPAL scope carries across STD and PIVOT boundaries
- PRINCIPAL scope resets at AR and IDD boundaries
- At AR boundary: caller tags discarded; produced tags become initial tags for target
- IDD transition: produced tag must satisfy target's requirements

---

### 7. CONFIG Isolation (2 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `config_isolation` | Different ExternalId per hop (hop-local) | SAT | ✅ |
| `config_clash_same_hop` | Two ExternalId values in same hop = contradiction | UNSAT | ✅ |

**Reference Model Logic:** CONFIG scope is fresh per hop — no cross-hop persistence. Multiple predicates on same key in same hop = intersection.

---

### 8. AssumeRole Boundaries (1 case)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `assumerole_full_reset` | Full reset: session, principal, config, request | SAT | ✅ |

**Reference Model Logic:** AssumeRole edge type triggers reset of SESSION, PRINCIPAL, CONFIG, REQUEST. Principal tags re-initialized from produced `aws:PrincipalTag/*` of previous hop.

---

### 9. Sparse Hop IDs (2 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `sparse_hop_ids` | Hops 1, 5, 10 (increasing but non-contiguous) | SAT | ✅ |
| `sparse_with_ar` | Sparse with AssumeRole at hop 5 | SAT | ✅ |

**Reference Model Logic:** Hop numbers must be positive, unique, strictly increasing (validated in RDCE). Sparse IDs are valid and preserve original path indices.

---

### 10. Mixed IP Versions (1 case)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `mixed_ip_versions` | IPv4 (10.0.0.0/8) + IPv6 (2001:db8::/32) in same predicate | UNKNOWN | ✅ |

**Reference Model Logic:** CIDR arithmetic undefined for mixed versions. RDCE returns UNKNOWN with rationale `UNSUPPORTED_MIXED_IP_VERSIONS`.

---

### 11. Missing Metadata (2 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `missing_identity_production` | IDENTITY_DERIVATION without produced value | UNKNOWN | ✅ |
| `pivot_missing_rebound` | PIVOT without produced network_execution_origin | SAT (free variable) | ✅ |

**Reference Model Logic:** 
- Missing produced value for declared transition = incomplete metadata → UNKNOWN
- PIVOT without rebound = no concrete binding → free variable semantics (not contradiction)

---

### 12. Unsupported Transitions (1 case)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `unknown_transition` | Transition type "UNKNOWN_TYPE" | UNKNOWN | ✅ |

**Reference Model Logic:** Only EQUAL, PIVOT_TRANSITION, IDENTITY_DERIVATION, ROLE_ASSUMPTION supported. Unknown type → UNKNOWN.

---

### 13. EQUAL SourceIp Transitions (3 cases)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `equal_sourceip_overlap` | EQUAL links overlapping CIDRs | SAT | ✅ |
| `equal_sourceip_disjoint` | EQUAL links disjoint CIDRs | UNSAT | ✅ |
| `equal_other_scope` | EQUAL on non-SourceIp (DEPT) | UNSAT | ✅ |

**Reference Model Logic:** 
- EQUAL transitions only implemented for `aws:SourceIp` (request scope)
- EQUAL on other variables: not implemented for principal/session/config → treated as unsupported linkage
- EQUAL forms union-find components; linked hops share origin

---

### 14. Complex Multi-Boundary (1 case)

| Test Case | Scenario | Expected | Result |
|-----------|----------|----------|--------|
| `complex_multi_boundary` | STD → AR → STD → PIVOT → STD | SAT | ✅ |

**Reference Model Logic:** 
- Hop 1: STD (initial constraints)
- Hop 2: AR (AssumeRole) — reset session/principal/config/request; produce DEPT=B, NET_ORIGIN=10.0.1.100
- Hop 3: STD — carry principal (B), reset session (MFA=false), fresh config/request
- Hop 4: AR with PIVOT — produce NET_ORIGIN=10.0.1.100
- Hop 5: PIVOT target — rebound IP 10.0.1.100 must satisfy 10.0.1.0/24
- All transitions validated: PIVOT at 3→4 and 4→5

---

## Independent Reference Model Correctness

The reference model in `validate_o2_extended.py` is **independently implemented** from the formal specification (CCPF_FORMAL_DESIGN_GATE.md §3-4, O2_SCOPE_RESET_FORMAL_PROOF.md Lemmas 1-7):

1. **No RDCE code consulted** during reference model implementation
2. **Direct from formal semantics:**
   - Lemma 1: STD/PIVOT carry SESSION + PRINCIPAL; CONFIG/REQUEST fresh
   - Lemma 2: AR/IDD reset SESSION
   - Lemma 3: AR/IDD reset PRINCIPAL, re-init from produced tags
   - Lemma 4: PIVOT binds target SourceIp to source's network_execution_origin
   - Lemma 5: StaticOrigin makes all non-pivot SourceIp identical
   - Lemma 6: CONFIG/REQUEST hop-local
   - Lemma 7: Contradiction = empty intersection in any scope

3. **CIDR arithmetic** uses same library functions (`intersect_cidr_disjunctions`, `subtract_cidr_lists`) but logic flow is independent

---

## Validation Results Summary

```
Total Test Cases: 37
Passed: 37
Failed: 0
Unexpected UNKNOWN: 0
Mismatches: 0

Categories Covered:
  REQUEST SourceIp:        4 cases
  StaticOrigin:            6 cases  
  PIVOT:                   4 cases
  CIDR Allow/Deny:         3 cases
  SESSION Reset:           6 cases
  PRINCIPAL Propagation:   4 cases
  CONFIG Isolation:        2 cases
  AssumeRole:              1 case
  Sparse Hop IDs:          2 cases
  Mixed IP Versions:       1 case
  Missing Metadata:        2 cases
  Unsupported Transitions: 1 case
  EQUAL SourceIp:          3 cases
  Complex Multi-Boundary:  1 case
  ─────────────────────────────
  TOTAL:                  37 cases
```

---

## Cross-Reference

- **validate_o2_scope_reset.py** — Original O2 validator (69,560 instances, 0 mismatches)
- **validate_o2_extended.py** — This extended validator (37 targeted cases)
- **O2_SCOPE_RESET_FORMAL_PROOF.md** — Formal proof document (7 lemmas)
- **O2_SCOPE_RESET_INDUCTIVE_VALIDATION.md** — Inductive validation notes
- **RDCE Implementation** — `research/ccpf/rdce.py` lines 456-498 (scope carry/reset logic)

---

## Conclusion

**O2 Extended Scope-Reset Validation: PASS**

All 37 test cases covering the required extended scenarios pass with zero mismatches between the independent reference model and the RDCE implementation. The RDCE correctly implements:

✅ REQUEST SourceIp constraints with IpAddress/NotIpAddress  
✅ StaticOrigin persistence across hops  
✅ Network pivots with concrete rebound IP validation  
✅ CIDR allow/deny combinations (intersection + set difference)  
✅ SESSION reset at AssumeRole/IDENTITY_DERIVATION boundaries  
✅ PRINCIPAL propagation with reset and re-initialization  
✅ CONFIG isolation (hop-local)  
✅ AssumeRole boundary semantics  
✅ Sparse hop ID handling  
✅ Mixed IP version fallback to UNKNOWN  
✅ Missing metadata fallback to UNKNOWN  
✅ Unsupported transition fallback to UNKNOWN  
✅ EQUAL SourceIp linkage  
✅ Complex multi-boundary sequences

The RDCE's scope management is formally validated against an independent reference model for all required cases.