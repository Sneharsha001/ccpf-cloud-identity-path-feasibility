#!/usr/bin/env python3
"""
Phase 5.3: Z3 Oracle Validation

Validates CCPF evaluator against independent Z3 oracle within supported constraint fragment.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

# Import CCPF evaluator
from research.ccpf.rdce import (
    RestrictedDeterministicConstraintEvaluator,
    FeasibilityStatus,
)
from scripts.run_experiments import graph_to_eval_input, load_datasets

# Import Z3 oracle
sys.path.insert(0, str(Path(__file__).parent))
from z3_oracle_v2 import Z3Oracle, Z3_AVAILABLE


def evaluate_ccpf(graph: Dict) -> Dict:
    """Evaluate graph with CCPF evaluator."""
    eval_input = graph_to_eval_input(graph)
    evaluator = RestrictedDeterministicConstraintEvaluator()
    result = evaluator.evaluate(eval_input)
    
    return {
        "graph_id": graph.get("graph_id", "unknown"),
        "feasibility": result.status.value,
        "witness": result.witness,
        "contradiction_rationale": result.contradiction_rationale,
        "unknown_rationale": result.unknown_rationale,
    }


def evaluate_z3(graph: Dict) -> Dict:
    """Evaluate graph with Z3 oracle."""
    if not Z3_AVAILABLE:
        return {
            "graph_id": graph.get("graph_id", "unknown"),
            "feasibility": "UNSUPPORTED",
            "note": "Z3 not available",
        }
    
    oracle = Z3Oracle()
    # Z3 oracle expects a dataset format with "graphs" key
    dataset = {"graphs": [graph]}
    result = oracle.evaluate(dataset)
    z3_result = result["results"][0] if result["results"] else {}
    
    return {
        "graph_id": graph.get("graph_id", "unknown"),
        "feasibility": z3_result.get("status", "ERROR"),
        "witness": z3_result.get("witness"),
        "note": z3_result.get("note", ""),
    }


def is_supported_fragment(graph: Dict) -> bool:
    """Check if graph uses only Z3-supported constraint fragment."""
    supported_ops = {"IpAddress", "NotIpAddress", "StringEquals", "StringLike", "Bool", "Null"}
    supported_scopes = {"request", "session", "principal", "config"}
    
    for spec in graph.get("context_specifications", []):
        for rc in spec.get("required_context", []):
            op = rc.get("operator", "")
            scope = rc.get("scope", "").lower()
            if op not in supported_ops:
                return False
            if scope not in supported_scopes:
                return False
    return True


def main():
    print("=" * 60)
    print("Phase 5.3: Z3 Oracle Validation")
    print("=" * 60)
    
    if not Z3_AVAILABLE:
        print("Z3 not available - skipping validation")
        return
    
    # Load benchmark
    print("Loading benchmark...")
    datasets = load_datasets()
    graphs = []
    for tier, gs in datasets.items():
        for g in gs:
            g['_tier'] = tier
        graphs.extend(gs)
    
    print(f"Loaded {len(graphs)} graphs")
    
    # Filter to supported fragment
    supported_graphs = [g for g in graphs if is_supported_fragment(g)]
    print(f"Supported fragment: {len(supported_graphs)}/{len(graphs)} graphs")
    
    # Results structure
    results = {
        "total": len(graphs),
        "supported_fragment": len(supported_graphs),
        "agreement": {"SAT": 0, "UNSAT": 0, "UNKNOWN": 0},
        "disagreement": [],
        "unsupported": [],
        "errors": [],
    }
    
    print("\nEvaluating supported fragment graphs...")
    for i, g in enumerate(supported_graphs):
        if i % 20 == 0:
            print(f"  {i+1}/{len(supported_graphs)}")
        
        try:
            ccpf_result = evaluate_ccpf(g)
            z3_result = evaluate_z3(g)
            
            if z3_result["feasibility"] == "UNSUPPORTED":
                continue
            
            ccpf_feas = ccpf_result["feasibility"]
            z3_feas = z3_result["feasibility"]
            
            if ccpf_feas == z3_feas:
                if ccpf_feas in results["agreement"]:
                    results["agreement"][ccpf_feas] += 1
            else:
                results["disagreement"].append({
                    "graph_id": g.get("graph_id", "unknown"),
                    "ccpf": ccpf_feas,
                    "z3": z3_feas,
                    "ccpf_rationale": ccpf_result.get("unknown_rationale") or ccpf_result.get("contradiction_rationale"),
                    "z3_note": z3_result.get("note", ""),
                    "ccpf_witness": ccpf_result.get("witness"),
                    "z3_witness": z3_result.get("witness"),
                })
        except Exception as e:
            results["errors"].append({
                "graph_id": g.get("graph_id", "unknown"),
                "error": str(e),
            })
    
    # Also evaluate unsupported graphs for reference
    unsupported_graphs = [g for g in graphs if not is_supported_fragment(g)]
    print(f"\nUnsupported fragment: {len(unsupported_graphs)} graphs")
    
    for g in unsupported_graphs[:10]:  # Sample
        ccpf_result = evaluate_ccpf(g)
        results["unsupported"].append({
            "graph_id": g.get("graph_id", "unknown"),
            "ccpf": ccpf_result["feasibility"],
            "reason": "unsupported_operator_or_scope",
        })
    
    # Print summary
    print(f"\n{'='*60}")
    print("Z3 VALIDATION SUMMARY")
    print(f"{'='*60}")
    print(f"Total graphs: {results['total']}")
    print(f"Supported fragment: {results['supported_fragment']}")
    print(f"Agreements: SAT={results['agreement']['SAT']}, UNSAT={results['agreement']['UNSAT']}, UNKNOWN={results['agreement']['UNKNOWN']}")
    print(f"Disagreements: {len(results['disagreement'])}")
    print(f"Errors: {len(results['errors'])}")
    
    if results["disagreement"]:
        print(f"\nDisagreement details:")
        for d in results["disagreement"][:10]:
            print(f"  {d['graph_id']}: CCPF={d['ccpf']}, Z3={d['z3']}")
            print(f"    CCPF rationale: {d['ccpf_rationale'][:100] if d['ccpf_rationale'] else 'N/A'}")
            print(f"    Z3 note: {d['z3_note']}")
    
    # Save results
    output_dir = Path("results/phase53/oracle")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / "z3_validation_v1.json", "w") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()