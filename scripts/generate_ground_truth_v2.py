#!/usr/bin/env python3
"""
Ground Truth Generator using CCPF Evaluator as Reference Oracle.
"""

import json
from pathlib import Path
from typing import Dict, List, Any
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from research.ccpf.rdce import (
    RestrictedDeterministicConstraintEvaluator,
    ContextScope,
    ContextPredicate,
    HopContextSpec,
    PathEvaluationInput,
    ProducedStateModification,
    TransitionRelation,
    FeasibilityStatus,
)


def graph_to_evaluation_input(graph: Dict) -> PathEvaluationInput:
    fixture_id = graph.get("graph_id", "unknown")
    edge_specs_json = graph.get("context_specifications", [])
    trans_json = graph.get("transitions", [])
    context_vars_json = graph.get("context_variables", [])
    path_hops = graph.get("paths", [])

    scenario_assumptions: Dict[str, Any] = {}
    for cv in context_vars_json:
        if cv.get("persistence_model") == "persistent_under_static_origin_assumption":
            scenario_assumptions["static_origin_assumption"] = True

    hops = []
    for spec in edge_specs_json:
        hop_num = spec.get("hop", 1)
        matching_path_hop = next((h for h in path_hops if h.get("hop") == hop_num), {})
        edge_type = matching_path_hop.get("edge_type", "unknown")
        src_id = matching_path_hop.get("src", {}).get("provider_id", "src")
        dst_id = matching_path_hop.get("dst", {}).get("provider_id", "dst")

        required_preds = []
        for rc in spec.get("required_context", []):
            scope_str = rc.get("scope", "unknown").lower()
            try:
                scope_enum = ContextScope(scope_str)
            except ValueError:
                scope_enum = ContextScope.UNKNOWN

            required_preds.append(
                ContextPredicate(
                    key=rc.get("key", ""),
                    operator=rc.get("operator", ""),
                    values=rc.get("values", []),
                    scope=scope_enum,
                    description=rc.get("description"),
                )
            )

        produced_mods = []
        for pc in spec.get("produced_context", []):
            scope_str = pc.get("scope", "unknown").lower()
            try:
                scope_enum = ContextScope(scope_str)
            except ValueError:
                scope_enum = ContextScope.UNKNOWN
            produced_mods.append(
                ProducedStateModification(
                    key=pc.get("key", ""),
                    operation=pc.get("operation", "SET"),
                    value=pc.get("value", ""),
                    scope=scope_enum,
                    attributes={k: v for k, v in pc.items() if k not in ("key", "operation", "value", "scope")},
                    description=pc.get("description"),
                )
            )

        hops.append(
            HopContextSpec(
                hop=hop_num,
                edge_type=edge_type,
                src_node_id=src_id,
                dst_node_id=dst_id,
                required_context=required_preds,
                produced_context=produced_mods,
            )
        )

    transitions = []
    for tc in trans_json:
        transitions.append(
            TransitionRelation(
                from_hop=tc.get("from_hop", 1),
                to_hop=tc.get("to_hop", 2),
                variable=tc.get("variable", ""),
                relation_type=tc.get("relation", "EQUAL"),
                formula=tc.get("formula", ""),
                rationale=tc.get("rationale"),
            )
        )

    return PathEvaluationInput(
        path_id=fixture_id,
        hops=hops,
        transition_constraints=transitions,
        scenario_assumptions=scenario_assumptions,
    )


def evaluate_with_ccpf(graph_data: Dict) -> Dict[str, Any]:
    evaluator = RestrictedDeterministicConstraintEvaluator()
    results = []

    for graph in graph_data.get("graphs", []):
        eval_input = graph_to_evaluation_input(graph)
        result = RestrictedDeterministicConstraintEvaluator().evaluate(eval_input)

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
            "diagnostic_metadata": {k: (list(v) if isinstance(v, set) else v) for k, v in result.diagnostic_metadata.items()}
        })

    return {
        "version": "1.0",
        "oracle_version": "ccpf-evaluator-v1.0",
        "seed": "0xCCPF2026",
        "results": results
    }


def generate_ground_truth(dataset_path: str, output_path: str):
    with open(dataset_path, 'r', encoding='utf-8') as f:
        dataset = json.load(f)

    result = evaluate_with_ccpf(dataset)

    result["dataset_path"] = str(dataset_path)
    result["dataset_version"] = dataset.get("version", "1.0")
    result["dataset_sha256"] = dataset.get("sha256", "")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Generated ground truth: {output_path}")
    return result


def generate_all_ground_truths():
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
        output_path = Path("research-results/v1.0/ground_truth") / dataset_name.replace(".json", "_ground_truth_v1.json")

        print(f"Generating ground truth for {dataset_name}...")
        try:
            result = generate_ground_truth(str(dataset_path), str(output_path))
            print(f"  -> {len(result.get('results', []))} results generated")
        except Exception as e:
            print(f"  ERROR: {e}")


if __name__ == "__main__":
    from pathlib import Path
    generate_all_ground_truths()