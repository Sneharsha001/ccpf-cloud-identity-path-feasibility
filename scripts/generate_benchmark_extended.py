#!/usr/bin/env python3
"""
CCPF Phase 5.2.2: Discriminative Benchmark Extension Generator

Generates ~150 additional discriminative scenarios targeting the specific
CCPF components identified as untested in Phase 5.2.1 audit.
"""

import json
import random
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum
import hashlib

# Fixed seed for reproducibility
SEED = 3437158950  # 0xCCPF2026
rng = random.Random(SEED)

class ContextScope(str, Enum):
    REQUEST = "request"
    SESSION = "session"
    PRINCIPAL = "principal"
    CONFIG = "config"
    UNKNOWN = "unknown"

class KeyState(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    UNCONSTRAINED = "unconstrained"

class FeasibilityStatus(str, Enum):
    SAT = "SAT"
    UNSAT = "UNSAT"
    UNKNOWN = "UNKNOWN"

class TargetType(str, Enum):
    KEY = "key"
    SCOPE = "scope"

class InitializerSource(str, Enum):
    CALLER_CONTEXT = "caller_context"
    PRODUCED_CONTEXT = "produced_context"
    STATIC = "static"

# ============================================================================
# Scenario Builders
# ============================================================================

def make_hop(hop_num: int, edge_type: str = "sts:AssumeRole", 
             required: List[Dict] = None, produced: List[Dict] = None,
             caller_config: Dict = None) -> Dict:
    """Create a hop specification."""
    return {
        "hop": hop_num,
        "edge_type": edge_type,
        "src": {"provider_id": f"src_{hop_num}"},
        "dst": {"provider_id": f"dst_{hop_num}"},
        "required_context": required or [],
        "produced_context": produced or [],
        "caller_config_inputs": caller_config or {}
    }

def make_predicate(key: str, operator: str, values: List[str], scope: str, description: str = "") -> Dict:
    """Create a context predicate."""
    return {
        "key": key,
        "operator": operator,
        "values": values,
        "scope": scope,
        "description": description
    }

def make_produced(key: str, operation: str, value: str, scope: str, 
                  attributes: Dict = None, description: str = "") -> Dict:
    """Create a produced context modification."""
    result = {
        "key": key,
        "operation": operation,
        "value": value,
        "scope": scope,
        "description": description
    }
    if attributes:
        result.update(attributes)
    return result

def make_reset_metadata(target_type: str, target_key: str = None, target_scope: str = None,
                        initializer_source: str = "produced_context", generation: int = 1,
                        provenance: Dict = None) -> Dict:
    """Create RESET metadata."""
    return {
        "target_type": target_type,
        "target_key": target_key,
        "target_scope": target_scope,
        "initializer_source": initializer_source,
        "generation_boundary": generation,
        "provenance": provenance or {},
        "validation_result": "VALID"
    }

def make_transition(from_hop: int, to_hop: int, variable: str, 
                    relation_type: str = "EQUAL", formula: str = "") -> Dict:
    """Create a transition constraint."""
    return {
        "from_hop": from_hop,
        "to_hop": to_hop,
        "variable": variable,
        "relation": relation_type,
        "formula": formula,
        "rationale": f"{relation_type} linkage for {variable}"
    }

def make_graph(graph_id: str, size_tier: str, hops: List[Dict], 
               transitions: List[Dict] = None, 
               context_variables: List[Dict] = None,
               paths: List[Dict] = None) -> Dict:
    """Create a complete graph specification."""
    return {
        "graph_id": graph_id,
        "size_tier": size_tier,
        "context_specifications": hops,
        "transitions": transitions or [],
        "context_variables": context_variables or [],
        "paths": paths or []
    }

# ============================================================================
# SAT Scenario Builders
# ============================================================================

def build_sat_001() -> Dict:
    """SAT-001: Compatible CIDR chain with EQUAL SourceIp"""
    return make_graph(
        graph_id="sat_001_compatible_cidr_chain",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request", "External caller IP")
            ], produced=[
                make_produced("aws:SourceIp", "SET", "10.0.1.5", "request")
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request", "Rebound IP")
            ], produced=[
                make_produced("aws:SourceIp", "SET", "10.0.1.5", "request")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SourceIp", "EQUAL")
        ]
    )

def build_sat_002() -> Dict:
    """SAT-002: Compatible tags with StringEquals"""
    return make_graph(
        graph_id="sat_002_compatible_session_tags",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Department", "StringEquals", ["Finance"], "session")
            ], produced=[
                make_produced("aws:SessionTag/Department", "SET", "Finance", "session")
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Department", "StringEquals", ["Finance"], "session")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SessionTag/Department", "EQUAL")
        ]
    )

def build_sat_003() -> Dict:
    """SAT-003: Multi-hop PIVOT rebinding"""
    return make_graph(
        graph_id="sat_003_pivot_rebinding",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["203.0.113.0/24"], "request")
            ], produced=[
                make_produced("network_execution_origin", "SET", "203.0.113.50", "request"),
                make_produced("aws:SourceIp", "SET", "203.0.113.50", "request")
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["198.51.100.0/24"], "request")
            ], produced=[
                make_produced("aws:SourceIp", "SET", "198.51.100.75", "request")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SourceIp", "PIVOT_TRANSITION")
        ]
    )

def build_sat_004() -> Dict:
    """SAT-004: Valid KEY RESET with provenance"""
    return make_graph(
        graph_id="sat_004_key_reset",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:PrincipalTag/Department", "StringEquals", ["HR"], "principal")
            ], produced=[
                make_produced("aws:PrincipalTag/Department", "SET", "HR", "principal"),
                make_produced("aws:PrincipalTag/Department", "RESET", "", "principal", 
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:PrincipalTag/Department", "principal",
                                 "produced_context", 1, 
                                 {"aws:PrincipalTag/Department": "HR"}
                             )})
            ]),
        ],
        transitions=[]
    )

