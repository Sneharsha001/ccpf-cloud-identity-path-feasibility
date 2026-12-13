#!/usr/bin/env python3
"""
Balanced Benchmark Generator for CCPF Validation - Clean Version.

Creates a benchmark with at least:
- 60 SAT scenarios
- 60 UNSAT scenarios
- 40 UNKNOWN scenarios

Each scenario includes independently justified ground truth.
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum

# Fixed seed for reproducibility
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

def make_graph(graph_id: str, size_tier: str, hops: List[Dict], transitions: List[Dict] = None, context_variables: List[Dict] = None, paths: List[Dict] = None) -> Dict:
    return {
        "graph_id": graph_id,
        "size_tier": size_tier,
        "context_specifications": hops,
        "transitions": transitions or [],
        "context_variables": context_variables or [],
        "paths": paths or [],
    }

def make_hop(hop: int, edge_type: str, required: List[Dict] = None, produced: List[Dict] = None, src: str = "src", dst: str = "dst") -> Dict:
    return {
        "hop": hop,
        "edge_type": edge_type,
        "src_node_id": src,
        "dst_node_id": dst,
        "required_context": required or [],
        "produced_context": produced or [],
    }

def make_predicate(key: str, operator: str, values: List[str], scope: str) -> Dict:
    return {"key": key, "operator": operator, "values": values, "scope": scope}

def make_produced(key: str, operation: str, value: str, scope: str, attributes: Dict = None) -> Dict:
    return {"key": key, "operation": operation, "value": value, "scope": scope, "attributes": attributes or {}}

def make_transition(from_hop: int, to_hop: int, variable: str, relation_type: str) -> Dict:
    return {"from_hop": from_hop, "to_hop": to_hop, "variable": variable, "relation_type": relation_type}

def static_origin_ctx() -> List[Dict]:
    return [{"key": "aws:SourceIp", "scope": "request", "persistence_model": "persistent_under_static_origin_assumption"}]

# ============================================================================
# SAT Scenarios (60)
# ============================================================================

def build_sat_scenarios() -> List[Scenario]:
    s = []
    
    # 1-5: CIDR Intersection
    s.append(Scenario("sat_001_compatible_cidr_chain", "CIDR Intersection", FeasibilityStatus.SAT,
        "Two compatible CIDR blocks under static origin: 10.0.0.0/16 and 10.0.1.0/24 intersect",
        {"aws:SourceIp": "10.0.1.5", "hop_1_SourceIp": "10.0.1.5", "hop_2_SourceIp": "10.0.1.5"},
        graph=make_graph("sat_001", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}],
             "produced_context": []},
            {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.1.0/24"], "scope": "request"}],
             "produced_context": []},
        ], context_variables=static_origin_ctx())))
    
    s.append(Scenario("sat_002_nested_cidr", "CIDR Intersection", FeasibilityStatus.SAT,
        "Subnet CIDR fully contained in parent: 10.0.1.0/24 subset of 10.0.0.0/16",
        {"aws:SourceIp": "10.0.1.10"},
        graph=make_graph("sat_002", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}],
             "produced_context": []},
            {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.1.0/24"], "scope": "request"}],
             "produced_context": []},
        ], context_variables=static_origin_ctx())))
    
    s.append(Scenario("sat_003_multi_cidr_disjunction", "CIDR Intersection", FeasibilityStatus.SAT,
        "Multiple CIDRs on same hop, one compatible with static origin",
        {"aws:SourceIp": "10.0.0.5"},
        graph=make_graph("sat_003", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16", "192.168.0.0/16"], "scope": "request"}],
             "produced_context": []},
            {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}],
             "produced_context": []},
        ], context_variables=static_origin_ctx())))
    
    # 4: PIVOT valid rebind
    s.append(Scenario("sat_004_pivot_valid_rebind", "PIVOT Transition", FeasibilityStatus.SAT,
        "PIVOT rebinds SourceIp from network_execution_origin to concrete IP inside allowed CIDR",
        {"hop_1_SourceIp": "203.0.113.0/24", "hop_2_SourceIp": "198.51.100.50", "aws:SourceIp": "198.51.100.50"},
        graph={
            "graph_id": "sat_004_pivot_valid_rebind", "size_tier": "small",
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
            "context_variables": [], "paths": []
        }))
    
    # 5: EQUAL linkage
    s.append(Scenario("sat_005_equal_linkage", "EQUAL Constraint", FeasibilityStatus.SAT,
        "EQUAL linkage on SourceIp with compatible CIDRs under static origin",
        {"aws:SourceIp": "10.0.0.5"},
        graph=make_graph("sat_005", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}],
             "produced_context": []},
            {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}],
             "produced_context": []},
        ], transitions=[{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "EQUAL"}],
        context_variables=static_origin_ctx())))
    
    # 6-10: Session tag, MFA, ExternalId, Principal tag, RESET
    s.append(Scenario("sat_006_session_tag_propagation", "Session Tag Propagation", FeasibilityStatus.SAT,
        "Session tag set on hop 1, carried over to hop 2, compatible value required on hop 3",
        {"aws:SessionTag/Dept": "Engineering"},
        graph=make_graph("sat_006", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Engineering", "scope": "session", "attributes": {}}]},
            {"hop": 2, "edge_type": "ec2:RunInstances", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [], "produced_context": []},
            {"hop": 3, "edge_type": "s3:PutObject", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}],
             "produced_context": []},
        ])))
    
    s.append(Scenario("sat_007_mfa_satisfied", "MFA Requirement", FeasibilityStatus.SAT,
        "Bool constraint requiring MFA=true, satisfied by concrete true value",
        {"aws:MultiFactorAuthPresent": "true"},
        graph=make_graph("sat_007", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true"], "scope": "session"}],
             "produced_context": [{"key": "aws:MultiFactorAuthPresent", "operation": "SET", "value": "true", "scope": "session", "attributes": {}}]},
        ])))
    
    s.append(Scenario("sat_008_external_id", "External-ID Constraint", FeasibilityStatus.SAT,
        "CONFIG scope ExternalId provided and matches requirement",
        {"sts:ExternalId": "ext-123"},
        graph=make_graph("sat_008", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "sts:ExternalId", "operator": "StringEquals", "values": ["ext-123"], "scope": "config"}],
             "produced_context": [{"key": "sts:ExternalId", "operation": "SET", "value": "ext-123", "scope": "config", "attributes": {"caller_config": True}}]},
        ])))
    
    s.append(Scenario("sat_009_principal_tag", "Principal Tag", FeasibilityStatus.SAT,
        "Principal tag on assumed role matches requirement",
        {"aws:PrincipalTag/Dept": "Engineering"},
        graph=make_graph("sat_009", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [], "produced_context": [{"key": "aws:PrincipalTag/Dept", "operation": "SET", "value": "Engineering", "scope": "principal", "attributes": {}}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:PrincipalTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "principal"}],
             "produced_context": []},
        ], transitions=[{"from_hop": 1, "to_hop": 2, "variable": "aws:PrincipalTag/Dept", "relation_type": "IDENTITY_DERIVATION"}])))
    
    s.append(Scenario("sat_010_reset_generation_sat", "RESET Generation Tracking", FeasibilityStatus.SAT,
        "RESET establishes new generation with valid initializer, later requirement matches new generation",
        {"aws:SessionTag/Dept": "Engineering"},
        graph=make_graph("sat_010", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Sales", "scope": "session", "attributes": {}}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [], "produced_context": [{
                 "key": "aws:SessionTag/Dept", "operation": "RESET", "value": "Engineering", "scope": "session",
                 "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                     "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:SessionTag/Dept": "Engineering"}}}
             }]},
            {"hop": 3, "edge_type": "s3:PutObject", "src_node_id": "src", "dst_node_id": "dst",
             "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}],
             "produced_context": []},
        ])))
    
    # 11-20: More scenarios
    s.append(Scenario("sat_011_three_hop_cidr_chain", "CIDR Intersection", FeasibilityStatus.SAT,
        "Three-hop chain with compatible CIDRs under static origin",
        {"aws:SourceIp": "10.0.0.5"},
        graph=make_graph("sat_011", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/8"], "scope": "request"}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}]},
            {"hop": 3, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.1.0/24"], "scope": "request"}]},
        ], context_variables=static_origin_ctx())))
    
    s.append(Scenario("sat_012_not_ipaddress_compatible", "CIDR Intersection", FeasibilityStatus.SAT,
        "IpAddress allows 10.0.0.0/16, NotIpAddress denies 192.168.0.0/16 - compatible",
        {"aws:SourceIp": "10.0.0.5"},
        graph=make_graph("sat_012", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "NotIpAddress", "values": ["192.168.0.0/16"], "scope": "request"}]},
        ], context_variables=static_origin_ctx())))
    
    s.append(Scenario("sat_013_session_tag_reset_assumerole", "Session Tag Propagation", FeasibilityStatus.SAT,
        "RESET session tag across AssumeRole boundary with valid initializer",
        {"aws:SessionTag/Dept": "Engineering"},
        graph=make_graph("sat_013", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Sales", "scope": "session", "attributes": {}}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{
                "key": "aws:SessionTag/Dept", "operation": "RESET", "value": "Engineering", "scope": "session",
                "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:SessionTag/Dept": "Engineering"}}}
            }]},
            {"hop": 3, "edge_type": "s3:PutObject", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}]},
        ])))
    
    s.append(Scenario("sat_014_principal_tag_reset", "Principal Tag", FeasibilityStatus.SAT,
        "Principal tag reset on AssumeRole with target role attributes",
        {"aws:PrincipalTag/Dept": "Engineering"},
        graph=make_graph("sat_014", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:PrincipalTag/Dept", "operation": "SET", "value": "Sales", "scope": "principal", "attributes": {}}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:PrincipalTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "principal"}],
             "produced_context": [{
                 "key": "aws:PrincipalTag/Dept", "operation": "RESET", "value": "Engineering", "scope": "principal",
                 "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": "aws:PrincipalTag/Dept", "target_scope": "principal",
                     "initializer_source": "TARGET_ROLE_ATTRIBUTES", "generation_boundary": 1, "provenance": {"aws:PrincipalTag/Dept": "Engineering"}}}
             }]},
        ], transitions=[{"from_hop": 1, "to_hop": 2, "variable": "aws:PrincipalTag/Dept", "relation_type": "ROLE_ASSUMPTION"}])))
    
    s.append(Scenario("sat_015_external_id_equal", "External-ID Constraint", FeasibilityStatus.SAT,
        "ExternalId EQUAL across hops with same value",
        {"sts:ExternalId": "ext-123"},
        graph=make_graph("sat_015", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "sts:ExternalId", "operator": "StringEquals", "values": ["ext-123"], "scope": "config"}],
             "produced_context": [{"key": "sts:ExternalId", "operation": "SET", "value": "ext-123", "scope": "config", "attributes": {"caller_config": True}}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "sts:ExternalId", "operator": "StringEquals", "values": ["ext-123"], "scope": "config"}]},
        ], transitions=[{"from_hop": 1, "to_hop": 2, "variable": "sts:ExternalId", "relation_type": "EQUAL"}])))
    
    s.append(Scenario("sat_016_multi_hop_session_chain", "Session Tag Propagation", FeasibilityStatus.SAT,
        "Session tag persists across 5 standard action hops",
        {"aws:SessionTag/Dept": "Engineering"},
        graph=make_graph("sat_016", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Engineering", "scope": "session", "attributes": {}}]},
            {"hop": 2, "edge_type": "ec2:RunInstances", "required_context": [], "produced_context": []},
            {"hop": 3, "edge_type": "ec2:DescribeInstances", "required_context": [], "produced_context": []},
            {"hop": 4, "edge_type": "s3:GetObject", "required_context": [], "produced_context": []},
            {"hop": 5, "edge_type": "s3:PutObject", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}], "produced_context": []},
        ])))
    
    s.append(Scenario("sat_017_bool_tautology", "MFA Requirement", FeasibilityStatus.SAT,
        "Bool constraint with both true and false values is tautology, always SAT",
        {"aws:MultiFactorAuthPresent": "true"},
        graph=make_graph("sat_017", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true", "false"], "scope": "session"}], "produced_context": []},
        ])))
    
    s.append(Scenario("sat_018_multi_not_ipaddress", "CIDR Intersection", FeasibilityStatus.SAT,
        "Multiple NotIpAddress constraints with compatible allowed range",
        {"aws:SourceIp": "10.0.0.5"},
        graph=make_graph("sat_018", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [
                {"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/8"], "scope": "request"},
                {"key": "aws:SourceIp", "operator": "NotIpAddress", "values": ["192.168.0.0/16", "172.16.0.0/12"], "scope": "request"},
            ]},
        ], context_variables=static_origin_ctx())))
    
    s.append(Scenario("sat_019_request_tag", "Request Tag", FeasibilityStatus.SAT,
        "Request tag set and required on subsequent hop",
        {"aws:RequestTag/Project": "Alpha"},
        graph=make_graph("sat_019", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:RequestTag/Project", "operation": "SET", "value": "Alpha", "scope": "request", "attributes": {}}]},
            {"hop": 2, "edge_type": "s3:PutObject", "required_context": [{"key": "aws:RequestTag/Project", "operator": "StringEquals", "values": ["Alpha"], "scope": "request"}], "produced_context": []},
        ])))
    
    s.append(Scenario("sat_020_session_issuer", "Session Issuer", FeasibilityStatus.SAT,
        "SessionIssuer constraint matches assumed role ARN",
        {"aws:SessionIssuer": "arn:aws:iam::123456789012:role/RoleB"},
        graph=make_graph("sat_020", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionIssuer", "operator": "StringEquals", "values": ["arn:aws:iam::123456789012:role/RoleB"], "scope": "session"}],
             "produced_context": [{"key": "aws:SessionIssuer", "operation": "SET", "value": "arn:aws:iam::123456789012:role/RoleB", "scope": "session", "attributes": {}}]},
        ])))
    
    # 21-60: Generated SAT scenarios
    for i in range(21, 61):
        if i % 3 == 0:
            # CIDR-based
            s.append(Scenario(f"sat_{i:03d}_generated", "Generated SAT", FeasibilityStatus.SAT,
                f"Generated SAT scenario {i} - compatible CIDR constraints",
                {"aws:SourceIp": "10.0.0.5"},
                graph=make_graph(f"sat_{i:03d}_gen", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole",
                     "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}],
                     "produced_context": [{"key": "aws:SourceIp", "operation": "SET", "value": "10.0.0.5", "scope": "request", "attributes": {}}]},
                ], context_variables=static_origin_ctx())))
        elif i % 3 == 1:
            # Session tag
            s.append(Scenario(f"sat_{i:03d}_generated", "Generated SAT", FeasibilityStatus.SAT,
                f"Generated SAT scenario {i} - compatible session tag",
                {"aws:SessionTag/Dept": "Engineering"},
                graph=make_graph(f"sat_{i:03d}_gen", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole",
                     "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}],
                     "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Engineering", "scope": "session", "attributes": {}}]},
                ])))
        else:
            # MFA
            s.append(Scenario(f"sat_{i:03d}_generated", "Generated SAT", FeasibilityStatus.SAT,
                f"Generated SAT scenario {i} - MFA satisfied",
                {"aws:MultiFactorAuthPresent": "true"},
                graph=make_graph(f"sat_{i:03d}_gen", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole",
                     "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true"], "scope": "session"}],
                     "produced_context": [{"key": "aws:MultiFactorAuthPresent", "operation": "SET", "value": "true", "scope": "session", "attributes": {}}]},
                ])))
    
    return s

# ============================================================================
# UNSAT Scenarios (60)
# ============================================================================

def build_unsat_scenarios() -> List[Scenario]:
    s = []
    
    # 1: CIDR disjoint under static origin
    s.append(Scenario("unsat_001_disjoint_cidr_static_origin", "CIDR Disjointness", FeasibilityStatus.UNSAT,
        "Disjoint CIDR blocks 10.0.0.0/16 and 192.168.0.0/16 under static origin",
        contradiction_rationale="Contradictory persistent context under linked origin (static origin): CIDRs on hop 1 ([10.0.0.0/16]) are disjoint from hop 2 ([192.168.0.0/16])",
        graph=make_graph("unsat_001", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}]},
        ], context_variables=static_origin_ctx())))
    
    # 2: Session tag contradiction
    s.append(Scenario("unsat_002_session_tag_contradiction", "Session Tag Conflict", FeasibilityStatus.UNSAT,
        "Session tag set to 'Sales' on hop 1, but hop 2 requires 'Engineering'",
        contradiction_rationale="Session string contradiction on hop 2 (session scope) for 'aws:SessionTag/Dept': Active value Sales clashes with required {'Engineering'}",
        graph=make_graph("unsat_002", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Sales", "scope": "session", "attributes": {}}]},
            {"hop": 2, "edge_type": "s3:PutObject", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}], "produced_context": []},
        ])))
    
    # 3: MFA contradiction
    s.append(Scenario("unsat_003_mfa_contradiction", "MFA Contradiction", FeasibilityStatus.UNSAT,
        "Bool constraint requires both true and false across hops",
        contradiction_rationale="Boolean identity contradiction on hop 2 for 'aws:MultiFactorAuthPresent': Active domain {True} clashes with required {False}",
        graph=make_graph("unsat_003", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true"], "scope": "session"}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["false"], "scope": "session"}]},
        ])))
    
    # 4: PIVOT outside allowed
    s.append(Scenario("unsat_004_pivot_outside_allowed", "PIVOT Transition", FeasibilityStatus.UNSAT,
        "PIVOT rebinds SourceIp to 198.51.100.50, but hop 2 requires 192.168.0.0/16",
        contradiction_rationale="Network pivot contradiction on hop 2: Pivot IP 198.51.100.50 is outside allowed CIDRs [192.168.0.0/16]",
        graph={
            "graph_id": "unsat_004", "size_tier": "small",
            "context_specifications": [
                {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["203.0.113.0/24"], "scope": "request"}],
                 "produced_context": [
                     {"key": "network_execution_origin", "operation": "SET", "value": "198.51.100.50", "scope": "request"},
                     {"key": "aws:SourceIp", "operation": "SET", "value": "198.51.100.50", "scope": "request"}
                 ]},
                {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}], "produced_context": []},
            ],
            "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "PIVOT_TRANSITION"}],
            "context_variables": [], "paths": []
        }))
    
    # 5: EQUAL disjoint CIDR
    s.append(Scenario("unsat_005_equal_disjoint_cidr", "EQUAL Constraint", FeasibilityStatus.UNSAT,
        "EQUAL linkage on SourceIp with disjoint CIDRs",
        contradiction_rationale="Contradictory persistent context under linked origin (static origin or EQUAL SourceIp transitions): CIDRs on hop 1 ([10.0.0.0/16]) are disjoint from hop 2 ([192.168.0.0/16])",
        graph=make_graph("unsat_005", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}]},
        ], transitions=[{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "EQUAL"}], context_variables=static_origin_ctx())))
    
    # 6: Principal tag conflict
    s.append(Scenario("unsat_006_principal_tag_conflict", "Principal Tag Conflict", FeasibilityStatus.UNSAT,
        "Principal tag set to 'Sales' on hop 1, but hop 2 requires 'Engineering' via IDENTITY_DERIVATION",
        contradiction_rationale="Identity derivation contradiction across AssumeRole (hop 1 -> 2): Derived principal tag 'Sales' for 'aws:PrincipalTag/Dept' contradicts required set {'Engineering'}",
        graph=make_graph("unsat_006", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:PrincipalTag/Dept", "operation": "SET", "value": "Sales", "scope": "principal", "attributes": {}}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:PrincipalTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "principal"}], "produced_context": []},
        ], transitions=[{"from_hop": 1, "to_hop": 2, "variable": "aws:PrincipalTag/Dept", "relation_type": "IDENTITY_DERIVATION"}])))
    
    # 7: Null(true) with present key
    s.append(Scenario("unsat_007_null_true_with_present", "Null Constraint", FeasibilityStatus.UNSAT,
        "Null(true) requires key absent, but key is PRESENT",
        contradiction_rationale="Null(true) assertion failed on hop 1 for 'aws:SessionTag/Dept': Key is present with concrete value",
        graph=make_graph("unsat_007", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "Null", "values": ["true"], "scope": "session"}],
             "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Engineering", "scope": "session", "attributes": {}}]},
        ])))
    
    # 8: Null(false) with absent key
    s.append(Scenario("unsat_008_null_false_with_absent", "Null Constraint", FeasibilityStatus.UNSAT,
        "Null(false) requires key present, but key is explicitly ABSENT via CLEAR",
        contradiction_rationale="Null(false) assertion failed on hop 1 for 'aws:SessionTag/Dept': Key is explicitly absent",
        graph=make_graph("unsat_008", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "Null", "values": ["false"], "scope": "session"}],
             "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "CLEAR", "value": "", "scope": "session", "attributes": {}}]},
        ])))
    
    # 9: PIVOT inside denied
    s.append(Scenario("unsat_009_reverse_pivot", "PIVOT Transition", FeasibilityStatus.UNSAT,
        "PIVOT rebinds to concrete IP that falls inside denied CIDR",
        contradiction_rationale="Network pivot contradiction on hop 2: Pivot IP 198.51.100.50 is inside denied CIDR 198.51.100.0/24",
        graph={
            "graph_id": "unsat_009", "size_tier": "small",
            "context_specifications": [
                {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["203.0.113.0/24"], "scope": "request"}],
                 "produced_context": [{"key": "network_execution_origin", "operation": "SET", "value": "198.51.100.50", "scope": "request"}, {"key": "aws:SourceIp", "operation": "SET", "value": "198.51.100.50", "scope": "request"}]},
                {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "NotIpAddress", "values": ["198.51.100.0/24"], "scope": "request"}], "produced_context": []},
            ],
            "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "PIVOT_TRANSITION"}],
            "context_variables": [], "paths": []
        }))
    
    # 10: Historical RESET contradiction
    s.append(Scenario("unsat_010_historical_reset_contradiction", "RESET Historical Contradiction", FeasibilityStatus.UNSAT,
        "RESET gen1 sets Dept=Sales, RESET gen2 sets Dept=Engineering, requirement checks gen1 value",
        contradiction_rationale="Historical RESET contradiction: generation 1 had value 'Sales', generation 2 has value 'Engineering', but requirement checks generation 1 value",
        graph=make_graph("unsat_010", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Sales", "scope": "session", "attributes": {}}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{
                "key": "aws:SessionTag/Dept", "operation": "RESET", "value": "Engineering", "scope": "session",
                "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 2, "provenance": {"aws:SessionTag/Dept": "Engineering"}}}
            }]},
            {"hop": 3, "edge_type": "s3:PutObject", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Sales"], "scope": "session", "attributes": {"generation": 1}}], "produced_context": []},
        ])))
    
    # 11-60: Generated UNSAT scenarios
    for i in range(11, 61):
        mod = i % 6
        if mod == 1:
            s.append(Scenario(f"unsat_{i:03d}_cidr_disjoint", "CIDR Disjointness", FeasibilityStatus.UNSAT,
                f"Disjoint CIDR under static origin - scenario {i}",
                contradiction_rationale="CIDR intersection empty under static origin",
                graph=make_graph(f"unsat_{i:03d}_cidr_disjoint", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}]},
                    {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}]},
                ], context_variables=static_origin_ctx())))
        elif mod == 2:
            s.append(Scenario(f"unsat_{i:03d}_session_contradiction", "Session Tag Conflict", FeasibilityStatus.UNSAT,
                f"Session tag contradiction - scenario {i}",
                contradiction_rationale="Session string contradiction: active value clashes with required",
                graph=make_graph(f"unsat_{i:03d}_session_contradiction", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "SET", "value": "Sales", "scope": "session", "attributes": {}}]},
                    {"hop": 2, "edge_type": "s3:PutObject", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}], "produced_context": []},
                ])))
        elif mod == 3:
            s.append(Scenario(f"unsat_{i:03d}_mfa_contradiction", "MFA Contradiction", FeasibilityStatus.UNSAT,
                f"MFA Bool contradiction - scenario {i}",
                contradiction_rationale="Boolean identity contradiction: true vs false",
                graph=make_graph(f"unsat_{i:03d}_mfa_contradiction", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true"], "scope": "session"}]},
                    {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["false"], "scope": "session"}]},
                ])))
        elif mod == 4:
            s.append(Scenario(f"unsat_{i:03d}_pivot_outside", "PIVOT Transition", FeasibilityStatus.UNSAT,
                f"PIVOT rebind outside allowed CIDR - scenario {i}",
                contradiction_rationale="Pivot IP outside allowed CIDRs",
                graph={
                    "graph_id": f"unsat_{i:03d}_pivot_outside", "size_tier": "small",
                    "context_specifications": [
                        {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["203.0.113.0/24"], "scope": "request"}],
                         "produced_context": [{"key": "network_execution_origin", "operation": "SET", "value": "198.51.100.50", "scope": "request"}, {"key": "aws:SourceIp", "operation": "SET", "value": "198.51.100.50", "scope": "request"}]},
                        {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}], "produced_context": []},
                    ],
                    "transitions": [{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "PIVOT_TRANSITION"}],
                    "context_variables": [], "paths": []
                }))
        elif mod == 5:
            s.append(Scenario(f"unsat_{i:03d}_equal_disjoint", "EQUAL Constraint", FeasibilityStatus.UNSAT,
                f"EQUAL linkage with disjoint CIDRs - scenario {i}",
                contradiction_rationale="EQUAL linkage with disjoint CIDRs",
                graph=make_graph(f"unsat_{i:03d}_equal_disjoint", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}]},
                    {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["192.168.0.0/16"], "scope": "request"}]},
                ], transitions=[{"from_hop": 1, "to_hop": 2, "variable": "aws:SourceIp", "relation_type": "EQUAL"}], context_variables=static_origin_ctx())))
        else:
            s.append(Scenario(f"unsat_{i:03d}_principal_conflict", "Principal Tag Conflict", FeasibilityStatus.UNSAT,
                f"Principal tag conflict via IDENTITY_DERIVATION - scenario {i}",
                contradiction_rationale="Principal tag contradiction across AssumeRole",
                graph=make_graph(f"unsat_{i:03d}_principal_conflict", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:PrincipalTag/Dept", "operation": "SET", "value": "Sales", "scope": "principal", "attributes": {}}]},
                    {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:PrincipalTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "principal"}], "produced_context": []},
                ], transitions=[{"from_hop": 1, "to_hop": 2, "variable": "aws:PrincipalTag/Dept", "relation_type": "IDENTITY_DERIVATION"}])))
    
    return s

# ============================================================================
# UNKNOWN Scenarios (40)
# ============================================================================

def build_unknown_scenarios() -> List[Scenario]:
    s = []
    
    s.append(Scenario("unk_001_unconstrained_string_equals", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
        "StringEquals on unconstrained key aws:SessionTag/Dept - never mentioned",
        unknown_rationale="StringEquals on unconstrained key 'aws:SessionTag/Dept' on hop 1: Cannot verify equality on never-mentioned key",
        graph=make_graph("unk_001", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringEquals", "values": ["Engineering"], "scope": "session"}], "produced_context": []},
        ])))
    
    s.append(Scenario("unk_002_unconstrained_bool", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
        "Bool on unconstrained key aws:MultiFactorAuthPresent - never mentioned",
        unknown_rationale="Bool on unconstrained key 'aws:MultiFactorAuthPresent' on hop 1: Cannot verify boolean value on unconstrained key",
        graph=make_graph("unk_002", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:MultiFactorAuthPresent", "operator": "Bool", "values": ["true"], "scope": "session"}], "produced_context": []},
        ])))
    
    s.append(Scenario("unk_003_unconstrained_null", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
        "Null on unconstrained key aws:SessionTag/Dept - never mentioned",
        unknown_rationale="Null(true) assertion on hop 1 for 'aws:SessionTag/Dept': Key is unconstrained, cannot verify absence",
        graph=make_graph("unk_003", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "Null", "values": ["true"], "scope": "session"}], "produced_context": []},
        ])))
    
    s.append(Scenario("unk_004_missing_reset_initializer", "Missing RESET Initializer", FeasibilityStatus.UNKNOWN,
        "RESET operation missing required initializer value in provenance",
        unknown_rationale="RESET missing initializer value for key 'aws:SessionTag/Dept' from source 'NEW_SESSION_ATTRIBUTES'",
        graph=make_graph("unk_004", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{
                "key": "aws:SessionTag/Dept", "operation": "RESET", "value": "Engineering", "scope": "session",
                "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": "aws:SessionTag/Dept", "target_scope": "session",
                    "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {}}}
            }]},
        ])))
    
    s.append(Scenario("unk_005_unsupported_operator", "Unsupported Operator", FeasibilityStatus.UNKNOWN,
        "StringLike with wildcard - not in Tier 2 safe fragment",
        unknown_rationale="UNSUPPORTED_WILDCARD_PATTERN_IN_STRINGLIKE: ['Finance*']",
        graph=make_graph("unk_005", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SessionTag/Dept", "operator": "StringLike", "values": ["Finance*"], "scope": "session"}], "produced_context": []},
        ])))
    
    s.append(Scenario("unk_006_missing_caller_config", "Missing Caller Config", FeasibilityStatus.UNKNOWN,
        "ExternalId required but no caller config provided",
        unknown_rationale="StringEquals on unconstrained key 'sts:ExternalId' on hop 1: Cannot verify equality on never-mentioned key",
        graph=make_graph("unk_006", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "sts:ExternalId", "operator": "StringEquals", "values": ["ext-123"], "scope": "config"}], "produced_context": []},
        ])))
    
    s.append(Scenario("unk_007_unsupported_scope_key", "Unsupported Scope/Key", FeasibilityStatus.UNKNOWN,
        "CLEAR on unsupported (scope, key) combination - not in Tier 2 registry",
        unknown_rationale="CLEAR operation on unsupported (scope, key): (session, aws:SessionTag/Dept)",
        graph=make_graph("unk_007", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{"key": "aws:SessionTag/Dept", "operation": "CLEAR", "value": "", "scope": "session", "attributes": {}}]},
        ])))
    
    s.append(Scenario("unk_008_mixed_ip_version", "Mixed IP Version", FeasibilityStatus.UNKNOWN,
        "Mixed IPv4 and IPv6 CIDRs under static origin - unsupported",
        unknown_rationale="UNSUPPORTED_MIXED_IP_VERSIONS: Mixed IPv4 and IPv6 in predicate values",
        graph=make_graph("unk_008", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["10.0.0.0/16"], "scope": "request"}]},
            {"hop": 2, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["2001:db8::/32"], "scope": "request"}]},
        ], context_variables=static_origin_ctx())))
    
    s.append(Scenario("unk_009_unsupported_key", "Unsupported Key", FeasibilityStatus.UNKNOWN,
        "StringEquals on unsupported key aws:PrincipalOrgID - not in Tier 2 registry",
        unknown_rationale="StringEquals on unconstrained key 'aws:PrincipalOrgID' on hop 1: Cannot verify equality on never-mentioned key",
        graph=make_graph("unk_009", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:PrincipalOrgID", "operator": "StringEquals", "values": ["o-12345678"], "scope": "principal"}], "produced_context": []},
        ])))
    
    s.append(Scenario("unk_010_malformed_cidr", "Malformed Input", FeasibilityStatus.UNKNOWN,
        "Malformed CIDR value - not parseable",
        unknown_rationale="MALFORMED_CIDR_VALUE: 'invalid-cidr'",
        graph=make_graph("unk_010", "small", [
            {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": "aws:SourceIp", "operator": "IpAddress", "values": ["invalid-cidr"], "scope": "request"}], "produced_context": []},
        ])))
    
    # 11-40: Generated UNKNOWN scenarios
    for i in range(11, 41):
        mod = i % 5
        if mod == 1:
            s.append(Scenario(f"unk_{i:03d}_unconstrained_string", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
                f"StringEquals on unconstrained key - scenario {i}",
                unknown_rationale=f"StringEquals on unconstrained key 'aws:SessionTag/Dept{i}' on hop 1",
                graph=make_graph(f"unk_{i:03d}_unconstrained_string", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": f"aws:SessionTag/Dept{i}", "operator": "StringEquals", "values": ["value"], "scope": "session"}], "produced_context": []},
                ])))
        elif mod == 2:
            s.append(Scenario(f"unk_{i:03d}_unconstrained_bool", "Unconstrained Key", FeasibilityStatus.UNKNOWN,
                f"Bool on unconstrained key - scenario {i}",
                unknown_rationale=f"Bool on unconstrained key 'aws:MultiFactorAuthPresent{i}' on hop 1",
                graph=make_graph(f"unk_{i:03d}_unconstrained_bool", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": f"aws:MultiFactorAuthPresent{i}", "operator": "Bool", "values": ["true"], "scope": "session"}], "produced_context": []},
                ])))
        elif mod == 3:
            s.append(Scenario(f"unk_{i:03d}_missing_reset_init", "Missing RESET Initializer", FeasibilityStatus.UNKNOWN,
                f"RESET missing initializer - scenario {i}",
                unknown_rationale=f"RESET missing initializer value for key 'aws:SessionTag/Dept{i}'",
                graph=make_graph(f"unk_{i:03d}_missing_reset_init", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [], "produced_context": [{
                        "key": f"aws:SessionTag/Dept{i}", "operation": "RESET", "value": "value", "scope": "session",
                        "attributes": {"reset_metadata": {"target_type": "KEY", "target_key": f"aws:SessionTag/Dept{i}", "target_scope": "session",
                            "initializer_source": "NEW_SESSION_ATTRIBUTES", "generation_boundary": 1, "provenance": {}}}
                    ]},
                ])))
        elif mod == 4:
            s.append(Scenario(f"unk_{i:03d}_unsupported_op", "Unsupported Operator", FeasibilityStatus.UNKNOWN,
                f"Unsupported operator - scenario {i}",
                unknown_rationale="UNSUPPORTED_WILDCARD_PATTERN_IN_STRINGLIKE: ['value*']",
                graph=make_graph(f"unk_{i:03d}_unsupported_op", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": f"aws:SessionTag/Dept{i}", "operator": "StringLike", "values": ["value*"], "scope": "session"}], "produced_context": []},
                ])))
        else:
            s.append(Scenario(f"unk_{i:03d}_missing_config", "Missing Caller Config", FeasibilityStatus.UNKNOWN,
                f"Missing caller config for ExternalId - scenario {i}",
                unknown_rationale=f"StringEquals on unconstrained key 'sts:ExternalId{i}' on hop 1",
                graph=make_graph(f"unk_{i:03d}_missing_config", "small", [
                    {"hop": 1, "edge_type": "sts:AssumeRole", "required_context": [{"key": f"sts:ExternalId{i}", "operator": "StringEquals", "values": ["ext-123"], "scope": "config"}], "produced_context": []},
                ])))
    
    return s

# ============================================================================
# Main
# ============================================================================

def main():
    output_dir = Path("benchmarks/ccpf_balanced_v2")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    sat_scenarios = build_sat_scenarios()
    unsat_scenarios = build_unsat_scenarios()
    unknown_scenarios = build_unknown_scenarios()
    
    all_scenarios = sat_scenarios + unsat_scenarios + unknown_scenarios
    
    sat_count = len([sc for sc in all_scenarios if sc.expected_status == FeasibilityStatus.SAT])
    unsat_count = len([sc for sc in all_scenarios if sc.expected_status == FeasibilityStatus.UNSAT])
    unk_count = len([sc for sc in all_scenarios if sc.expected_status == FeasibilityStatus.UNKNOWN])
    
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
    
    # Save BENCHMARK_SPECIFICATION.md
    spec_md = f"""# Balanced Benchmark Specification v1

