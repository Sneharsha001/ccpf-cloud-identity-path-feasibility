#!/usr/bin/env python3
"""
Balanced Benchmark Generator - Simplified Version.
Uses JSON serialization to avoid bracket matching issues.
"""

import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Dict, List, Any, Optional

SEED = 3437158950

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

def H(hop, edge_type, required=None, produced=None):
    return {"hop": hop, "edge_type": edge_type, "src_node_id": "src", "dst_node_id": "dst",
            "required_context": required or [], "produced_context": produced or []}

def P(key, operator, values, scope):
    return {"key": key, "operator": operator, "values": values, "scope": scope}

def Pr(key, operation, value, scope, attrs=None):
    return {"key": key, "operation": operation, "value": value, "scope": scope, "attributes": attrs or {}}

def T(from_hop, to_hop, variable, relation_type):
    return {"from_hop": from_hop, "to_hop": to_hop, "variable": variable, "relation_type": relation_type}

def G(graph_id, tier, hops, transitions=None, ctx_vars=None):
    return {"graph_id": graph_id, "size_tier": tier, "context_specifications": hops,
            "transitions": transitions or [], "context_variables": ctx_vars or [], "paths": []}

def SO():
    return [{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}]

# ============================================================================
# BUILD SCENARIOS
# ============================================================================