def build_sat_005() -> Dict:
    """SAT-005: SCOPE RESET SESSION"""
    return make_graph(
        graph_id="sat_005_scope_reset_session",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Department", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Project", "SET", "Alpha", "session"),
                make_produced("aws:SessionIssuer", "SET", "arn:aws:iam::123456789012:role/RoleA", "session"),
                make_produced("aws:MultiFactorAuthPresent", "SET", "true", "session"),
                make_produced("aws:SessionTag/Department", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "scope", target_scope="session",
                                 initializer_source="produced_context", generation=1,
                                 provenance={
                                     "aws:SessionTag/Department": "Finance",
                                     "aws:SessionTag/Project": "Alpha",
                                     "aws:SessionIssuer": "arn:aws:iam::123456789012:role/RoleA",
                                     "aws:MultiFactorAuthPresent": "true"
                                 }
                             )})
            ]),
        ],
        transitions=[]
    )

def build_sat_006() -> Dict:
    """SAT-006: Multi-hop RESET chain"""
    return make_graph(
        graph_id="sat_006_multi_hop_reset_chain",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:PrincipalTag/Dept", "StringEquals", ["Eng"], "principal")
            ], produced=[
                make_produced("aws:PrincipalTag/Dept", "SET", "Eng", "principal"),
                make_produced("aws:PrincipalTag/Dept", "RESET", "", "principal",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:PrincipalTag/Dept", "principal",
                                 "produced_context", 1,
                                 {"aws:PrincipalTag/Dept": "Eng"}
                             )})
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:PrincipalTag/Dept", "StringEquals", ["Eng"], "principal")
            ], produced=[
                make_produced("aws:PrincipalTag/Dept", "RESET", "", "principal",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:PrincipalTag/Dept", "principal",
                                 "produced_context", 2,
                                 {"aws:PrincipalTag/Dept": "Eng"}
                             )})
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:PrincipalTag/Dept", "EQUAL")
        ]
    )

def build_sat_007() -> Dict:
    """SAT-007: RESET + AssumeRole"""
    return make_graph(
        graph_id="sat_007_reset_assumerole",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Eng", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {"aws:SessionTag/Dept": "Eng"}
                             )})
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Eng"], "session")
            ]),
        ],
        transitions=[]
    )

def build_sat_008() -> Dict:
    """SAT-008: PIVOT + EQUAL combo"""
    return make_graph(
        graph_id="sat_008_pivot_equal_combo",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["203.0.113.0/24"], "request")
            ], produced=[
                make_produced("network_execution_origin", "SET", "203.0.113.50", "request"),
                make_produced("aws:SourceIp", "SET", "203.0.113.50", "request")
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["198.51.100.0/24"], "request")
            ], produced=[
                make_produced("aws:SourceIp", "SET", "198.51.100.75", "request")
            ]),
            make_hop(3, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["198.51.100.0/24"], "request")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SourceIp", "PIVOT_TRANSITION"),
            make_transition(2, 3, "aws:SourceIp", "EQUAL")
        ]
    )

# Generate more SAT scenarios programmatically
SAT_BUILDERS = [
    build_sat_001,
    build_sat_002,
    build_sat_003,
    build_sat_004,
    build_sat_005,
    build_sat_006,
    build_sat_007,
    build_sat_008,
]

# ============================================================================
# UNSAT Scenario Builders
# ============================================================================

def build_unsat_001() -> Dict:
    """UNSAT-001: Disjoint CIDR under EQUAL"""
    return make_graph(
        graph_id="unsat_001_disjoint_cidr_equal",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["10.0.0.0/16"], "request")
            ], produced=[
                make_produced("aws:SourceIp", "SET", "10.0.1.5", "request")
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["192.168.0.0/16"], "request")
            ], produced=[
                make_produced("aws:SourceIp", "SET", "192.168.1.5", "request")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SourceIp", "EQUAL")
        ]
    )

def build_unsat_002() -> Dict:
    """UNSAT-002: StringEquals contradiction"""
    return make_graph(
        graph_id="unsat_002_string_equals_contradiction",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
            ], produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session")
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SessionTag/Dept", "EQUAL")
        ]
    )

def build_unsat_003() -> Dict:
    """UNSAT-003: Bool contradiction"""
    return make_graph(
        graph_id="unsat_003_bool_contradiction",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")
            ], produced=[
                make_produced("aws:MultiFactorAuthPresent", "SET", "true", "session")
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:MultiFactorAuthPresent", "Bool", ["false"], "session")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:MultiFactorAuthPresent", "EQUAL")
        ]
    )

def build_unsat_004() -> Dict:
    """UNSAT-004: Null(false) + StringEquals conflict"""
    return make_graph(
        graph_id="unsat_004_null_false_string_equals_conflict",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "Null", ["false"], "session"),
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
            ], produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session")
            ]),
        ],
        transitions=[]
    )

def build_unsat_005() -> Dict:
    """UNSAT-005: RESET contradiction"""
    return make_graph(
        graph_id="unsat_005_reset_contradiction",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {"aws:SessionTag/Dept": "Finance"}
                             )})
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SessionTag/Dept", "EQUAL")
        ]
    )

def build_unsat_006() -> Dict:
    """UNSAT-006: CLEAR + StringEquals conflict"""
    return make_graph(
        graph_id="unsat_006_clear_string_equals_conflict",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
            ], produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Dept", "CLEAR", "", "session")
            ]),
        ],
        transitions=[]
    )

UNSAT_BUILDERS = [
    build_unsat_001,
    build_unsat_002,
    build_unsat_003,
    build_unsat_004,
    build_unsat_005,
    build_unsat_006,
]

# ============================================================================
# UNKNOWN Scenario Builders
# ============================================================================

def build_unk_001() -> Dict:
    """UNK-001: UNCONSTRAINED StringEquals (Decision 9)"""
    return make_graph(
        graph_id="unk_001_unconstrained_string_equals",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
            ]),
        ],
        transitions=[]
    )