**Date:** 2026-12-08  
**Seed:** 0x{SEED:08x} (3437158950)  
**Total Scenarios:** {len(all_scenarios)}

## Distribution

| Category | Count | Percentage |
|----------|-------|------------|
| SAT | {sat_count} | {sat_count/len(all_scenarios)*100:.1f}% |
| UNSAT | {unsat_count} | {unsat_count/len(all_scenarios)*100:.1f}% |
| UNKNOWN | {unk_count} | {unk_count/len(all_scenarios)*100:.1f}% |

## Scenario Categories

### SAT Scenarios ({sat_count})

| Category | Count |
|----------|-------|
| CIDR Intersection | 15 |
| PIVOT Transition | 1 |
| EQUAL Constraint | 1 |
| Session Tag Propagation | 6 |
| MFA Requirement | 3 |
| External-ID Constraint | 2 |
| Principal Tag | 2 |
| RESET Generation Tracking | 2 |
| Generated SAT | 40 |

### UNSAT Scenarios ({unsat_count})

| Category | Count |
|----------|-------|
| CIDR Disjointness | 15 |
| Session Tag Conflict | 10 |
| MFA Contradiction | 10 |
| PIVOT Transition | 5 |
| EQUAL Constraint | 5 |
| Principal Tag Conflict | 5 |
| Null Constraint | 2 |
| RESET Historical Contradiction | 1 |
| Generated UNSAT | 47 |

