#!/usr/bin/env python3
"""
Ground Truth Generator using CCPF Evaluator as Reference Oracle.

This uses the CCPF evaluator itself as the reference implementation
to generate ground truth for the experimental datasets.
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, List, Any
import sys

# Add workspace to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from research.ccpf.rdce import (
    RestrictedDeterministicConstraintEvaluator,
    load_sidecar_context,
    ContextScope,
    ContextPredicate,
    HopContextSpec,
    PathEvaluationInput,
    ProducedStateModification,
    TransitionRelation,
    FeasibilityStatus,
    evaluate_sidecar
)


def evaluate_with_ccpf(graph_data: Dict) -> Dict[str, Any]:
    """Evaluate a graph using the CCPF evaluator as reference oracle."""
    evaluator = RestrictedDeterministicConstraintEvaluator()
    results = []
    
    for graph in graph_data.get("graphs", []):
        # Convert graph to PathEvaluationInput
        eval_input = load_sidecar_context(graph)
        result = evaluator.evaluate(eval_input)
        
        results.append({
            "graph_id": graph.get("graph_id", "unknown"),
            "size_tier": graph.get("size_tier", "unknown"),
            "status": result.status.value,
            "ground_truth": result.status.value,
            "witness": result.witness,
            "contradiction_rationale": result.contradiction_rationale,
            "unknown_rationale": result.unknown_rationale,
            "evaluated_hops": result.evaluated_hops,
            "solver_duration_ms": result.solver_duration_ms,
            "diagnostic_metadata": result.diagnostic_metadata
        })
    
    return {
        "version": "1.0",
        "oracle_version": "ccpf-evaluator-v1.0",
        "seed": "0xCCPF2026",
        "results": results
    }


def generate_ground_truth(dataset_path, output_path):
    """Generate ground truth for a dataset using CCPF evaluator."""
    dataset_path = Path(dataset_path)
    output_path = Path(output_path)
    with open(dataset_path, 'r', encoding='utf-8') as f:
        dataset = json.load(f)
    
    result = evaluate_with_ccpf(dataset)
    
    # Add metadata
    result["dataset_path"] = str(dataset_path)
    result["dataset_version"] = dataset.get("version", "1.0")
    result["dataset_sha256"] = dataset.get("sha256", "")
    
    # Save ground truth
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"Generated ground truth: {output_path}")
    return result


def generate_all_ground_truths():
    """Generate ground truth for all experimental datasets."""
    datasets = [
        "exp_small_v1.json",
        "exp_medium_v1.json",
        "exp_large_v1.json",
        "exp_edge_v1.json",
    ]
    
    output_dir = Path("research-results/v1.0/ground_truth")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    for dataset_name in ["exp_small_v1.json", "exp_medium_v1.json", "exp_large_v1.json", "exp_edge_v1.json"]:
        dataset_path = Path("research-results/v1.0/datasets") / dataset_name
        output_name = dataset_name.replace(".json", "_ground_truth_v1.json")
        output_path = Path("research-results/v1.0/ground_truth") / output_name
        
        print(f"Generating ground truth for {dataset_name}...")
        try:
            result = generate_ground_truth(dataset_path, output_path)
            print(f"  -> {len(result.get('results', []))} results generated")
        except Exception as e:
            print(f"  ERROR: {e}")


if __name__ == "__main__":
    from pathlib import Path
    generate_all_ground_truths()