def build_unk_002() -> Dict:
    """UNK-002: UNCONSTRAINED Bool (Decision 9)"""
    return make_graph(
        graph_id="unk_002_unconstrained_bool",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:MultiFactorAuthPresent", "Bool", ["true"], "session")
            ]),
        ],
        transitions=[]
    )

def build_unk_003() -> Dict:
    """UNK-003: Missing caller CONFIG"""
    return make_graph(
        graph_id="unk_003_missing_caller_config",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("sts:ExternalId", "StringEquals", ["ext-123"], "config")
            ], caller_config={}),
        ],
        transitions=[]
    )

def build_unk_004() -> Dict:
    """UNK-004: Missing RESET initializer"""
    return make_graph(
        graph_id="unk_004_missing_reset_initializer",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {}  # Missing provenance value
                             )})
            ]),
        ],
        transitions=[]
    )

UNK_BUILDERS = [
    build_unk_001,
    build_unk_002,
    build_unk_003,
    build_unk_004,
]

# ============================================================================
# Lifecycle Scenario Builders
# ============================================================================

def build_lif_001() -> Dict:
    """LIF-001: SESSION RESET across AssumeRole"""
    return make_graph(
        graph_id="lif_001_session_reset_assumerole",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Eng", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {"aws:SessionTag/Dept": "Eng"}
                             )})
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Eng"], "session")
            ]),
        ],
        transitions=[]
    )

def build_lif_002() -> Dict:
    """LIF-002: PRINCIPAL RESET across AssumeRole"""
    return make_graph(
        graph_id="lif_002_principal_reset_assumerole",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:PrincipalTag/Dept", "SET", "Eng", "principal"),
                make_produced("aws:PrincipalTag/Dept", "RESET", "", "principal",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:PrincipalTag/Dept", "principal",
                                 "produced_context", 1,
                                 {"aws:PrincipalTag/Dept": "Eng"}
                             )})
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:PrincipalTag/Dept", "StringEquals", ["Eng"], "principal")
            ]),
        ],
        transitions=[]
    )

LIF_BUILDERS = [
    build_lif_001,
    build_lif_002,
]

# ============================================================================
# PIVOT/EQUAL Scenario Builders
# ============================================================================

def build_piv_001() -> Dict:
    """PIVOT-001: Valid PIVOT rebind"""
    return make_graph(
        graph_id="piv_001_valid_pivot_rebind",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["203.0.113.0/24"], "request")
            ], produced=[
                make_produced("network_execution_origin", "SET", "203.0.113.50", "request"),
                make_produced("aws:SourceIp", "SET", "203.0.113.50", "request")
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SourceIp", "IpAddress", ["198.51.100.0/24"], "request")
            ], produced=[
                make_produced("aws:SourceIp", "SET", "198.51.100.75", "request")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SourceIp", "PIVOT_TRANSITION")
        ]
    )

PIV_BUILDERS = [build_piv_001]

# ============================================================================
# SCOPE RESET Scenario Builders
# ============================================================================

def build_scope_001() -> Dict:
    """SCOPE-001: Complete SESSION RESET"""
    return make_graph(
        graph_id="scope_001_complete_session_reset",
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Project", "SET", "Alpha", "session"),
                make_produced("aws:SessionIssuer", "SET", "arn:aws:iam::123456789012:role/RoleA", "session"),
                make_produced("aws:MultiFactorAuthPresent", "SET", "true", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "scope", target_scope="session",
                                 initializer_source="produced_context", generation=1,
                                 provenance={
                                     "aws:SessionTag/Dept": "Finance",
                                     "aws:SessionTag/Project": "Alpha",
                                     "aws:SessionIssuer": "arn:aws:iam::123456789012:role/RoleA",
                                     "aws:MultiFactorAuthPresent": "true"
                                 }
                             )})
            ]),
        ],
        transitions=[]
    )

SCOPE_BUILDERS = [build_scope_001]

# ============================================================================
# Edge Case Builders
# ============================================================================

def build_edge_001() -> Dict:
    """EDGE-001: Invalid RESET key"""
    return make_graph(
        graph_id="edge_001_invalid_reset_key",
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:InvalidKey", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:InvalidKey", "session",
                                 "produced_context", 1,
                                 {"aws:InvalidKey": "value"}
                             )})
            ]),
        ],
        transitions=[]
    )

EDGE_BUILDERS = [build_edge_001]

# ============================================================================
# Main Generator
# ============================================================================