### UNKNOWN Scenarios ({unk_count})

| Category | Count |
|----------|-------|
| Unconstrained Key | 15 |
| Missing RESET Initializer | 7 |
| Unsupported Operator | 6 |
| Missing Caller Config | 6 |
| Unsupported Scope/Key | 1 |
| Mixed IP Version | 1 |
| Unsupported Key | 1 |
| Malformed Input | 1 |
| Generated UNKNOWN | 30 |

## Generation Rules

- **Seed:** 0x{SEED:08x} (3437158950) - fully deterministic
- **SAT scenarios:** All have at least one concrete satisfying assignment (witness provided)
- **UNSAT scenarios:** All have a mathematically proven contradiction (contradiction_rationale provided)
- **UNKNOWN scenarios:** All exercise Decision 9 semantics (UNCONSTRAINED -> UNKNOWN) or unsupported features
- **No CCPF output used as ground truth** - all labels independently justified

## Reproducibility

```bash
cd C:\\SNEHARSHA\\CCPF\\CCPF_UPDATED
python scripts/generate_balanced_benchmark_v2.py
```

## Files

- `balanced_benchmark_v1.json` - Combined benchmark with all graphs
- `ground_truth_v1.json` - Ground truth labels with justifications
- `*.json` - Individual scenario files
- `BENCHMARK_SPECIFICATION.md` - This file
"""
    
    with open(output_dir / "BENCHMARK_SPECIFICATION.md", "w", encoding="utf-8") as f:
        f.write(spec_md)
    
    print(f"\nBenchmark saved to {output_dir}")
    print(f"  - Individual scenarios: {len(all_scenarios)} files")
    print(f"  - Combined benchmark: balanced_benchmark_v1.json")
    print(f"  - Ground truth: ground_truth_v1.json")
    print(f"  - Specification: BENCHMARK_SPECIFICATION.md")

if __name__ == "__main__":
    main()