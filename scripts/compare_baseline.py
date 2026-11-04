#!/usr/bin/env python3
"""
Phase 5.3: CCPF vs ARF-RT Baseline Comparison

Compares CCPF evaluator against the genuine ARF-RT temporal baseline.
"""

import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

# Import CCPF evaluator
from research.ccpf.rdce import (
    RestrictedDeterministicConstraintEvaluator,
    PathEvaluationInput,
    FeasibilityStatus,
)
from scripts.run_experiments import graph_to_eval_input, load_datasets

# Import ARF-RT baseline evaluator
sys.path.insert(0, r"C:\SNEHARSHA\ANTIGRAVITY\ARF-RT-TEMPORAL")
from arf_rt.temporal.evaluator import TemporalEvaluator
from arf_rt.temporal.config import TemporalConfig
from arf_rt.temporal.hints import TemporalHint
from arf_rt.temporal.verdict import VerdictKind
from datetime import datetime, timezone


def load_benchmark() -> List[Dict]:
    """Load all benchmark graphs."""
    datasets = load_datasets()
    all_graphs = []
    for tier, graphs in datasets.items():
        for g in graphs:
            g['_tier'] = tier
        all_graphs.extend(graphs)
    return all_graphs


def evaluate_ccpf(graph: Dict) -> Dict:
    """Evaluate graph with CCPF evaluator."""
    eval_input = graph_to_eval_input(graph)
    evaluator = RestrictedDeterministicConstraintEvaluator()
    
    start = time.perf_counter()
    result = evaluator.evaluate(eval_input)
    elapsed_ms = (time.perf_counter() - start) * 1000
    
    return {
        "graph_id": graph.get("graph_id", "unknown"),
        "tier": graph.get("_tier", "unknown"),
        "system": "CCPF",
        "feasibility": result.status.value,
        "witness": result.witness,
        "contradiction_rationale": result.contradiction_rationale,
        "unknown_rationale": result.unknown_rationale,
        "evaluated_hops": result.evaluated_hops,
        "solver_duration_ms": result.solver_duration_ms,
        "wall_time_ms": elapsed_ms,
        "diagnostic_metadata": {k: (list(v) if isinstance(v, set) else v) 
                                for k, v in result.diagnostic_metadata.items()},
    }


def evaluate_arf_rt(graph: Dict) -> Dict:
    """Evaluate graph with ARF-RT temporal baseline."""
    # Convert CCPF graph to ARF-RT temporal hints format
    # The ARF-RT evaluator expects temporal hints with timestamps, credentials, etc.
    # Since our benchmark doesn't have temporal data, we create minimal hints
    
    path_hops = graph.get("paths", [])
    edge_ids = [f"{h.get('src', {}).get('provider_id', 's')}-{h.get('dst', {}).get('provider_id', 'd')}" 
                for h in path_hops]
    
    # Create minimal temporal hints (no timestamp data → UNKNOWN for temporal constraints)
    hints = {}
    for i, edge_id in enumerate(edge_ids):
        hints[edge_id] = TemporalHint(
            edge_id=edge_id,
            earliest_observed=None,
            latest_observed=None,
            credential_expiry=None,
            credential_issued=None,
        )
    
    config = TemporalConfig()
    eval = TemporalEvaluator(config=config, reference_time=datetime.now(timezone.utc))
    
    start = time.perf_counter()
    verdict = eval.evaluate(edge_ids, hints)
    elapsed_ms = (time.perf_counter() - start) * 1000
    
    # Map ARF-RT verdict to feasibility
    if verdict.kind == VerdictKind.FEASIBLE:
        feasibility = "SAT"
    elif verdict.kind == VerdictKind.INFEASIBLE:
        feasibility = "UNSAT"
    else:
        feasibility = "UNKNOWN"
    
    return {
        "graph_id": graph.get("graph_id", "unknown"),
        "tier": graph.get("_tier", "unknown"),
        "system": "ARF-RT",
        "feasibility": feasibility,
        "verdict_kind": verdict.kind.name,
        "violated_constraint": verdict.violated_constraint if hasattr(verdict, 'violated_constraint') else None,
        "missing_data_constraints": list(verdict.missing_data_constraints) if hasattr(verdict, 'missing_data_constraints') and verdict.missing_data_constraints else [],
        "wall_time_ms": elapsed_ms,
    }