def generate_all_scenarios() -> Dict[str, List[Dict]]:
    """Generate all discriminative scenarios organized by category."""
    scenarios = {
        "sat": [],
        "unsat": [],
        "unknown": [],
        "lifecycle": [],
        "pivot_equal": [],
        "scope_reset": [],
        "edge": [],
        "advanced": [],
    }
    
    # ============================================================
    # SAT Scenarios (target ~35)
    # ============================================================
    
    # Base SAT builders
    for builder in SAT_BUILDERS:
        scenarios["sat"].append(builder())
    
    # SAT: StringEquals with various keys and values
    sat_keys_values = [
        ("aws:SessionTag/Department", "session", ["Finance", "Engineering", "HR", "Sales", "Marketing"]),
        ("aws:PrincipalTag/Department", "principal", ["Finance", "Engineering", "HR", "Sales", "Marketing"]),
        ("aws:RequestTag/Project", "request", ["Alpha", "Beta", "Gamma", "Delta", "Epsilon"]),
        ("sts:ExternalId", "config", ["ext-123", "ext-456", "ext-789", "ext-abc", "ext-xyz"]),
        ("aws:SessionIssuer", "session", ["arn:aws:iam::123456789012:role/RoleA", "arn:aws:iam::123456789012:role/RoleB"]),
        ("aws:PrincipalArn", "principal", ["arn:aws:iam::123456789012:role/RoleA", "arn:aws:iam::123456789012:role/RoleB"]),
    ]
    
    for key, scope, values in sat_keys_values:
        for val in values:
            if len(scenarios["sat"]) >= 35:
                break
            graph_id = f"sat_{len(scenarios['sat'])+1:03d}_{key.replace(':', '_').replace('/', '_')}_{val}"
            scenarios["sat"].append(make_graph(
                graph_id=graph_id,
                size_tier="small",
                hops=[
                    make_hop(1, "sts:AssumeRole", required=[
                        make_predicate(key, "StringEquals", [val], scope)
                    ], produced=[
                        make_produced(key, "SET", val, scope)
                    ])
                ],
                transitions=[]
            ))
        if len(scenarios["sat"]) >= 35:
            break
    
    # SAT: Multi-hop StringEquals chain
    for i in range(3):
        if len(scenarios["sat"]) >= 35:
            break
        graph_id = f"sat_{len(scenarios['sat'])+1:03d}_multihop_chain_{i}"
        scenarios["sat"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ], produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session")
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ], produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session")
                ]),
                make_hop(3, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SessionTag/Dept", "EQUAL"),
                make_transition(2, 3, "aws:SessionTag/Dept", "EQUAL"),
            ]
        ))
    
    # SAT: Bool scenarios
    bool_scenarios = [
        ("aws:MultiFactorAuthPresent", "session", "true"),
        ("aws:MultiFactorAuthPresent", "session", "false"),
    ]
    for key, scope, val in bool_scenarios:
        if len(scenarios["sat"]) >= 35:
            break
        graph_id = f"sat_{len(scenarios['sat'])+1:03d}_{key}_{val}"
        scenarios["sat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate(key, "Bool", [val], scope)
                ], produced=[
                    make_produced(key, "SET", val, scope)
                ])
            ],
            transitions=[]
        ))
    
    # SAT: CIDR scenarios
    cidr_scenarios = [
        ("10.0.0.0/16", "10.0.1.5"),
        ("192.168.0.0/16", "192.168.1.10"),
        ("172.16.0.0/12", "172.16.0.100"),
    ]
    for cidr, ip in cidr_scenarios:
        if len(scenarios["sat"]) >= 35:
            break
        graph_id = f"sat_{len(scenarios['sat'])+1:03d}_cidr_{cidr.replace('/', '_').replace('.', '_')}"
        scenarios["sat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", [cidr], "request")
                ], produced=[
                    make_produced("aws:SourceIp", "SET", ip, "request")
                ])
            ],
            transitions=[]
        ))
    
    # SAT: RESET + AssumeRole + EQUAL chain
    if len(scenarios["sat"]) < 35:
        graph_id = f"sat_{len(scenarios['sat'])+1:03d}_reset_assumerole_equal"
        scenarios["sat"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Eng", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Eng"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Eng"], "session")
                ], produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Eng", "session")
                ]),
                make_hop(3, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Eng"], "session")
                ]),
            ],
            transitions=[
                make_transition(2, 3, "aws:SessionTag/Dept", "EQUAL")
            ]
        ))
    
    # ============================================================
    # UNSAT Scenarios (target ~35)
    # ============================================================
    
    # Base UNSAT builders
    for builder in UNSAT_BUILDERS:
        scenarios["unsat"].append(builder())
    
    # UNSAT: StringEquals contradictions
    unsat_string_pairs = [
        ("aws:SessionTag/Dept", "session", "Finance", "Engineering"),
        ("aws:PrincipalTag/Dept", "principal", "Finance", "Engineering"),
        ("aws:RequestTag/Project", "request", "Alpha", "Beta"),
        ("sts:ExternalId", "config", "ext-123", "ext-456"),
        ("aws:SessionIssuer", "session", "arn:aws:iam::123456789012:role/RoleA", "arn:aws:iam::123456789012:role/RoleB"),
    ]
    
    for key, scope, val1, val2 in unsat_string_pairs:
        if len(scenarios["unsat"]) >= 35:
            break
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_{key.replace(':', '_').replace('/', '_')}_contradiction"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate(key, "StringEquals", [val1], scope)
                ], produced=[
                    make_produced(key, "SET", val1, scope)
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate(key, "StringEquals", [val2], scope)
                ]),
            ],
            transitions=[
                make_transition(1, 2, key, "EQUAL")
            ]
        ))
    
    # UNSAT: Bool contradictions
    bool_contradictions = [
        ("aws:MultiFactorAuthPresent", "session", "true", "false"),
    ]
    for key, scope, val1, val2 in bool_contradictions:
        if len(scenarios["unsat"]) >= 35:
            break
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_{key}_contradiction"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate(key, "Bool", [val1], scope)
                ], produced=[
                    make_produced(key, "SET", val1, scope)
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate(key, "Bool", [val2], scope)
                ]),
            ],
            transitions=[
                make_transition(1, 2, key, "EQUAL")
            ]
        ))
    
    # UNSAT: CIDR disjoint under EQUAL
    cidr_disjoint_pairs = [
        ("10.0.0.0/16", "192.168.0.0/16"),
        ("10.0.0.0/16", "172.16.0.0/12"),
        ("192.168.0.0/16", "172.16.0.0/12"),
        ("203.0.113.0/24", "198.51.100.0/24"),
    ]
    for cidr1, cidr2 in cidr_disjoint_pairs:
        if len(scenarios["unsat"]) >= 35:
            break
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_cidr_disjoint_{cidr1.replace('/', '_').replace('.', '_')}_vs_{cidr2.replace('/', '_').replace('.', '_')}"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", [cidr1], "request")
                ], produced=[
                    make_produced("aws:SourceIp", "SET", "10.0.1.5", "request")
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", [cidr2], "request")
                ], produced=[
                    make_produced("aws:SourceIp", "SET", "192.168.1.5", "request")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SourceIp", "EQUAL")
            ]
        ))
    
    # UNSAT: Null(false) + StringEquals
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_null_false_string_conflict"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "Null", ["false"], "session"),
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ], produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session")
                ]),
            ],
            transitions=[]
        ))
    
    # UNSAT: RESET contradiction
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_reset_contradiction"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Finance"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SessionTag/Dept", "EQUAL")
            ]
        ))
    
    # UNSAT: CLEAR + StringEquals
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_clear_string_conflict"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ], produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "CLEAR", "", "session")
                ]),
            ],
            transitions=[]
        ))
    
    # UNSAT: Historical contradiction
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_historical_contradiction"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Finance"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Engineering", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 2,
                                     {"aws:SessionTag/Dept": "Engineering"}
                                 )})
                ]),
                make_hop(3, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ]),
            ],
            transitions=[
                make_transition(2, 3, "aws:SessionTag/Dept", "EQUAL")
            ]
        ))
    
    # UNSAT: RESET + PIVOT conflict
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_reset_pivot_conflict"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", ["203.0.113.0/24"], "request")
                ], produced=[
                    make_produced("network_execution_origin", "SET", "203.0.113.50", "request"),
                    make_produced("aws:SourceIp", "SET", "203.0.113.50", "request"),
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Finance"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", ["198.51.100.0/24"], "request"),
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")
                ], produced=[
                    make_produced("aws:SourceIp", "SET", "198.51.100.75", "request")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SourceIp", "PIVOT_TRANSITION"),
            ]
        ))
    
    # UNSAT: EQUAL then RESET conflict
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_equal_then_reset_conflict"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ], produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session")
                ]),
                make_hop(2, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 2,
                                     {"aws:SessionTag/Dept": "Engineering"}
                                 )})
                ]),
                make_hop(3, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SessionTag/Dept", "EQUAL"),
                make_transition(2, 3, "aws:SessionTag/Dept", "EQUAL")
            ]
        ))
    
    # UNSAT: PRINCIPAL contradiction
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_principal_contradiction"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:PrincipalTag/Dept", "StringEquals", ["Finance"], "principal")
                ], produced=[
                    make_produced("aws:PrincipalTag/Dept", "SET", "Finance", "principal")
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:PrincipalTag/Dept", "StringEquals", ["Engineering"], "principal")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:PrincipalTag/Dept", "EQUAL")
            ]
        ))
    
    # UNSAT: CONFIG contradiction
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_config_contradiction"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("sts:ExternalId", "StringEquals", ["ext-123"], "config")
                ], produced=[
                    make_produced("sts:ExternalId", "SET", "ext-123", "config")
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("sts:ExternalId", "StringEquals", ["ext-456"], "config")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "sts:ExternalId", "EQUAL")
            ]
        ))
    
    # UNSAT: SESSION contradiction
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_session_contradiction"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionIssuer", "StringEquals", ["arn:aws:iam::123456789012:role/RoleA"], "session")
                ], produced=[
                    make_produced("aws:SessionIssuer", "SET", "arn:aws:iam::123456789012:role/RoleA", "session")
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionIssuer", "StringEquals", ["arn:aws:iam::123456789012:role/RoleB"], "session")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SessionIssuer", "EQUAL")
            ]
        ))
    
    # UNSAT: RESET + AssumeRole conflict
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_reset_assumerole_conflict"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Finance"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SessionTag/Dept", "EQUAL")
            ]
        ))
    
    # UNSAT: Multi-hop RESET chain break
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_multihop_reset_chain_break"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Finance"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Engineering", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 2,
                                     {"aws:SessionTag/Dept": "Engineering"}
                                 )})
                ]),
                make_hop(3, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Marketing"], "session")
                ]),
            ],
            transitions=[
                make_transition(2, 3, "aws:SessionTag/Dept", "EQUAL")
            ]
        ))
    
    # UNSAT: SCOPE RESET incomplete
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_scope_reset_incomplete"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "scope", target_scope="session",
                                     initializer_source="produced_context", generation=1,
                                     provenance={
                                         "aws:SessionTag/Dept": "Finance"
                                         # Missing aws:SessionIssuer, aws:MultiFactorAuthPresent
                                     }
                                 )})
                ]),
            ],
            transitions=[]
        ))
    
    # UNSAT: CLEAR + RESET same hop
    if len(scenarios["unsat"]) < 35:
        graph_id = f"unsat_{len(scenarios['unsat'])+1:03d}_clear_reset_same_hop"
        scenarios["unsat"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "CLEAR", "", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Engineering"}
                                 )})
                ]),
            ],
            transitions=[]
        ))
    
    # ============================================================
    # UNKNOWN Scenarios (target ~35)
    # ============================================================
    
    # Base UNKNOWN builders
    for builder in UNK_BUILDERS:
        scenarios["unknown"].append(builder())
    
    # UNKNOWN: UNCONSTRAINED StringEquals (Decision 9)
    unk_string_keys = [
        ("aws:SessionTag/Dept", "session"),
        ("aws:PrincipalTag/Dept", "principal"),
        ("aws:RequestTag/Project", "request"),
        ("sts:ExternalId", "config"),
        ("aws:SessionIssuer", "session"),
        ("aws:PrincipalArn", "principal"),
        ("aws:SessionTag/Project", "session"),
        ("aws:RequestTag/Environment", "request"),
        ("aws:PrincipalTag/Team", "principal"),
        ("aws:RequestTag/Owner", "request"),
    ]
    for key, scope in unk_string_keys:
        if len(scenarios["unknown"]) >= 35:
            break
        graph_id = f"unk_{len(scenarios['unknown'])+1:03d}_{key.replace(':', '_').replace('/', '_')}_unconstrained_string"
        scenarios["unknown"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate(key, "StringEquals", ["some-value"], scope)
                ])
            ],
            transitions=[]
        ))
    
    # UNKNOWN: UNCONSTRAINED Bool (Decision 9)
    unk_bool_keys = [
        ("aws:MultiFactorAuthPresent", "session"),
    ]
    for key, scope in unk_bool_keys:
        if len(scenarios["unknown"]) >= 35:
            break
        graph_id = f"unk_{len(scenarios['unknown'])+1:03d}_{key}_unconstrained_bool"
        scenarios["unknown"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate(key, "Bool", ["true"], scope)
                ])
            ],
            transitions=[]
        ))
    
    # UNKNOWN: Missing caller CONFIG
    if len(scenarios["unknown"]) < 35:
        graph_id = f"unk_{len(scenarios['unknown'])+1:03d}_missing_caller_config"
        scenarios["unknown"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("sts:ExternalId", "StringEquals", ["ext-123"], "config")
                ], caller_config={}),
            ],
            transitions=[]
        ))
    
    # UNKNOWN: Incomplete SCOPE RESET
    if len(scenarios["unknown"]) < 35:
        graph_id = f"unk_{len(scenarios['unknown'])+1:03d}_incomplete_scope_reset"
        scenarios["unknown"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "scope", target_scope="session",
                                     initializer_source="produced_context", generation=1,
                                     provenance={
                                         "aws:SessionTag/Dept": "Finance"
                                         # Missing aws:SessionIssuer, aws:MultiFactorAuthPresent
                                     }
                                 )})
                ]),
            ],
            transitions=[]
        ))
    
    # UNKNOWN: Unsupported registry key
    unsupported_keys = [
        ("aws:SourceVpc", "request"),
        ("aws:PrincipalOrgID", "principal"),
        ("aws:MultiFactorAuthAge", "session"),
        ("aws:VPCSourceIp", "request"),
        ("aws:PrincipalType", "principal"),
        ("aws:userid", "principal"),
        ("aws:TokenIssueTime", "request"),
    ]
    for key, scope in unsupported_keys:
        if len(scenarios["unknown"]) >= 35:
            break
        graph_id = f"unk_{len(scenarios['unknown'])+1:03d}_{key.replace(':', '_')}_unsupported"
        scenarios["unknown"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate(key, "StringEquals", ["value"], scope)
                ])
            ],
            transitions=[]
        ))
    
    # UNKNOWN: StringLike wildcards (unsupported)
    if len(scenarios["unknown"]) < 35:
        graph_id = f"unk_{len(scenarios['unknown'])+1:03d}_stringlike_wildcard"
        scenarios["unknown"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringLike", ["Finance*"], "session")
                ])
            ],
            transitions=[]
        ))
    
    # UNKNOWN: Malformed RESET metadata
    if len(scenarios["unknown"]) < 35:
        graph_id = f"unk_{len(scenarios['unknown'])+1:03d}_malformed_reset_metadata"
        scenarios["unknown"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": {
                                     "target_type": "key",
                                     # Missing required fields
                                 }})
                ]),
            ],
            transitions=[]
        ))
    
    # UNKNOWN: Missing RESET initializer
    if len(scenarios["unknown"]) < 35:
        graph_id = f"unk_{len(scenarios['unknown'])+1:03d}_missing_reset_initializer_v2"
        scenarios["unknown"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {}  # Missing provenance value
                                 )})
                ]),
            ],
            transitions=[]
        ))
    
    # ============================================================
    # LIFECYCLE Scenarios (target ~20)
    # ============================================================
    
    # Base lifecycle builders
    for builder in LIF_BUILDERS:
        scenarios["lifecycle"].append(builder())
    
    # Lifecycle: SESSION RESET across AssumeRole
    for scope in ["session", "principal", "config", "request"]:
        if len(scenarios["lifecycle"]) >= 20:
            break
        key_map = {
            "session": "aws:SessionTag/Dept",
            "principal": "aws:PrincipalTag/Dept", 
            "config": "sts:ExternalId",
            "request": "aws:RequestTag/Project"
        }
        key = key_map[scope]
        graph_id = f"lif_{len(scenarios['lifecycle'])+1:03d}_{scope}_reset_assumerole"
        scenarios["lifecycle"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced(key, "SET", "value1", scope),
                    make_produced(key, "RESET", "", scope,
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", key, scope,
                                     "produced_context", 1,
                                     {key: "value1"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate(key, "StringEquals", ["value1"], scope)
                ]),
            ],
            transitions=[]
        ))
    
    # Lifecycle: Multi-hop RESET chain
    for i in range(5):
        if len(scenarios["lifecycle"]) >= 20:
            break
        graph_id = f"lif_{len(scenarios['lifecycle'])+1:03d}_multihop_reset_chain_{i}"
        scenarios["lifecycle"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Finance"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 2,
                                     {"aws:SessionTag/Dept": "Finance"}
                                 )})
                ]),
                make_hop(3, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ]),
            ],
            transitions=[
                make_transition(2, 3, "aws:SessionTag/Dept", "EQUAL")
            ]
        ))
    
    # Lifecycle: RESET + AssumeRole + PIVOT
    if len(scenarios["lifecycle"]) < 20:
        graph_id = f"lif_{len(scenarios['lifecycle'])+1:03d}_reset_assumerole_pivot"
        scenarios["lifecycle"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", ["203.0.113.0/24"], "request")
                ], produced=[
                    make_produced("network_execution_origin", "SET", "203.0.113.50", "request"),
                    make_produced("aws:SourceIp", "SET", "203.0.113.50", "request"),
                    make_produced("aws:SessionTag/Dept", "SET", "Eng", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Eng"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", ["198.51.100.0/24"], "request"),
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Eng"], "session")
                ], produced=[
                    make_produced("aws:SourceIp", "SET", "198.51.100.75", "request")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SourceIp", "PIVOT_TRANSITION"),
            ]
        ))
    
    # ============================================================
    # PIVOT/EQUAL Scenarios (target ~15)
    # ============================================================
    
    for builder in PIV_BUILDERS:
        scenarios["pivot_equal"].append(builder())
    
    # More PIVOT scenarios
    for i in range(5):
        if len(scenarios["pivot_equal"]) >= 15:
            break
        graph_id = f"piv_{len(scenarios['pivot_equal'])+1:03d}_pivot_scenario_{i}"
        scenarios["pivot_equal"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", ["203.0.113.0/24"], "request")
                ], produced=[
                    make_produced("network_execution_origin", "SET", "203.0.113.50", "request"),
                    make_produced("aws:SourceIp", "SET", "203.0.113.50", "request")
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate("aws:SourceIp", "IpAddress", ["198.51.100.0/24"], "request")
                ], produced=[
                    make_produced("aws:SourceIp", "SET", "198.51.100.75", "request")
                ]),
            ],
            transitions=[
                make_transition(1, 2, "aws:SourceIp", "PIVOT_TRANSITION")
            ]
        ))
    
    # EQUAL scenarios
    equal_keys = [
        "aws:SessionTag/Dept", "aws:PrincipalTag/Dept", "aws:RequestTag/Project",
        "aws:SessionIssuer", "aws:PrincipalArn", "sts:ExternalId"
    ]
    for key in equal_keys:
        if len(scenarios["pivot_equal"]) >= 15:
            break
        scope_map = {
            "aws:SessionTag/Dept": "session",
            "aws:PrincipalTag/Dept": "principal",
            "aws:RequestTag/Project": "request",
            "aws:SessionIssuer": "session",
            "aws:PrincipalArn": "principal",
            "sts:ExternalId": "config"
        }
        scope = scope_map[key]
        graph_id = f"eq_{len(scenarios['pivot_equal'])+1:03d}_{key.replace(':', '_').replace('/', '_')}_equal"
        scenarios["pivot_equal"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate(key, "StringEquals", ["value1"], scope)
                ], produced=[
                    make_produced(key, "SET", "value1", scope)
                ]),
                make_hop(2, "sts:AssumeRole", required=[
                    make_predicate(key, "StringEquals", ["value1"], scope)
                ]),
            ],
            transitions=[
                make_transition(1, 2, key, "EQUAL")
            ]
        ))
    
    # ============================================================
    # SCOPE RESET Scenarios (target ~10)
    # ============================================================
    
    for builder in SCOPE_BUILDERS:
        scenarios["scope_reset"].append(builder())
    
    # More SCOPE RESET scenarios
    scope_reset_specs = [
        ("session", ["aws:SessionTag/Dept", "aws:SessionTag/Project", "aws:SessionIssuer", "aws:MultiFactorAuthPresent"]),
        ("request", ["aws:RequestTag/Project", "aws:UserAgent"]),
        ("config", ["sts:ExternalId"]),
        ("principal", ["aws:PrincipalTag/Dept", "aws:PrincipalArn"]),
    ]
    
    for scope, keys in scope_reset_specs:
        if len(scenarios["scope_reset"]) >= 10:
            break
        provenance = {k: f"value_{k}" for k in keys}
        graph_id = f"scope_{len(scenarios['scope_reset'])+1:03d}_{scope}_complete_reset"
        scenarios["scope_reset"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced(k, "SET", f"value_{k}", scope) for k in keys
                ] + [
                    make_produced(keys[0], "RESET", "", scope,
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "scope", target_scope=scope,
                                     initializer_source="produced_context", generation=1,
                                     provenance=provenance
                                 )})
                ]),
            ],
            transitions=[]
        ))
    
    # ============================================================
    # ADVANCED Scenarios (target ~15)
    # ============================================================
    
    # Advanced: RESET + CLEAR conflict
    graph_id = f"adv_{len(scenarios['advanced'])+1:03d}_reset_clear_conflict"
    scenarios["advanced"].append(make_graph(
        graph_id=graph_id,
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {"aws:SessionTag/Dept": "Finance"}
                             )}),
                make_produced("aws:SessionTag/Dept", "CLEAR", "", "session")
            ]),
        ],
        transitions=[]
    ))
    
    # Advanced: CLEAR then RESET
    graph_id = f"adv_{len(scenarios['advanced'])+1:03d}_clear_then_reset"
    scenarios["advanced"].append(make_graph(
        graph_id=graph_id,
        size_tier="small",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Dept", "CLEAR", "", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {"aws:SessionTag/Dept": "Engineering"}
                             )})
            ]),
        ],
        transitions=[]
    ))
    
    # Advanced: RESET + CLEAR + RESET chain
    graph_id = f"adv_{len(scenarios['advanced'])+1:03d}_reset_clear_reset_chain"
    scenarios["advanced"].append(make_graph(
        graph_id=graph_id,
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {"aws:SessionTag/Dept": "Finance"}
                             )})
            ]),
            make_hop(2, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "CLEAR", "", "session"),
            ]),
            make_hop(3, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 3,
                                 {"aws:SessionTag/Dept": "Engineering"}
                             )})
            ]),
            make_hop(4, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")
            ]),
        ],
        transitions=[
            make_transition(3, 4, "aws:SessionTag/Dept", "EQUAL")
        ]
    ))
    
    # Advanced: Generation isolation violation
    graph_id = f"adv_{len(scenarios['advanced'])+1:03d}_generation_isolation"
    scenarios["advanced"].append(make_graph(
        graph_id=graph_id,
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {"aws:SessionTag/Dept": "Finance"}
                             )})
            ]),
            make_hop(2, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Engineering"], "session")
            ]),
        ],
        transitions=[
            make_transition(1, 2, "aws:SessionTag/Dept", "EQUAL")
        ]
    ))
    
    # Advanced: Multi-hop RESET + CLEAR
    graph_id = f"adv_{len(scenarios['advanced'])+1:03d}_multihop_reset_clear"
    scenarios["advanced"].append(make_graph(
        graph_id=graph_id,
        size_tier="medium",
        hops=[
            make_hop(1, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                             attributes={"reset_metadata": make_reset_metadata(
                                 "key", "aws:SessionTag/Dept", "session",
                                 "produced_context", 1,
                                 {"aws:SessionTag/Dept": "Finance"}
                             )})
            ]),
            make_hop(2, "sts:AssumeRole", produced=[
                make_produced("aws:SessionTag/Dept", "CLEAR", "", "session"),
            ]),
            make_hop(3, "sts:AssumeRole", required=[
                make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
            ]),
        ],
        transitions=[
            make_transition(1, 3, "aws:SessionTag/Dept", "EQUAL")
        ]
    ))
    
    # More advanced scenarios to reach ~15
    for i in range(10):
        if len(scenarios["advanced"]) >= 15:
            break
        graph_id = f"adv_{len(scenarios['advanced'])+1:03d}_complex_{i}"
        scenarios["advanced"].append(make_graph(
            graph_id=graph_id,
            size_tier="medium",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Finance", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 1,
                                     {"aws:SessionTag/Dept": "Finance"}
                                 )})
                ]),
                make_hop(2, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "SET", "Engineering", "session"),
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "key", "aws:SessionTag/Dept", "session",
                                     "produced_context", 2,
                                     {"aws:SessionTag/Dept": "Engineering"}
                                 )})
                ]),
                make_hop(3, "sts:AssumeRole", required=[
                    make_predicate("aws:SessionTag/Dept", "StringEquals", ["Finance"], "session")
                ]),
            ],
            transitions=[
                make_transition(2, 3, "aws:SessionTag/Dept", "EQUAL")
            ]
        ))
    
    # ============================================================
    # EDGE Cases (target ~10)
    # ============================================================
    
    for builder in EDGE_BUILDERS:
        scenarios["edge"].append(builder())
    
    # More edge cases
    edge_cases = [
        ("aws:InvalidKey", "session"),
        ("aws:CurrentTime", "request"),
        ("aws:MultiFactorAuthAge", "session"),
        ("sts:RoleSessionName", "session"),
        ("aws:PrincipalType", "principal"),
        ("aws:userid", "principal"),
        ("aws:TokenIssueTime", "request"),
        ("aws:VPCSourceIp", "request"),
    ]
    
    for key, scope in edge_cases:
        if len(scenarios["edge"]) >= 15:
            break
        graph_id = f"edge_{len(scenarios['edge'])+1:03d}_{key.replace(':', '_')}_invalid"
        scenarios["edge"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", required=[
                    make_predicate(key, "StringEquals", ["value"], scope)
                ])
            ],
            transitions=[]
        ))
    
    # Incomplete SCOPE RESET edge cases
    for scope in ["session", "request", "config", "principal"]:
        if len(scenarios["edge"]) >= 15:
            break
        keys_map = {
            "session": ["aws:SessionTag/Dept", "aws:SessionTag/Project", "aws:SessionIssuer", "aws:MultiFactorAuthPresent"],
            "request": ["aws:RequestTag/Project", "aws:UserAgent"],
            "config": ["sts:ExternalId"],
            "principal": ["aws:PrincipalTag/Dept", "aws:PrincipalArn"]
        }
        keys = keys_map.get(scope, [])
        if len(keys) <= 1:
            continue
        # Create incomplete provenance (missing one key)
        provenance = {k: f"value_{k}" for k in keys[:-1]}  # Missing last key
        graph_id = f"edge_{len(scenarios['edge'])+1:03d}_{scope}_incomplete_reset"
        scenarios["edge"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced(k, "SET", f"value_{k}", scope) for k in keys
                ] + [
                    make_produced(keys[0], "RESET", "", scope,
                                 attributes={"reset_metadata": make_reset_metadata(
                                     "scope", target_scope=scope,
                                     initializer_source="produced_context", generation=1,
                                     provenance=provenance
                                 )})
                ]),
            ],
            transitions=[]
        ))
    
    # Malformed RESET metadata edge cases
    if len(scenarios["edge"]) < 15:
        graph_id = f"edge_{len(scenarios['edge'])+1:03d}_malformed_reset_metadata"
        scenarios["edge"].append(make_graph(
            graph_id=graph_id,
            size_tier="small",
            hops=[
                make_hop(1, "sts:AssumeRole", produced=[
                    make_produced("aws:SessionTag/Dept", "RESET", "", "session",
                                 attributes={"reset_metadata": {
                                     "target_type": "invalid_type",
                                     "target_key": "aws:SessionTag/Dept",
                                     "target_scope": "session"
                                 }})
                ]),
            ],
            transitions=[]
        ))
    
    return scenarios