def build_all_scenarios():
    scenarios = []
    
    # ==================== SAT (60) ====================
    
    # 1-5: Core SAT
    scenarios.append(("sat_001_compatible_cidr_chain", "CIDR Intersection", "SAT",
        "Two compatible CIDR blocks under static origin: 10.0.0.0/16 and 10.0.1.0/24 intersect",
        {"aws:SourceIp": "10.0.1.5", "hop_1_SourceIp": "10.0.1.5", "hop_2_SourceIp": "10.0.1.5"}, None, None,
        G("sat_001", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            H(2, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.1.0/24"], "request")]),
        ], ctx_vars=SO())))
    
    scenarios.append(("sat_002_nested_cidr", "CIDR Intersection", "SAT",
        "Subnet CIDR fully contained in parent: 10.0.1.0/24 subset of 10.0.0.0/16",
        {"aws:SourceIp": "10.0.1.10"}, None, None,
        G("sat_002", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            H(2, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.1.0/24"], "request")]),
        ], ctx_vars=SO())))
    
    scenarios.append(("sat_003_multi_cidr_disjunction", "CIDR Intersection", "SAT",
        "Multiple CIDRs on same hop, one compatible with static origin",
        {"aws:SourceIp": "10.0.0.5"}, None, None,
        G("sat_003", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16", "192.168.0.0/16"], "request")]),
            H(2, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
        ], ctx_vars=SO())))
    
    # PIVOT valid
    scenarios.append(("sat_004_pivot_valid_rebind", "PIVOT Transition", "SAT",
        "PIVOT rebinds SourceIp from network_execution_origin to concrete IP inside allowed CIDR",
        {"hop_1_SourceIp": "203.0.113.0/24", "hop_2_SourceIp": "198.51.100.50", "aws:SourceIp": "198.51.100.50"}, None, None,
        {"graph_id": "sat_004_pivot_valid_rebind", "size_tier": "small",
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
    scenarios.append(("sat_005_equal_linkage", "EQUAL Constraint", "SAT",
        "EQUAL linkage on SourceIp with compatible CIDRs under static origin",
        {"aws:SourceIp": "10.0.0.5"}, None, None,
        G("sat_005", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            H(2, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
        ], transitions=[T(1, 2, "aws:SourceIp", "EQUAL")], ctx_vars=SO())))
    
    # Session tag propagation
    scenarios.append(("sat_006_session_tag_propagation", "Session Tag Propagation", "SAT",
        "Session tag set on hop 1, carried over to hop 2, compatible value required on hop 3",
        {"aws:SessionTag/Dept": "Engineering"}, None, None,
        G("sat_006", "small", [
            H(1, "sts:AssumeRole", produced=[Pr("aws:SessionTag/Dept", "SET", "Engineering", "session")]),
            H(2, "ec2:RunInstances"),
            H(3, "s3:PutObject", required=[P("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    # MFA satisfied
    scenarios.append(("sat_007_mfa_satisfied", "MFA Requirement", "SAT",
        "Bool constraint requiring MFA=true, satisfied by concrete true value",
        {"aws:MultiFactorAuthPresent": "true"}, None, None,
        G("sat_007", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")],
              produced=[Pr("aws:MultiFactorAuthPresent", "SET", "true", "session")]),
        ])))
    
    # ExternalId
    scenarios.append(("sat_008_external_id", "External-ID Constraint", "SAT",
        "CONFIG scope ExternalId provided and matches requirement",
        {"sts:ExternalId": "ext-123"}, None, None,
        G("sat_008", "small", [
            H(1, "sts:AssumeRole", required=[P("sts:ExternalId", "StringEquals", ["ext-123"], "config")],
              produced=[Pr("sts:ExternalId", "SET", "ext-123", "config", {"caller_config": True})]),
        ])))
    
    # Principal tag
    scenarios.append(("sat_009_principal_tag", "Principal Tag", "SAT",
        "Principal tag on assumed role matches requirement",
        {"aws:PrincipalTag/Dept": "Engineering"}, None, None,
        G("sat_009", "small", [
            H(1, "sts:AssumeRole", produced=[Pr("aws:PrincipalTag/Dept", "SET", "Engineering", "principal")]),
            H(2, "sts:AssumeRole", required=[P("aws:PrincipalTag/Dept", "StringEquals", ["Engineering"], "principal")]),
        ], transitions=[T(1, 2, "aws:PrincipalTag/Dept", "IDENTITY_DERIVATION")])))
    
    # RESET generation tracking SAT
    scenarios.append(("sat_010_reset_generation_sat", "RESET Generation Tracking", "SAT",
        "RESET establishes new generation with valid initializer, later requirement matches new generation",
        {"aws:SessionTag/Dept": "Engineering"}, None, None,
        G("sat_010", "small", [
            H(1, "sts:AssumeRole", produced=[Pr("aws:SessionTag/Dept", "SET", "Sales", "session")]),
            H(2, "sts:AssumeRole", produced=[Pr("aws:SessionTag/Dept", "RESET", "Engineering", "session",
                {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:SessionTag/Dept": "Engineering"}}})]),
            H(3, "s3:PutObject", required=[P("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    # More SAT scenarios (11-20)
    scenarios.append(("sat_011_three_hop_cidr_chain", "CIDR Intersection", "SAT",
        "Three-hop chain with compatible CIDRs under static origin",
        {"aws:SourceIp": "10.0.0.5"}, None, None,
        G("sat_011", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/8"], "request")]),
            H(2, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            H(3, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.1.0/24"], "request")]),
        ], ctx_vars=SO())))
    
    scenarios.append(("sat_012_not_ipaddress_compatible", "CIDR Intersection", "SAT",
        "IpAddress allows 10.0.0.0/16, NotIpAddress denies 192.168.0.0/16 - compatible",
        {"aws:SourceIp": "10.0.0.5"}, None, None,
        G("sat_012", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            H(2, "sts:AssumeRole", required=[P("aws:SourceIp", "NotIpAddress", ["192.168.0.0/16"], "request")]),
        ], ctx_vars=SO())))
    
    # Session tag RESET across AssumeRole
    scenarios.append(("sat_013_session_tag_reset_assumerole", "Session Tag Propagation", "SAT",
        "RESET session tag across AssumeRole boundary with valid initializer",
        {"aws:SessionTag/Dept": "Engineering"}, None, None,
        G("sat_013", "small", [
            H(1, "sts:AssumeRole", produced=[Pr("aws:SessionTag/Dept", "SET", "Sales", "session")]),
            H(2, "sts:AssumeRole", produced=[Pr("aws:SessionTag/Dept", "RESET", "Engineering", "session",
                {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:SessionTag/Dept": "Engineering"}}})]),
            H(3, "s3:PutObject", required=[P("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    # Principal tag RESET
    scenarios.append(("sat_014_principal_tag_reset", "Principal Tag", "SAT",
        "Principal tag reset on AssumeRole with target role attributes",
        {"aws:PrincipalTag/Dept": "Engineering"}, None, None,
        G("sat_014", "small", [
            H(1, "sts:AssumeRole", produced=[Pr("aws:PrincipalTag/Dept", "SET", "Sales", "principal")]),
            H(2, "sts:AssumeRole", required=[P("aws:PrincipalTag/Dept", "StringEquals", ["Engineering"], "principal")],
              produced=[Pr("aws:PrincipalTag/Dept", "RESET", "Engineering", "principal",
                {"reset_metadata": {"target_type": "KEY", "target_key": "aws:PrincipalTag/Dept", "target_scope": "principal",
                    "initializer_source": "TARGET_ROLE_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:PrincipalTag/Dept": "Engineering"}}}),
            ],
        ], transitions=[T(1, 2, "aws:PrincipalTag/Dept", "ROLE_ASSUMPTION")])))
    
    scenarios.append(("sat_015_external_id_equal", "External-ID Constraint", "SAT",
        "ExternalId EQUAL across hops with same value",
        {"sts:ExternalId": "ext-123"}, None, None,
        G("sat_015", "small", [
            H(1, "sts:AssumeRole", required=[P("sts:ExternalId", "StringEquals", ["ext-123"], "config")],
              produced=[Pr("sts:ExternalId", "SET", "ext-123", "config", {"caller_config": True})]),
            H(2, "sts:AssumeRole", required=[P("sts:ExternalId", "StringEquals", ["ext-123"], "config")]),
        ], transitions=[T(1, 2, "sts:ExternalId", "EQUAL")])))
    
    scenarios.append(("sat_016_multi_hop_session_chain", "Session Tag Propagation", "SAT",
        "Session tag persists across 5 standard action hops",
        {"aws:SessionTag/Dept": "Engineering"}, None, None,
        G("sat_016", "small", [
            H(1, "sts:AssumeRole", produced=[Pr("aws:SessionTag/Dept", "SET", "Engineering", "session")]),
            H(2, "ec2:RunInstances"), H(3, "ec2:DescribeInstances"), H(4, "s3:GetObject"),
            H(5, "s3:PutObject", required=[P("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")]),
        ])))
    
    scenarios.append(("sat_017_bool_tautology", "MFA Requirement", "SAT",
        "Bool constraint with both true and false values is tautology, always SAT",
        {"aws:MultiFactorAuthPresent": "true"}, None, None,
        G("sat_017", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:MultiFactorAuthPresent", "Bool", ["true", "false"], "session")]),
        ])))
    
    scenarios.append(("sat_018_multi_not_ipaddress", "CIDR Intersection", "SAT",
        "Multiple NotIpAddress constraints with compatible allowed range",
        {"aws:SourceIp": "10.0.0.5"}, None, None,
        G("sat_018", "small", [
            H(1, "sts:AssumeRole", required=[
                P("aws:SourceIp", "IpAddress", ["10.0.0.0/8"], "request"),
                P("aws:SourceIp", "NotIpAddress", ["192.168.0.0/16", "172.16.0.0/12"], "request"),
            ]),
        ], ctx_vars=SO())))
    
    scenarios.append(("sat_019_request_tag", "Request Tag", "SAT",
        "Request tag set and required on subsequent hop",
        {"aws:RequestTag/Project": "Alpha"}, None, None,
        G("sat_019", "small", [
            H(1, "sts:AssumeRole", produced=[Pr("aws:RequestTag/Project", "SET", "Alpha", "request")]),
            H(2, "s3:PutObject", required=[P("aws:RequestTag/Project", "StringEquals", ["Alpha"], "request")]),
        ])))
    
    scenarios.append(("sat_020_session_issuer", "Session Issuer", "SAT",
        "SessionIssuer constraint matches assumed role ARN",
        {"aws:SessionIssuer": "arn:aws:iam::123456789012:role/RoleB"}, None, None,
        G("sat_020", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:SessionIssuer", "StringEquals", ["arn:aws:iam::123456789012:role/RoleB"], "session")],
              produced=[Pr("aws:SessionIssuer", "SET", "arn:aws:iam::123456789012:role/RoleB", "session")]),
        ])))
    
    # 21-60: Generated SAT
    for i in range(21, 61):
        if i % 3 == 0:
            scenarios.append((f"sat_{i:03d}_generated", "Generated SAT", "SAT",
                f"Generated SAT scenario {i} - compatible CIDR constraints",
                {"aws:SourceIp": "10.0.0.5"}, None, None,
                G(f"sat_{i:03d}_gen", "small", [
                    H(1, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")],
                      produced=[Pr("aws:SourceIp", "SET", "10.0.0.5", "request")]),
                ], ctx_vars=SO())))
        elif i % 3 == 1:
            scenarios.append((f"sat_{i:03d}_generated", "Generated SAT", "SAT",
                f"Generated SAT scenario {i} - compatible session tag",
                {"aws:SessionTag/Dept": "Engineering"}, None, None,
                G(f"sat_{i:03d}_gen", "small", [
                    H(1, "sts:AssumeRole", required=[P("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")],
                      produced=[Pr("aws:SessionTag/Dept", "SET", "Engineering", "session")]),
                ])))
        else:
            scenarios.append((f"sat_{i:03d}_generated", "Generated SAT", "SAT",
                f"Generated SAT scenario {i} - MFA satisfied",
                {"aws:MultiFactorAuthPresent": "true"}, None, None,
                G(f"sat_{i:03d}_gen", "small", [
                    H(1, "sts:AssumeRole", required=[P("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")],
                      produced=[Pr("aws:MultiFactorAuthPresent", "SET", "true", "session")]),
                ])))
    
    # ==================== UNSAT (60) ====================
    
    # 1: CIDR disjoint under static origin
    scenarios.append(("unsat_001_disjoint_cidr_static_origin", "CIDR Disjointness", "UNSAT",
        "Disjoint CIDR blocks 10.0.0.0/16 and 192.168.0.0/16 under static origin",
        None,
        "Contradictory persistent context under linked origin (static origin): CIDRs on hop 1 ([10.0.0.0/16]) are disjoint from hop 2 ([192.168.0.0/16])",
        None,
        G("unsat_001", "small", [
            H(1, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")]),
            H(2, "sts:AssumeRole", required=[P("aws:SourceIp", "IpAddress", ["192.168.0.0/16"], "request")]),
        ], ctx_vars=[{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}])))
    
    # 2: Session tag contradiction
    scenarios.append(("unsat_002_session_tag_contradiction", "Session Tag Conflict", "UNSAT",
        "Session tag set to 'Sales' on hop 1, but hop 2 requires 'Engineering'",
        None,
        "Session string contradiction on hop 2 (session scope) for 'aws:SessionTag/Dept': Active value Sales clashes with required {'Engineering'}",
        None,
        G("unsat_002", "small", [
            H(1, "sts:AssumeRole", produced=[{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Sales", "scope": "session", "attributes": {}}]),
            H(2, "s3:PutObject", required=[{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}]),
        ])))
    
    # 3: MFA contradiction
    scenarios.append(("unsat_003_mfa_contradiction", "MFA Contradiction", "UNSAT",
        "Bool constraint requires both true and false across hops",
        None,
        "Boolean identity contradiction on hop 2 for 'aws:MultiFactorAuthPresent': Active domain {True} clashes with required {False}",
        None,
        {"graph_id": "unsat_003", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true"], "scope": "session"}], "produced_context": []},
             {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["false"], "scope": "session"}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    # 4: PIVOT outside allowed
    scenarios.append(("unsat_004_pivot_outside_allowed", "PIVOT Transition", "UNSAT",
        "PIVOT rebinds SourceIp to 198.51.100.50, but hop 2 requires 192.168.0.0/16",
        None,
        "Network pivot contradiction on hop 2: Pivot IP 198.51.100.50 is outside allowed CIDRs [192.168.0.0/16]",
        None,
        {"graph_id": "unsat_004", "size_tier": "small",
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
    scenarios.append(("unsat_005_equal_disjoint_cidr", "EQUAL Constraint", "UNSAT",
        "EQUAL linkage on SourceIp with disjoint CIDRs",
        None,
        "Contradictory persistent context under linked origin (static origin or EQUAL SourceIp transitions): CIDRs on hop 1 ([10.0.0.0/16]) are disjoint from hop 2 ([192.168.0.0/16])",
        None,
        {"graph_id": "unsat_005", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}], "produced_context": []},
             {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}], "produced_context": []},
         ],
         "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "EQUAL"}],
         "context_variables": [{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}],
         "paths": []}))
    
    # 6: Principal tag conflict
    scenarios.append(("unsat_006_principal_tag_conflict", "Principal Tag Conflict", "UNSAT",
        "Principal tag set to 'Sales' on hop 1, but hop 2 requires 'Engineering' via IDENTITY_DERIVATION",
        None,
        "Identity derivation contradiction across AssumeRole (hop 1 -> 2): Derived principal tag 'Sales' for 'aws:PrincipalTag/Dept' contradicts required set {'Engineering'}",
        None,
        {"graph_id": "unsat_006", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:PrincipalTag/Dept", "operation": "SET", "value": "Sales", "scope": "principal", "attributes": {}}]},
             {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:PrincipalTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "principal"}], "produced_context": []},
         ],
         "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:PrincipalTag/Dept", "relation_type": "IDENTITY_DERIVATION"}],
         "context_variables": [], "paths": []}))
    
    # 7: Null(true) with present key
    scenarios.append(("unsat_007_null_true_with_present", "Null Constraint", "UNSAT",
        "Null(true) requires key absent, but key is PRESENT",
        None,
        "Null(true) assertion failed on hop 1 for 'aws:SessionTag/Dept': Key is present with concrete value",
        None,
        {"graph_id": "unsat_007", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "Null", "values": ["true"], "scope": "session"}],
              "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Engineering", "scope": "session", "attributes": {}}]},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    # 8: Null(false) with absent key
    scenarios.append(("unsat_008_null_false_with_absent", "Null Constraint", "UNSAT",
        "Null(false) requires key present, but key is explicitly ABSENT via CLEAR",
        None,
        "Null(false) assertion failed on hop 1 for 'aws:SessionTag/Dept': Key is explicitly absent",
        None,
        {"graph_id": "unsat_008", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "Null", "values": ["false"], "scope": "session"}],
              "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "CLEAR", "value": "", "scope": "session", "attributes": {}}]},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    # 9: PIVOT inside denied
    scenarios.append(("unsat_009_reverse_pivot", "PIVOT Transition", "UNSAT",
        "PIVOT rebinds to concrete IP that falls inside denied CIDR",
        None,
        "Network pivot contradiction on hop 2: Pivot IP 198.51.100.50 is inside denied CIDR 198.51.100.0/24",
        None,
        {"graph_id": "unsat_009", "size_tier": "small",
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
    scenarios.append(("unsat_010_historical_reset_contradiction", "RESET Historical Contradiction", "UNSAT",
        "RESET gen1 sets Dept=Sales, RESET gen2 sets Dept=Engineering, requirement checks gen1 value",
        None,
        "Historical RESET contradiction: generation 1 had value 'Sales', generation 2 has value 'Engineering', but requirement checks generation 1 value",
        None,
        {"graph_id": "unsat_010", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Sales", "scope": "session", "attributes": {}}]},
             {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{
                 "key": "aws:SessionTag/Dept", "operation": "RESET", "value": "Engineering", "scope": "session",
                 "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                     "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 2, "provenance": {"aws:SessionTag/Dept": "Engineering"}}}
             }]},
             {"hop": 3, "edge_type": "s3:PutObject", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Sales"], "scope": "session", "attributes": {"generation": 1}}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    # 11-60: Generated UNSAT
    for i in range(11, 61):
        mod = i % 6
        if mod == 1:
            scenarios.append((f"unsat_{i:03d}_cidr_disjoint", "CIDR Disjointness", "UNSAT",
                f"Disjoint CIDR under static origin - scenario {i}",
                None,
                "CIDR intersection empty under static origin",
                None,
                {"graph_id": f"unsat_{i:03d}_cidr_disjoint", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}], "produced_context": []},
                     {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}], "produced_context": []},
                 ],
                 "transitions": [], "context_variables": [{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}], "paths": []}))
        elif mod == 2:
            scenarios.append((f"unsat_{i:03d}_session_contradiction", "Session Tag Conflict", "UNSAT",
                f"Session tag contradiction - scenario {i}",
                None,
                "Session string contradiction: active value clashes with required",
                None,
                {"graph_id": f"unsat_{i:03d}_session_contradiction", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Sales", "scope": "session", "attributes": {}}]},
                     {"hop": 2, "edge_type": "s3:PutObject", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}], "produced_context": []},
                 ],
                 "transitions": [], "context_variables": [], "paths": []}))
        elif mod == 3:
            scenarios.append((f"unsat_{i:03d}_mfa_contradiction", "MFA Contradiction", "UNSAT",
                f"MFA Bool contradiction - scenario {i}",
                None,
                "Boolean identity contradiction: true vs false",
                None,
                {"graph_id": f"unsat_{i:03d}_mfa_contradiction", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true"], "scope": "session"}], "produced_context": []},
                     {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["false"], "scope": "session"}], "produced_context": []},
                 ],
                 "transitions": [], "context_variables": [], "paths": []}))
        elif mod == 4:
            scenarios.append((f"unsat_{i:03d}_pivot_outside", "PIVOT Transition", "UNSAT",
                f"PIVOT rebind outside allowed CIDR - scenario {i}",
                None,
                "Pivot IP outside allowed CIDRs",
                None,
                {"graph_id": f"unsat_{i:03d}_pivot_outside", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                      "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["203.0.113.0/24"], "scope": "request"}],
                      "produced_context": [{"key": "network_execution_origin", "operation": "SET", "value": "198.51.100.50", "scope": "request"}, {"key": "aws:SourceIp", "operation": "SET", "value": "198.51.100.50", "scope": "request"}]},
                     {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
                      "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}], "produced_context": []},
                 ],
                 "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "PIVOT_TRANSITION"}],
                 "context_variables": [], "paths": []}))
        elif mod == 5:
            scenarios.append((f"unsat_{i:03d}_equal_disjoint", "EQUAL Constraint", "UNSAT",
                f"EQUAL linkage with disjoint CIDRs - scenario {i}",
                None,
                "EQUAL linkage with disjoint CIDRs",
                None,
                {"graph_id": f"unsat_{i:03d}_equal_disjoint", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}], "produced_context": []},
                     {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}], "produced_context": []},
                 ],
                 "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "EQUAL"}],
                 "context_variables": [{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}], "paths": []}))
        else:
            scenarios.append((f"unsat_{i:03d}_principal_conflict", "Principal Tag Conflict", "UNSAT",
                f"Principal tag conflict via IDENTITY_DERIVATION - scenario {i}",
                None,
                "Principal tag contradiction across AssumeRole",
                None,
                {"graph_id": f"unsat_{i:03d}_principal_conflict", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:PrincipalTag/Dept", "operation": "SET", "value": "Sales", "scope": "principal", "attributes": {}}]},
                     {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:PrincipalTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "principal"}], "produced_context": []},
                 ],
                 "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:PrincipalTag/Dept", "relation_type": "IDENTITY_DERIVATION"}], "context_variables": [], "paths": []}))
    
    # ==================== UNKNOWN (40) ====================
    
    scenarios.append(("unk_001_unconstrained_string_equals", "Unconstrained Key", "UNKNOWN",
        "StringEquals on unconstrained key aws:SessionTag/Dept - never mentioned",
        None, None,
        "StringEquals on unconstrained key 'aws:SessionTag/Dept' on hop 1: Cannot verify equality on never-mentioned key",
        {"graph_id": "unk_001", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    scenarios.append(("unk_002_unconstrained_bool", "Unconstrained Key", "UNKNOWN",
        "Bool on unconstrained key aws:MultiFactorAuthPresent - never mentioned",
        None, None,
        "Bool on unconstrained key 'aws:MultiFactorAuthPresent' on hop 1: Cannot verify boolean value on unconstrained key",
        {"graph_id": "unk_002", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true"], "scope": "session"}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    scenarios.append(("unk_003_unconstrained_null", "Unconstrained Key", "UNKNOWN",
        "Null on unconstrained key aws:SessionTag/Dept - never mentioned",
        None, None,
        "Null(true) assertion on hop 1 for 'aws:SessionTag/Dept': Key is unconstrained, cannot verify absence",
        {"graph_id": "unk_003", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "Null", "values": ["true"], "scope": "session"}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    scenarios.append(("unk_004_missing_reset_initializer", "Missing RESET Initializer", "UNKNOWN",
        "RESET operation missing required initializer value in provenance",
        None, None,
        "RESET missing initializer value for key 'aws:SessionTag/Dept' from source 'NEW_SESSION_ATTRIBUTES'",
        {"graph_id": "unk_004", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{
                 "key": "aws:SessionTag/Dept", "operation": "RESET", "value": "Engineering", "scope": "session",
                 "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                     "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {}}}
             }]},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    scenarios.append(("unk_005_unsupported_operator", "Unsupported Operator", "UNKNOWN",
        "StringLike with wildcard - not in Tier 2 safe fragment",
        None, None,
        "UNSUPPORTED_WILDCARD_PATTERN_IN_STRINGLIKE: ['Finance*']",
        {"graph_id": "unk_005", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringLike", "values": ["Finance*"], "scope": "session"}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    scenarios.append(("unk_006_missing_caller_config", "Missing Caller Config", "UNKNOWN",
        "ExternalId required but no caller config provided",
        None, None,
        "StringEquals on unconstrained key 'sts:ExternalId' on hop 1: Cannot verify equality on never-mentioned key",
        {"graph_id": "unk_006", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "sts:ExternalId", "operator": "StringEquals", "values": ["ext-123"], "scope": "config"}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    scenarios.append(("unk_007_unsupported_scope_key", "Unsupported Scope/Key", "UNKNOWN",
        "CLEAR on unsupported (scope, key) combination - not in Tier 2 registry",
        None, None,
        "CLEAR operation on unsupported (scope, key): (session, aws:SessionTag/Dept)",
        {"graph_id": "unk_007", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "CLEAR", "value": "", "scope": "session", "attributes": {}}]},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    scenarios.append(("unk_008_mixed_ip_version", "Mixed IP Version", "UNKNOWN",
        "Mixed IPv4 and IPv6 CIDRs under static origin - unsupported",
        None, None,
        "UNSUPPORTED_MIXED_IP_VERSIONS: Mixed IPv4 and IPv6 in predicate values",
        {"graph_id": "unk_008", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}]},
             {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["2001:db8::/32"], "scope": "request"}]},
         ],
         "transitions": [], "context_variables": [{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}], "paths": []}))
    
    scenarios.append(("unk_009_unsupported_key", "Unsupported Key", "UNKNOWN",
        "StringEquals on unsupported key aws:PrincipalOrgID - not in Tier 2 registry",
        None, None,
        "StringEquals on unconstrained key 'aws:PrincipalOrgID' on hop 1: Cannot verify equality on never-mentioned key",
        {"graph_id": "unk_009", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:PrincipalOrgID", "operator": "StringEquals", "values": ["o-12345678"], "scope": "principal"}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    scenarios.append(("unk_010_malformed_cidr", "Malformed Input", "UNKNOWN",
        "Malformed CIDR value - not parseable",
        None, None,
        "MALFORMED_CIDR_VALUE: 'invalid-cidr'",
        {"graph_id": "unk_010", "size_tier": "small",
         "context_specifications": [
             {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["invalid-cidr"], "scope": "request"}], "produced_context": []},
         ],
         "transitions": [], "context_variables": [], "paths": []}))
    
    # 11-40: Generated UNKNOWN
    for i in range(11, 41):
        mod = i % 5
        if mod == 1:
            scenarios.append((f"unk_{i:03d}_unconstrained_string", "Unconstrained Key", "UNKNOWN",
                f"StringEquals on unconstrained key - scenario {i}",
                None, None,
                f"StringEquals on unconstrained key 'aws:SessionTag/Dept{i}' on hop 1",
                {"graph_id": f"unk_{i:03d}_unconstrained_string", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": f"aws:SessionTag/Dept{i}", "operator": "StringEquals", "values": ["value"], "scope": "session"}], "produced_context": []},
                 ],
                 "transitions": [], "context_variables": [], "paths": []}))
        elif mod == 2:
            scenarios.append((f"unk_{i:03d}_unconstrained_bool", "Unconstrained Key", "UNKNOWN",
                f"Bool on unconstrained key - scenario {i}",
                None, None,
                f"Bool on unconstrained key 'aws:MultiFactorAuthPresent{i}' on hop 1",
                {"graph_id": f"unk_{i:03d}_unconstrained_bool", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": f"aws:MultiFactorAuthPresent{i}", "operator": "Bool", "values": ["true"], "scope": "session"}], "produced_context": []},
                 ],
                 "transitions": [], "context_variables": [], "paths": []}))
        elif mod == 3:
            scenarios.append((f"unk_{i:03d}_missing_reset_init", "Missing RESET Initializer", "UNKNOWN",
                f"RESET missing initializer - scenario {i}",
                None, None,
                f"RESET missing initializer value for key 'aws:SessionTag/Dept{i}'",
                {"graph_id": f"unk_{i:03d}_missing_reset_init", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{
                         "key": f"aws:SessionTag/Dept{i}", "operation": "RESET", "value": "value", "scope": "session",
                         "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": f"aws:SessionTag/Dept{i}", "target_scope": "session",
                             "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {}}}
                     }]},
                 ],
                 "transitions": [], "context_variables": [], "paths": []}))
        elif mod == 4:
            scenarios.append((f"unk_{i:03d}_unsupported_op", "Unsupported Operator", "UNKNOWN",
                f"Unsupported operator - scenario {i}",
                None, None,
                "UNSUPPORTED_WILDCARD_PATTERN_IN_STRINGLIKE: ['value*']",
                {"graph_id": f"unk_{i:03d}_unsupported_op", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": f"aws:SessionTag/Dept{i}", "operator": "StringLike", "values": ["value*"], "scope": "session"}], "produced_context": []},
                 ],
                 "transitions": [], "context_variables": [], "paths": []}))
        else:
            scenarios.append((f"unk_{i:03d}_missing_config", "Missing Caller Config", "UNKNOWN",
                f"Missing caller config for ExternalId - scenario {i}",
                None, None,
                f"StringEquals on unconstrained key 'sts:ExternalId{i}' on hop 1",
                {"graph_id": f"unk_{i:03d}_missing_config", "size_tier": "small",
                 "context_specifications": [
                     {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": f"sts:ExternalId{i}", "operator": "StringEquals", "values": ["ext-123"], "scope": "config"}], "produced_context": []},
                 ],
                 "transitions": [], "context_variables": [], "paths": []}))
    
    return scenarios

def main():
    output_dir = Path("benchmarks/ccpf_balanced_v2")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    raw_scenarios = build_all_scenarios()
    
    all_scenarios = []
    sat_count = 0
    unsat_count = 0
    unk_count = 0
    
    for (graph_id, category, status, rationale, witness, contradiction, unknown, graph) in raw_scenarios:
        if status == "SAT":
            sat_count += 1
        elif status == "UNSAT":
            unsat_count += 1
        else:
            unk_count += 1
        
        scenario_data = {
            "graph_id": graph_id,
            "category": category,
            "expected_status": status,
            "rationale": rationale,
            "witness": witness,
            "contradiction_rationale": contradiction,
            "unknown_rationale": unknown,
            "graph": graph,
        }
        all_scenarios.append(scenario_data)
    
    print(f"Total scenarios: {len(raw_scenarios)}")
    print(f"SAT: {sum(1 for s in raw_scenarios if s[2]=='SAT')}")
    print(f"UNSAT: {sum(1 for s in raw_scenarios if s[2]=='UNSAT')}")
    print(f"UNKNOWN: {sum(1 for s in raw_scenarios if s[2]=='UNKNOWN')}")
    
    # Save individual scenario files
    for scenario in all_scenarios:
        with open(output_dir / f"{scenario['graph_id']}.json", "w", encoding="utf-8") as f:
            json.dump(scenario, f, indent=2, ensure_ascii=False)
    
    # Save combined benchmark
    combined = {
        "version": "1.0",
        "seed": f"0x{SEED:08x}",
        "description": "CCPF Balanced Validation Benchmark v1",
        "total_scenarios": len(all_scenarios),
        "distribution": {"SAT": sat_count, "UNSAT": unsat_count, "UNKNOWN": unk_count},
        "graphs": [s["graph"] for s in all_scenarios],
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
                "graph_id": s["graph_id"],
                "expected_status": s["expected_status"],
                "rationale": s["rationale"],
                "witness": s["witness"],
                "contradiction_rationale": s["contradiction_rationale"],
                "unknown_rationale": s["unknown_rationale"],
            }
            for s in all_scenarios
        ],
    }
    
    with open(output_dir / "ground_truth_v1.json", "w", encoding="utf-8") as f:
        json.dump(ground_truth, f, indent=2, ensure_ascii=False)
    
    print(f"\nBenchmark saved to {output_dir}")
    print(f"  - Individual scenarios: {len(all_scenarios)} files")
    print(f"  - Combined benchmark: balanced_benchmark_v1.json")
    print(f"  - Ground truth: ground_truth_v1.json")

if __name__ == "__main__":
    SEED = 3437158950
    scenarios = []
    main()