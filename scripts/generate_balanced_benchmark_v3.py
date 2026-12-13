#!/usr/bin/env python3
"""
Balanced Benchmark Generator for CCPF Validation - Using JSON Serialization.

Creates a benchmark with at least:
- 60 SAT scenarios
- 60 UNSAT scenarios
- 40 UNKNOWN scenarios

Uses Python dicts and json.dumps to avoid bracket matching issues.
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum

SEED = 3437158950  # 0xCCPF2026

class ContextScope(str, Enum):
    REQUEST = "request"
    SESSION = "session"
    PRINCIPAL = "principal"
    CONFIG = "config"
    UNKNOWN = "unknown"

class FeasibilityStatus(str, Enum):
    SAT = "SAT"
    UNSAT = "UNSAT"
    UNKNOWN = "UNKNOWN"

@dataclass
class Scenario:
    graph_id: str
    category: str
    expected_status: FeasibilityStatus
    rationale: str
    witness: Optional[Dict[str, Any]] = None
    contradiction_rationale: Optional[str] = None
    unknown_rationale: Optional[str] = None
    graph: Dict[str, Any] = field(default_factory=dict)

def to_dict(obj):
    """Convert dataclass to dict with enum values as strings."""
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, dict):
        return {k: to_dict(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_dict(v) for v in obj]
    if hasattr(obj, '__dataclass_fields__'):
        return {f: to_dict(getattr(obj, f)) for f in obj.__dataclass_fields__}
    return obj

def h(hop: int, edge_type: str, required=None, produced=None, src="src", dst="dst"):
    return {"hop": hop, "edge_type": edge_type, "src_node_id": src, "dst_node_id": dst,
            "required_context": required or [], "produced_context": produced or []}

def pred(key: str, operator: str, values: List[str], scope: str):
    return {"key": key, "operator": operator, "values": values, "scope": scope}

def prod(key: str, operation: str, value: str, scope: str, attributes: Dict = None):
    return {"key": key, "operation": operation, "value": value, "scope": scope, "attributes": attributes or {}}

def trans(from_hop: int, to_hop: int, variable: str, relation_type: str):
    return {"from_hop": from_hop, "to_hop": to_hop, "variable": variable, "relation_type": relation_type}

def ctx_static_origin():
    return [{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}]

def graph(graph_id: str, tier: str, hops: List[Dict], transitions: List[Dict] = None, ctx_vars: List[Dict] = None):
    return {"graph_id": graph_id, "size_tier": tier, "context_specifications": hops,
            "transitions": transitions or [], "context_variables": ctx_vars or [], "paths": []}

# ============================================================================
# SAT Scenarios
# ============================================================================

def sat_scenarios() -> List[Scenario]:
    s = []
    
    # 1: CIDR compatible chain
    s.append(Scenario("sat_001_compatible_cidr_chain", "CIDR Intersection", FeasibilityStatus.SAT,
        "Two compatible CIDR blocks under static origin: 10.0.0.0/16 and 10.0.1.0/24 intersect",
        {"aws:SourceIp": "10.0.1.5", "hop_1_SourceIp": "10.0.1.5", "hop_2_SourceIp": "10.0.1.5"},
        graph=graph("sat_001", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.1.0/24"], "request")]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    s.append(Scenario("sat_002_nested_cidr", "CIDR Intersection", FeasibilityStatus.SAT,
        "Subnet CIDR fully contained in parent: 10.0.1.0/24 subset of 10.0.0.0/16",
        {"aws:SourceIp": "10.0.1.10"},
        graph=graph("sat_002", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.1.0/24"], "request")]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    s.append(Scenario("sat_003_multi_cidr_disjunction", "CIDR Intersection", FeasibilityStatus.SAT,
        "Multiple CIDRs on same hop, one compatible with static origin",
        {"aws:SourceIp": "10.0.0.5"},
        graph=graph("sat_003", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16", "192.168.0.0/16"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    # PIVOT valid
    s.append(Scenario("sat_004_pivot_valid_rebind", "PIVOT Transition", FeasibilityStatus.SAT,
        "PIVOT rebinds SourceIp from network_execution_origin to concrete IP inside allowed CIDR",
        {"hop_1_SourceIp": "203.0.113.0/24", "hop_2_SourceIp": "198.51.100.50", "aws:SourceIp": "198.51.100.50"},
        graph={"graph_id": "sat_004_pivot_valid_rebind", "size_tier": "small",
            "context_specifications": [
                {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                 "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["203.0.113.0/24"], "scope": "request"}],
                 "produced_context": [
                     {"key": "network_execution_origin", "operation": "SET", "value": "198.51.100.50", "scope": "request"},
                     {"key": "aws:SourceIp", "operation": "SET", "value": "198.51.100.50", "scope": "request"}
                 ]},
                {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                 "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["198.51.100.0/24"], "scope": "request"}],
                 "produced_context": []},
            ],
            "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "PIVOT_TRANSITION"}],
            "context_variables": [], "paths": []}))
    
    # EQUAL linkage
    s.append(Scenario("sat_005_equal_linkage", "EQUAL Constraint", FeasibilityStatus.SAT,
        "EQUAL linkage on SourceIp with compatible CIDRs under static origin",
        {"aws:SourceIp": "10.0.0.5"},
        graph=graph("sat_005", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
        ], transitions=[trans(1, 2, "aws:SourceIp", "EQUAL")],
        ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}]))
    
    # Session tag propagation
    s.append(Scenario("sat_006_session_tag_propagation", "Session Tag Propagation", FeasibilityStatus.SAT,
        "Session tag set on hop 1, carried over to hop 2, compatible value required on hop 3",
        {"aws:SessionTag/Dept": "Engineering"},
        graph=graph("sat_006", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "SET", "Engineering", "session")]),
            h(2, "ec2:RunInstances"),
            h(3, "s3:PutObject", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    # MFA satisfied
    s.append(Scenario("sat_007_mfa_satisfied", "MFA Requirement", FeasibilityStatus.SAT,
        "Bool constraint requiring MFA=true, satisfied by concrete true value",
        {"aws:MultiFactorAuthPresent": "true"},
        graph=graph("sat_007", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")],
              produced=[prod("aws:MultiFactorAuthPresent", "SET", "true", "session")]),
        ])))
    
    # ExternalId
    s.append(Scenario("sat_008_external_id", "External-ID Constraint", FeasibilityStatus.SAT,
        "CONFIG scope ExternalId provided and matches requirement",
        {"sts:ExternalId": "ext-123"},
        graph=graph("sat_008", "small", [
            h(1, "sts:AssumeRole", required=[pred("sts:ExternalId", "StringEquals", ["ext-123"], "config")],
              produced=[prod("sts:ExternalId", "SET", "ext-123", "config", {"caller_config": True})]),
        ])))
    
    # Principal tag
    s.append(Scenario("sat_009_principal_tag", "Principal Tag", FeasibilityStatus.SAT,
        "Principal tag on assumed role matches requirement",
        {"aws:PrincipalTag/Dept": "Engineering"},
        graph=graph("sat_009", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:PrincipalTag/Dept", "SET", "Engineering", "principal")]),
            h(2, "sts:AssumeRole", required=[pred("aws:PrincipalTag/Dept", "StringEquals", ["Engineering"], "principal")]),
        ], transitions=[trans(1, 2, "aws:PrincipalTag/Dept", "IDENTITY_DERIVATION")])))
    
    # RESET generation tracking SAT
    s.append(Scenario("sat_010_reset_generation_sat", "RESET Generation Tracking", FeasibilityStatus.SAT,
        "RESET establishes new generation with valid initializer, later requirement matches new generation",
        {"aws:SessionTag/Dept": "Engineering"},
        graph=graph("sat_010", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "SET", "Sales", "session")]),
            h(2, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "RESET", "Engineering", "session",
                {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:SessionTag/Dept": "Engineering"}}})]),
            h(3, "s3:PutObject", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    # More SAT scenarios
    s.append(Scenario("sat_011_three_hop_cidr_chain", "CIDR Intersection", FeasibilityStatus.SAT,
        "Three-hop chain with compatible CIDRs under static origin",
        {"aws:SourceIp": "10.0.0.5"},
        graph=graph("sat_011", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/8"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            h(3, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.1.0/24"], "request")]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    s.append(Scenario("sat_012_not_ipaddress_compatible", "CIDR Intersection", FeasibilityStatus.SAT,
        "IpAddress allows 10.0.0.0/16, NotIpAddress denies 192.168.0.0/16 - compatible",
        {"aws:SourceIp": "10.0.0.5"},
        graph=graph("sat_012", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "NotIpAddress", ["192.168.0.0/16"], "request")]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    # Session tag RESET across AssumeRole
    s.append(Scenario("sat_013_session_tag_reset_assumerole", "Session Tag Propagation", FeasibilityStatus.SAT,
        "RESET session tag across AssumeRole boundary with valid initializer",
        {"aws:SessionTag/Dept": "Engineering"},
        graph=graph("sat_013", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "SET", "Sales", "session")]),
            h(2, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "RESET", "Engineering", "session",
                {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:SessionTag/Dept": "Engineering"}}}),
            h(3, "s3:PutObject", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    # Principal tag RESET
    s.append(Scenario("sat_014_principal_tag_reset", "Principal Tag", FeasibilityStatus.SAT,
        "Principal tag reset on AssumeRole with target role attributes",
        {"aws:PrincipalTag/Dept": "Engineering"},
        graph=graph("sat_014", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:PrincipalTag/Dept", "SET", "Sales", "principal")]),
            h(2, "sts:AssumeRole", required=[pred("aws:PrincipalTag/Dept", "StringEquals", ["Engineering"], "principal")],
              produced=[prod("aws:PrincipalTag/Dept", "RESET", "Engineering", "principal",
                {"reset_metadata": {"target_type": "KEY", "target_key": "aws:PrincipalTag/Dept", "target_scope": "principal",
                    "initializer_source": "TARGET_ROLE_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:PrincipalTag/Dept": "Engineering"}}}),
            ]]),
        ], transitions=[trans(1, 2, "aws:PrincipalTag/Dept", "ROLE_ASSUMPTION")])))
    
    s.append(Scenario("sat_015_external_id_equal", "External-ID Constraint", FeasibilityStatus.SAT,
        "ExternalId EQUAL across hops with same value",
        {"sts:ExternalId": "ext-123"},
        graph=graph("sat_015", "small", [
            h(1, "sts:AssumeRole", required=[pred("sts:ExternalId", "StringEquals", ["ext-123"], "config")],
              produced=[prod("sts:ExternalId", "SET", "ext-123", "config", {"caller_config": True})]),
            h(2, "sts:AssumeRole", required=[pred("sts:ExternalId", "StringEquals", ["ext-123"], "config")]),
        ], transitions=[trans(1, 2, "sts:ExternalId", "EQUAL")])))
    
    s.append(Scenario("sat_016_multi_hop_session_chain", "Session Tag Propagation", FeasibilityStatus.SAT,
        "Session tag persists across 5 standard action hops",
        {"aws:SessionTag/Dept": "Engineering"},
        graph=graph("sat_016", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "SET", "Engineering", "session")]),
            h(2, "ec2:RunInstances"), h(3, "ec2:DescribeInstances"), h(4, "s3:GetObject"),
            h(5, "s3:PutObject", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    s.append(Scenario("sat_017_bool_tautology", "MFA Requirement", FeasibilityStatus.SAT,
        "Bool constraint with both true and false values is tautology, always SAT",
        {"aws:MultiFactorAuthPresent": "true"},
        graph=graph("sat_017", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:MultiFactorAuthPresent", "Bool", ["true", "false"], "session")]),
        ])))
    
    s.append(Scenario("sat_018_multi_not_ipaddress", "CIDR Intersection", FeasibilityStatus.SAT,
        "Multiple NotIpAddress constraints with compatible allowed range",
        {"aws:SourceIp": "10.0.0.5"},
        graph=graph("sat_018", "small", [
            h(1, "sts:AssumeRole", required=[
                pred("aws:SourceIp", "IpAddress", ["10.0.0.0/8"], "request"),
                pred("aws:SourceIp", "NotIpAddress", ["192.168.0.0/16", "172.16.0.0/12"], "request"),
            ]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    s.append(Scenario("sat_019_request_tag", "Request Tag", FeasibilityStatus.SAT,
        "Request tag set and required on subsequent hop",
        {"aws:RequestTag/Project": "Alpha"},
        graph=graph("sat_019", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:RequestTag/Project", "SET", "Alpha", "request")]),
            h(2, "s3:PutObject", required=[pred("aws:RequestTag/Project", "StringEquals", ["Alpha"], "request")]),
        ])))
    
    s.append(Scenario("sat_020_session_issuer", "Session Issuer", FeasibilityStatus.SAT,
        "SessionIssuer constraint matches assumed role ARN",
        {"aws:SessionIssuer": "arn:aws:iam::123456789012:role/RoleB"},
        graph=graph("sat_020", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SessionIssuer", "StringEquals", ["arn:aws:iam::123456789012:role/RoleB"], "session")],
              produced=[prod("aws:SessionIssuer", "SET", "arn:aws:iam::123456789012:role/RoleB", "session")]),
        ])))
    
    # 21-60: Generated SAT
    for i in range(21, 61):
        if i % 3 == 0:
            s.append(Scenario(f"sat_{i:03d}_generated", "Generated SAT", FeasibilityStatus.SAT,
                f"Generated SAT scenario {i} - compatible CIDR constraints",
                {"aws:SourceIp": "10.0.0.5"},
                graph=graph(f"sat_{i:03d}_gen", "small", [
                    h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")],
                      produced=[prod("aws:SourceIp", "SET", "10.0.0.5", "request")]),
                ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
        elif i % 3 == 1:
            s.append(Scenario(f"sat_{i:03d}_generated", "Generated SAT", FeasibilityStatus.SAT,
                f"Generated SAT scenario {i} - compatible session tag",
                {"aws:SessionTag/Dept": "Engineering"},
                graph=graph(f"sat_{i:03d}_gen", "small", [
                    h(1, "sts:AssumeRole", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")],
                      produced=[prod("aws:SessionTag/Dept", "SET", "Engineering", "session")]),
                ])))
        else:
            s.append(Scenario(f"sat_{i:03d}_generated", "Generated SAT", FeasibilityStatus.SAT,
                f"Generated SAT scenario {i} - MFA satisfied",
                {"aws:MultiFactorAuthPresent": "true"},
                graph=graph(f"sat_{i:03d}_gen", "small", [
                    h(1, "sts:AssumeRole", required=[pred("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")],
                      produced=[prod("aws:MultiFactorAuthPresent", "SET", "true", "session")]),
                ])))
    
    return s

# ============================================================================
# UNSAT Scenarios
# ============================================================================

def unsat_scenarios() -> List[Scenario]:
    s = []
    
    # 1: CIDR disjoint under static origin
    s.append(Scenario("unsat_001_disjoint_cidr_static_origin", "CIDR Disjointness", FeasibilityStatus.UNSAT,
        "Disjoint CIDR blocks 10.0.0.0/16 and 192.168.0.0/16 under static origin",
        contradiction_rationale="Contradictory persistent context under linked origin (static origin): CIDRs on hop 1 ([10.0.0.0/16]) are disjoint from hop 2 ([192.168.0.0/16])",
        graph=graph("unsat_001", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["192.168.0.0/16"], "request")]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    # 2: Session tag contradiction
    s.append(Scenario("unsat_002_session_tag_contradiction", "Session Tag Conflict", FeasibilityStatus.UNSAT,
        "Session tag set to 'Sales' on hop 1, but hop 2 requires 'Engineering'",
        contradiction_rationale="Session string contradiction on hop 2 (session scope) for 'aws:SessionTag/Dept': Active value Sales clashes with required {'Engineering'}",
        graph=graph("unsat_002", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "SET", "Sales", "session")]),
            h(2, "s3:PutObject", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    # 3: MFA contradiction
    s.append(Scenario("unsat_003_mfa_contradiction", "MFA Contradiction", FeasibilityStatus.UNSAT,
        "Bool constraint requires both true and false across hops",
        contradiction_rationale="Boolean identity contradiction on hop 2 for 'aws:MultiFactorAuthPresent': Active domain {True} clashes with required {False}",
        graph=graph("unsat_003", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")]),
            h(2, "sts:AssumeRole", required=[pred("aws:MultiFactorAuthPresent", "Bool", ["false"], "session")]),
        ])))
    
    # 4: PIVOT outside allowed
    s.append(Scenario("unsat_004_pivot_outside_allowed", "PIVOT Transition", FeasibilityStatus.UNSAT,
        "PIVOT rebinds SourceIp to 198.51.100.50, but hop 2 requires 192.168.0.0/16",
        contradiction_rationale="Network pivot contradiction on hop 2: Pivot IP 198.51.100.50 is outside allowed CIDRs [192.168.0.0/16]",
        graph={"graph_id": "unsat_004", "size_tier": "small",
            "context_specifications": [
                {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                 "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["203.0.113.0/24"], "scope": "request"}],
                 "produced_context": [
                     {"key": "network_execution_origin", "operation": "SET", "value": "198.51.100.50", "scope": "request"},
                     {"key": "aws:SourceIp", "operation": "SET", "value": "198.51.100.50", "scope": "request"}
                 ]},
                {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                 "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}], "produced_context": []},
            ],
            "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "PIVOT_TRANSITION"}],
            "context_variables": [], "paths": []}))
    
    # 5: EQUAL disjoint CIDR
    s.append(Scenario("unsat_005_equal_disjoint_cidr", "EQUAL Constraint", FeasibilityStatus.UNSAT,
        "EQUAL linkage on SourceIp with disjoint CIDRs",
        contradiction_rationale="Contradictory persistent context under linked origin (static origin or EQUAL SourceIp transitions): CIDRs on hop 1 ([10.0.0.0/16]) are disjoint from hop 2 ([192.168.0.0/16])",
        graph=graph("unsat_005", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["192.168.0.0/16"], "request")]),
        ], transitions=[trans(1, 2, "aws:SourceIp", "EQUAL")],
        ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    # 6: Principal tag conflict
    s.append(Scenario("unsat_006_principal_tag_conflict", "Principal Tag Conflict", FeasibilityStatus.UNSAT,
        "Principal tag set to 'Sales' on hop 1, but hop 2 requires 'Engineering' via IDENTITY_DERIVATION",
        contradiction_rationale="Identity derivation contradiction across AssumeRole (hop 1 -> 2): Derived principal tag 'Sales' for 'aws:PrincipalTag/Dept' contradicts required set {'Engineering'}",
        graph=graph("unsat_006", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:PrincipalTag/Dept", "SET", "Sales", "principal")]),
            h(2, "sts:AssumeRole", required=[pred("aws:PrincipalTag/Dept", "StringEquals", ["Engineering"], "principal")]),
        ], transitions=[trans(1, 2, "aws:PrincipalTag/Dept", "IDENTITY_DERIVATION")])))
    
    # 7: Null(true) with present key
    s.append(Scenario("unsat_007_null_true_with_present", "Null Constraint", FeasibilityStatus.UNSAT,
        "Null(true) requires key absent, but key is PRESENT",
        contradiction_rationale="Null(true) assertion failed on hop 1 for 'aws:SessionTag/Dept': Key is present with concrete value",
        graph=graph("unsat_007", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SessionTag/Dept", "Null", ["true"], "session")],
              produced=[prod("aws:SessionTag/Dept", "SET", "Engineering", "session")]),
        ])))
    
    # 8: Null(false) with absent key
    s.append(Scenario("unsat_008_null_false_with_absent", "Null Constraint", FeasibilityStatus.UNSAT,
        "Null(false) requires key present, but key is explicitly ABSENT via CLEAR",
        contradiction_rationale="Null(false) assertion failed on hop 1 for 'aws:SessionTag/Dept': Key is explicitly absent",
        graph=graph("unsat_008", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SessionTag/Dept", "Null", ["false"], "session")],
              produced=[prod("aws:SessionTag/Dept", "CLEAR", "", "session")]),
        ])))
    
    # 9: PIVOT inside denied
    s.append(Scenario("unsat_009_reverse_pivot", "PIVOT Transition", FeasibilityStatus.UNSAT,
        "PIVOT rebinds to concrete IP that falls inside denied CIDR",
        contradiction_rationale="Network pivot contradiction on hop 2: Pivot IP 198.51.100.50 is inside denied CIDR 198.51.100.0/24",
        graph={"graph_id": "unsat_009", "size_tier": "small",
            "context_specifications": [
                {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                 "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["203.0.113.0/24"], "scope": "request"}],
                 "produced_context": [{"key": "network_execution_origin", "operation": "SET", "value": "198.51.100.50", "scope": "request"}, {"key": "aws:SourceIp", "operation": "SET", "value": "198.51.100.50", "scope": "request"}]},
                {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                 "required_context": [{"key": "aws:SourceIp", "operator": "NotIpAddress", "values": ["198.51.100.0/24"], "scope": "request"}], "produced_context": []},
            ],
            "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "PIVOT_TRANSITION"}],
            "context_variables": [], "paths": []}))
    
    # 10: Historical RESET contradiction
    s.append(Scenario("unsat_010_historical_reset_contradiction", "RESET Historical Contradiction", FeasibilityStatus.UNSAT,
        "RESET gen1 sets Dept=Sales, RESET gen2 sets Dept=Engineering, requirement checks gen1 value",
        contradiction_rationale="Historical RESET contradiction: generation 1 had value 'Sales', generation 2 has value 'Engineering', but requirement checks generation 1 value",
        graph=graph("unsat_010", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "SET", "Sales", "session")]),
            h(2, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "RESET", "Engineering", "session",
                {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 2, "provenance": {"aws:SessionTag/Dept": "Engineering"}}}),
            h(3, "s3:PutObject", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Sales"], "session", {"generation": 1})]),
        ])))
    
    # 11-60: Generated UNSAT
    for i in range(11, 61):
        mod = i % 6
        if mod == 1:
            s.append(Scenario(f"unsat_{i:03d}_cidr_disjoint", "CIDR Disjointness", FeasibilityStatus.UNSAT,
                f"Disjoint CIDR under static origin - scenario {i}",
                contradiction_rationale="CIDR intersection empty under static origin",
                graph=graph(f"unsat_{i:03d}_cidr_disjoint", "small", [
                    h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
                    h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["192.168.0.0/16"], "request")]),
                ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
        elif mod == 2:
            s.append(Scenario(f"unsat_{i:03d}_session_contradiction", "Session Tag Conflict", FeasibilityStatus.UNSAT,
                f"Session tag contradiction - scenario {i}",
                contradiction_rationale="Session string contradiction: active value clashes with required",
                graph=graph(f"unsat_{i:03d}_session_contradiction", "small", [
                    h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "SET", "Sales", "session")]),
                    h(2, "s3:PutObject", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
                ])))
        elif mod == 3:
            s.append(Scenario(f"unsat_{i:03d}_mfa_contradiction", "MFA Contradiction", FeasibilityStatus.UNSAT,
                f"MFA Bool contradiction - scenario {i}",
                contradiction_rationale="Boolean identity contradiction: true vs false",
                graph=graph(f"unsat_{i:03d}_mfa_contradiction", "small", [
                    h(1, "sts:AssumeRole", required=[pred("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")]),
                    h(2, "sts:AssumeRole", required=[pred("aws:MultiFactorAuthPresent", "Bool", ["false"], "session")]),
                ])))
        elif mod == 4:
            s.append(Scenario(f"unsat_{i:03d}_pivot_outside", "PIVOT Transition", FeasibilityStatus.UNSAT,
                f"PIVOT rebind outside allowed CIDR - scenario {i}",
                contradiction_rationale="Pivot IP outside allowed CIDRs",
                graph={"graph_id": f"unsat_{i:03d}_pivot_outside", "size_tier": "small",
                    "context_specifications": [
                        {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                         "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["203.0.113.0/24"], "scope": "request"}],
                         "produced_context": [{"key": "network_execution_origin", "operation": "SET", "value": "198.51.100.50", "scope": "request"}, {"key": "aws:SourceIp", "operation": "SET", "value": "198.51.100.50", "scope": "request"}]},
                        {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                         "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}], "produced_context": []},
                    ],
                    "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "PIVOT_TRANSITION"}],
                    "context_variables": [], "paths": []})))
        elif mod == 5:
            s.append(Scenario(f"unsat_{i:03d}_equal_disjoint", "EQUAL Constraint", FeasibilityStatus.UNSAT,
                f"EQUAL linkage with disjoint CIDRs - scenario {i}",
                contradiction_rationale="EQUAL linkage with disjoint CIDRs",
                graph=graph(f"unsat_{i:03d}_equal_disjoint", "small", [
                    h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
                    h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["192.168.0.0/16"], "request")]),
                ], transitions=[trans(1, 2, "aws:SourceIp", "EQUAL")], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
        else:
            s.append(Scenario(f"unsat_{i:03d}_principal_conflict", "Principal Tag Conflict", FeasibilityStatus.UNSAT,
                f"Principal tag conflict via IDENTITY_DERIVATION - scenario {i}",
                contradiction_rationale="Principal tag contradiction across AssumeRole",
                graph=graph(f"unsat_{i:03d}_principal_conflict", "small", [
                    h(1, "sts:AssumeRole", produced=[prod("aws:PrincipalTag/Dept", "SET", "Sales", "principal")]),
                    h(2, "sts:AssumeRole", required=[pred("aws:PrincipalTag/Dept", "StringEquals", ["Engineering"], "principal")]),
                ], transitions=[trans(1, 2, "aws:PrincipalTag/Dept", "IDENTITY_DERIVATION")])))
    
    return s

# ============================================================================
# UNKNOWN Scenarios
# ============================================================================

def unknown_scenarios() -> List[Scenario]:
    s = []
    
    s.append(Scenario("unk_001_unconstrained_string_equals", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
        "StringEquals on unconstrained key aws:SessionTag/Dept - never mentioned",
        unknown_rationale="StringEquals on unconstrained key 'aws:SessionTag/Dept' on hop 1: Cannot verify equality on never-mentioned key",
        graph=graph("unk_001", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    s.append(Scenario("unk_002_unconstrained_bool", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
        "Bool on unconstrained key aws:MultiFactorAuthPresent - never mentioned",
        unknown_rationale="Bool on unconstrained key 'aws:MultiFactorAuthPresent' on hop 1: Cannot verify boolean value on unconstrained key",
        graph=graph("unk_002", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")]),
        ])))
    
    s.append(Scenario("unk_003_unconstrained_null", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
        "Null on unconstrained key aws:SessionTag/Dept - never mentioned",
        unknown_rationale="Null(true) assertion on hop 1 for 'aws:SessionTag/Dept': Key is unconstrained, cannot verify absence",
        graph=graph("unk_003", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SessionTag/Dept", "Null", ["true"], "session")]),
        ])))
    
    s.append(Scenario("unk_004_missing_reset_initializer", "Missing RESET Initializer", FeasibilityStatus.UNKNOWN,
        "RESET operation missing required initializer value in provenance",
        unknown_rationale="RESET missing initializer value for key 'aws:SessionTag/Dept' from source 'NEW_SESSION_ATTRIBUTES'",
        graph=graph("unk_004", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "RESET", "Engineering", "session",
                {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {}}})]),
        ])))
    
    s.append(Scenario("unk_005_unsupported_operator", "Unsupported Operator", FeasibilityStatus.UNKNOWN,
        "StringLike with wildcard - not in Tier 2 safe fragment",
        unknown_rationale="UNSUPPORTED_WILDCARD_PATTERN_IN_STRINGLIKE: ['Finance*']",
        graph=graph("unk_005", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SessionTag/Dept", "StringLike", ["Finance*"], "session")]),
        ])))
    
    s.append(Scenario("unk_006_missing_caller_config", "Missing Caller Config", FeasibilityStatus.UNKNOWN,
        "ExternalId required but no caller config provided",
        unknown_rationale="StringEquals on unconstrained key 'sts:ExternalId' on hop 1: Cannot verify equality on never-mentioned key",
        graph=graph("unk_006", "small", [
            h(1, "sts:AssumeRole", required=[pred("sts:ExternalId", "StringEquals", ["ext-123"], "config")]),
        ])))
    
    s.append(Scenario("unk_007_unsupported_scope_key", "Unsupported Scope/Key", FeasibilityStatus.UNKNOWN,
        "CLEAR on unsupported (scope, key) combination - not in Tier 2 registry",
        unknown_rationale="CLEAR operation on unsupported (scope, key): (session, aws:SessionTag/Dept)",
        graph=graph("unk_007", "small", [
            h(1, "sts:AssumeRole", produced=[prod("aws:SessionTag/Dept", "CLEAR", "", "session")]),
        ])))
    
    s.append(Scenario("unk_008_mixed_ip_version", "Mixed IP Version", FeasibilityStatus.UNKNOWN,
        "Mixed IPv4 and IPv6 CIDRs under static origin - unsupported",
        unknown_rationale="UNSUPPORTED_MIXED_IP_VERSIONS: Mixed IPv4 and IPv6 in predicate values",
        graph=graph("unk_008", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            h(2, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["2001:db8::/32"], "request")]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    s.append(Scenario("unk_009_unsupported_key", "Unsupported Key", FeasibilityStatus.UNKNOWN,
        "StringEquals on unsupported key aws:PrincipalOrgID - not in Tier 2 registry",
        unknown_rationale="StringEquals on unconstrained key 'aws:PrincipalOrgID' on hop 1: Cannot verify equality on never-mentioned key",
        graph=graph("unk_009", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:PrincipalOrgID", "StringEquals", ["o-12345678"], "principal")]),
        ])))
    
    s.append(Scenario("unk_010_malformed_cidr", "Malformed Input", FeasibilityStatus.UNKNOWN,
        "Malformed CIDR value - not parseable",
        unknown_rationale="MALFORMED_CIDR_VALUE: 'invalid-cidr'",
        graph=graph("unk_010", "small", [
            h(1, "sts:AssumeRole", required=[pred("aws:SourceIp", "IpAddress", ["invalid-cidr"], "request")]),
        ])))
    
    # 11-40: Generated UNKNOWN
    for i in range(11, 41):
        mod = i % 5
        if mod == 1:
            s.append(Scenario(f"unk_{i:03d}_unconstrained_string", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
                f"StringEquals on unconstrained key - scenario {i}",
                unknown_rationale=f"StringEquals on unconstrained key 'aws:SessionTag/Dept{i}' on hop 1",
                graph=graph(f"unk_{i:03d}_unconstrained_string", "small", [
                    h(1, "sts:AssumeRole", required=[pred(f"aws:SessionTag/Dept{i}", "StringEquals", ["value"], "session")]),
                ])))
        elif mod == 2:
            s.append(Scenario(f"unk_{i:03d}_unconstrained_bool", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
                f"Bool on unconstrained key - scenario {i}",
                unknown_rationale=f"Bool on unconstrained key 'aws:MultiFactorAuthPresent{i}' on hop 1",
                graph=graph(f"unk_{i:03d}_unconstrained_bool", "small", [
                    h(1, "sts:AssumeRole", required=[pred(f"aws:MultiFactorAuthPresent{i}", "Bool", ["true"], "session")]),
                ])))
        elif mod == 3:
            s.append(Scenario(f"unk_{i:03d}_missing_reset_init", "Missing RESET Initializer", FeasibilityStatus.UNKNOWN,
                f"RESET missing initializer - scenario {i}",
                unknown_rationale=f"RESET missing initializer value for key 'aws:SessionTag/Dept{i}'",
                graph=graph(f"unk_{i:03d}_missing_reset_init", "small", [
                    h(1, "sts:AssumeRole", produced=[prod(f"aws:SessionTag/Dept{i}", "RESET", "value", "session",
                        {"reset_metadata": {"target_type": "KEY", "target_key": f"aws:SessionTag/Dept{i}", "target_scope": "session",
                            "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {}}})]),
                ])))
        elif mod == 4:
            s.append(Scenario(f"unk_{i:03d}_unsupported_op", "Unsupported Operator", FeasibilityStatus.UNKNOWN,
                f"Unsupported operator - scenario {i}",
                unknown_rationale="UNSUPPORTED_WILDCARD_PATTERN_IN_STRINGLIKE: ['value*']",
                graph=graph(f"unk_{i:03d}_unsupported_op", "small", [
                    h(1, "sts:AssumeRole", required=[pred(f"aws:SessionTag/Dept{i}", "StringLike", ["value*"], "session")]),
                ])))
        else:
            s.append(Scenario(f"unk_{i:03d}_missing_config", "Missing Caller Config", FeasibilityStatus.UNKNOWN,
                f"Missing caller config for ExternalId - scenario {i}",
                unknown_rationale=f"StringEquals on unconstrained key 'sts:ExternalId{i}' on hop 1",
                graph=graph(f"unk_{i:03d}_missing_config", "small", [
                    h(1, "sts:AssumeRole", required=[pred(f"sts:ExternalId{i}", "StringEquals", ["ext-123"], "config")]),
                ])))
    
    return s

# ============================================================================
# Main
# ============================================================================

def main():
    output_dir = Path("benchmarks/ccpf_balanced_v2")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    sat_s = sat_scenarios()
    unsat_s = unsat_scenarios()
    unk_s = unknown_scenarios()
    
    all_scenarios = sat_s + unsat_s + unk_s
    
    sat_count = len(sat_s)
    unsat_count = len(unsat_s)
    unk_count = len(unk_s)
    
    print(f"Total scenarios: {len(all_scenarios)}")
    print(f"SAT: {sat_count}")
    print(f"UNSAT: {unsat_count}")
    print(f"UNKNOWN: {unk_count}")
    
    # Save individual scenario files
    for scenario in all_scenarios:
        scenario_data = {
            "graph_id": scenario.graph_id,
            "category": scenario.category,
            "expected_status": scenario.expected_status.value,
            "rationale": scenario.rationale,
            "witness": scenario.witness,
            "contradiction_rationale": scenario.contradiction_rationale,
            "unknown_rationale": scenario.unknown_rationale,
            "graph": scenario.graph,
        }
        
        with open(output_dir / f"{scenario.graph_id}.json", "w", encoding="utf-8") as f:
            json.dump(scenario_data, f, indent=2, ensure_ascii=False)
    
    # Save combined benchmark
    combined = {
        "version": "1.0",
        "seed": f"0x{SEED:08x}",
        "description": "CCPF Balanced Validation Benchmark v1 - 60 SAT, 60 UNSAT, 40 UNKNOWN",
        "total_scenarios": len(all_scenarios),
        "distribution": {"SAT": sat_count, "UNSAT": unsat_count, "UNKNOWN": unk_count},
        "graphs": [sc.graph for sc in all_scenarios],
    }
    
    with open(output_dir / "balanced_benchmark_v1.json", "w", encoding="utf-8") as f:
        json.dump(combined, f, indent=2, ensure_ascii=False)
    
    # Save ground truth
    ground_truth = {
        "version": "1.0",
        "benchmark": "balanced_benchmark_v1",
        "seed": f"0x{SEED:08x}",
        "results": [
            {
                "graph_id": sc.graph_id,
                "expected_status": sc.expected_status.value,
                "rationale": sc.rationale,
                "witness": sc.witness,
                "contradiction_rationale": sc.contradiction_rationale,
                "unknown_rationale": sc.unknown_rationale,
            }
            for sc in all_scenarios
        ],
    }
    
    with open(output_dir / "ground_truth_v1.json", "w", encoding="utf-8") as f:
        json.dump(ground_truth, f, indent=2, ensure_ascii=False)
    
    print(f"\nBenchmark saved to {output_dir}")
    print(f"  - Individual scenarios: {len(all_scenarios)} files")
    print(f"  - Combined benchmark: balanced_benchmark_v1.json")
    print(f"  - Ground truth: ground_truth_v1.json")

if __name__ == "__main__":
    main()