def build_complete_dataset(scenarios: Dict[str, List[Dict]]) -> Dict:
    """Build complete dataset with all scenarios."""
    all_graphs = []
    for category, graphs in scenarios.items():
        all_graphs.extend(graphs)
    
    # Shuffle with fixed seed for reproducibility
    rng.shuffle(all_graphs)
    
    return {
        "version": "1.0",
        "seed": hex(SEED),
        "description": "CCPF Phase 5.2.2 Discriminative Benchmark Extension",
        "graphs": all_graphs
    }

def main():
    """Generate and save the benchmark extension."""
    print("Generating discriminative benchmark extension...")
    print(f"Seed: {hex(SEED)}")
    
    scenarios = generate_all_scenarios()
    
    print("\nScenario counts by category:")
    for cat, graphs in scenarios.items():
        print(f"  {cat}: {len(graphs)}")
    
    total = sum(len(g) for g in scenarios.values())
    print(f"\nTotal: {total} scenarios")
    
    dataset = build_complete_dataset(scenarios)
    
    # Save to file
    output_dir = Path("research-results/v1.0/datasets")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "exp_extended_v1.json"
    
    with open(output_path, 'w') as f:
        json.dump(dataset, f, indent=2)
    
    print(f"\nSaved to: {output_path}")
    
    # Also save individual category files for reference
    for cat, graphs in scenarios.items():
        cat_data = {
            "version": "1.0",
            "seed": hex(SEED),
            "category": cat,
            "graphs": graphs
        }
        cat_path = output_dir / f"exp_{cat}_v1.json"
        with open(cat_path, 'w') as f:
            json.dump(cat_data, f, indent=2)
    
    print("Category files saved.")

if __name__ == "__main__":
    main()