def compare_systems(results_ccpf: List[Dict], results_arf_rt: List[Dict]) -> Dict:
    """Compare CCPF and ARF-RT results."""
    ccpf_by_id = {r["graph_id"]: r for r in results_ccpf}
    arf_rt_by_id = {r["graph_id"]: r for r in results_arf_rt}
    
    comparison = {
        "total_graphs": 0,
        "agreement": {"SAT": 0, "UNSAT": 0, "UNKNOWN": 0},
        "disagreement": [],
        "ccpf_only_sat": 0,
        "arf_rt_only_sat": 0,
        "ccpf_only_unsat": 0,
        "arf_rt_only_unsat": 0,
        "runtime_comparison": {"ccpf_faster": 0, "arf_rt_faster": 0, "avg_ccpf_ms": 0, "avg_arf_rt_ms": 0},
    }
    
    ccpf_times = []
    arf_rt_times = []
    
    for gid in ccpf_by_id:
        if gid not in arf_rt_by_id:
            continue
        comparison["total_graphs"] += 1
        
        ccpf_feas = ccpf_by_id[gid]["feasibility"]
        arf_rt_feas = arf_rt_by_id[gid]["feasibility"]
        
        if ccpf_feas == arf_rt_feas:
            comparison["agreement"][ccpf_feas] += 1
        else:
            comparison["disagreement"].append({
                "graph_id": gid,
                "ccpf": ccpf_feas,
                "arf_rt": arf_rt_feas,
            })
            if ccpf_feas == "SAT":
                comparison["ccpf_only_sat"] += 1
            elif ccpf_feas == "UNSAT":
                comparison["ccpf_only_unsat"] += 1
            if arf_rt_feas == "SAT":
                comparison["arf_rt_only_sat"] += 1
            elif arf_rt_feas == "UNSAT":
                comparison["arf_rt_only_unsat"] += 1
        
        ccpf_times.append(ccpf_by_id[gid]["wall_time_ms"])
        arf_rt_times.append(arf_rt_by_id[gid]["wall_time_ms"])
    
    if ccpf_times:
        comparison["runtime_comparison"]["avg_ccpf_ms"] = sum(ccpf_times) / len(ccpf_times)
        comparison["runtime_comparison"]["avg_arf_rt_ms"] = sum(arf_rt_times) / len(arf_rt_times)
        comparison["runtime_comparison"]["ccpf_faster"] = sum(1 for c, a in zip(ccpf_times, arf_rt_times) if c < a)
        comparison["runtime_comparison"]["arf_rt_faster"] = sum(1 for c, a in zip(ccpf_times, arf_rt_times) if a < c)
    
    return comparison


def main():
    print("=" * 60)
    print("Phase 5.3: CCPF vs ARF-RT Baseline Comparison")
    print("=" * 60)
    
    # Load benchmark
    print("Loading benchmark...")
    graphs = load_benchmark()
    print(f"Loaded {len(graphs)} graphs")
    
    # Evaluate with CCPF
    print("\nEvaluating with CCPF...")
    results_ccpf = []
    for i, g in enumerate(graphs):
        if i % 50 == 0:
            print(f"  {i+1}/{len(graphs)}")
        results_ccpf.append(evaluate_ccpf(g))
    
    # Evaluate with ARF-RT
    print("\nEvaluating with ARF-RT baseline...")
    results_arf_rt = []
    for i, g in enumerate(graphs):
        if i % 50 == 0:
            print(f"  {i+1}/{len(graphs)}")
        results_arf_rt.append(evaluate_arf_rt(g))
    
    # Compare
    print("\nComparing results...")
    comparison = compare_systems(results_ccpf, results_arf_rt)
    
    # Save results
    output_dir = Path("results/phase53/baseline")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / "ccpf_results_v1.json", "w") as f:
        json.dump({"system": "CCPF", "results": results_ccpf}, f, indent=2)
    
    with open(output_dir / "arf_rt_results_v1.json", "w") as f:
        json.dump({"system": "ARF-RT", "results": results_arf_rt}, f, indent=2)
    
    with open(output_dir / "comparison_v1.json", "w") as f:
        json.dump(comparison, f, indent=2)
    
    # Print summary
    print(f"\n{'='*60}")
    print("COMPARISON SUMMARY")
    print(f"{'='*60}")
    print(f"Total graphs compared: {comparison['total_graphs']}")
    print(f"Agreement: SAT={comparison['agreement']['SAT']}, UNSAT={comparison['agreement']['UNSAT']}, UNKNOWN={comparison['agreement']['UNKNOWN']}")
    print(f"Disagreements: {len(comparison['disagreement'])}")
    print(f"  CCPF-only SAT: {comparison['ccpf_only_sat']}")
    print(f"  ARF-RT-only SAT: {comparison['arf_rt_only_sat']}")
    print(f"  CCPF-only UNSAT: {comparison['ccpf_only_unsat']}")
    print(f"  ARF-RT-only UNSAT: {comparison['arf_rt_only_unsat']}")
    print(f"\nRuntime:")
    print(f"  CCPF avg: {comparison['runtime_comparison']['avg_ccpf_ms']:.2f}ms")
    print(f"  ARF-RT avg: {comparison['runtime_comparison']['avg_arf_rt_ms']:.2f}ms")
    print(f"  CCPF faster: {comparison['runtime_comparison']['ccpf_faster']}")
    print(f"  ARF-RT faster: {comparison['runtime_comparison']['arf_rt_faster']}")
    
    if comparison["disagreement"]:
        print(f"\nDisagreement details (first 10):")
        for d in comparison["disagreement"][:10]:
            print(f"  {d['graph_id']}: CCPF={d['ccpf']}, ARF-RT={d['arf_rt']}")


if __name__ == "__main__":
    main()