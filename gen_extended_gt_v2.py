#!/usr/bin/env python3
"""
Generate ground truth for extended benchmark using CCPF evaluator.
"""

import json
import sys
from pathlib import Path
from typing import Dict

sys.path.insert(0, str(Path(__file__).parent))

from research.ccpf.rdce import (
    RestrictedDeterministicConstraintEvaluator,
    PathEvaluationInput,
    load_sidecar_context,
)
from scripts.run_experiments import graph_to_eval_input


def load_dataset(path: Path):
    with open(path, 'r') as f:
        return json.load(f)


def evaluate_graph(graph: Dict, evaluator: RestrictedDeterministicConstraintEvaluator) -> Dict:
    """Evaluate a single graph and return ground truth result."""
    eval_input = graph_to_eval_input(graph)
    result = evaluator.evaluate(eval_input)
    
    return {
        "graph_id": graph.get("graph_id", "unknown"),
        "size_tier": graph.get("size_tier", "unknown"),
        "status": result.status.value,
        "ground_truth": result.status.value,
        "witness": result.witness,
        "contradiction_rationale": result.contradiction_rationale,
        "unknown_rationale": result.unknown_rationale,
        "evaluated_hops": result.evaluated_hops,
        "solver_duration_ms": result.solver_duration_ms,
    }


def main():
    # Load extended dataset
    dataset_path = Path("research-results/v1.0/datasets/exp_extended_v1.json")
    dataset = load_dataset(dataset_path)
    graphs = dataset.get("graphs", [])
    
    print(f"Loaded {len(graphs)} graphs from extended dataset")
    
    # Create evaluator with default (full CCPF) configuration
    evaluator = RestrictedDeterministicConstraintEvaluator(
        no_lifecycle=False,
        no_clear=False,
        no_reset=False,
        no_generation=False,
    )
    
    # Evaluate all graphs
    results = []
    for i, graph in enumerate(graphs):
        if i % 20 == 0:
            print(f"  Processing graph {i+1}/{len(graphs)}...")
        result = evaluate_graph(graph, evaluator)
        results.append(result)
    
    # Count distribution
    from collections import Counter
    counts = Counter(r['ground_truth'] for r in results)
    print(f"\nGround truth distribution: {dict(counts)}")
    
    # Save ground truth
    output = {
        "version": "1.0",
        "oracle_version": "CCPF_Evaluator_v1",
        "seed": "0xCCPF2026",
        "dataset_path": str(dataset_path),
        "dataset_version": dataset.get("version", "1.0"),
        "dataset_sha256": dataset.get("sha256", ""),
        "results": results
    }
    
    output_path = Path("research-results/v1.0/ground_truth/exp_extended_v1_ground_truth_v1.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f"\nSaved ground truth to: {output_path}")
    
    # Show sample
    print("\nSample results:")
    for r in results[:10]:
        print(f"  {r['graph_id']}: {r['ground_truth']}")


if __name__ == "__main__":
    main()