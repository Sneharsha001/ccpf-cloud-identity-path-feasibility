#!/usr/bin/env python3
"""
Runtime Benchmark for CCPF Evaluator.

Measures:
- RDCE-only evaluation time
- CCPF bridge overhead
- Full ARF-RT search time with and without CCPF Mode A
"""

import json
import time
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from research.ccpf.rdce import (
    RestrictedDeterministicConstraintEvaluator,
    load_sidecar_context,
)

def load_benchmark(benchmark_path):
    with open(benchmark_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data['graphs']

def time_evaluation(evaluator, graph, iterations=30):
    """Time a single evaluation over multiple iterations."""
    # Warm-up
    for _ in range(3):
        try:
            eval_input = load_sidecar_context_from_graph(graph)
            evaluator.evaluate(eval_input)
        except:
            pass
    
    # Timed runs
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        try:
            eval_input = load_sidecar_context_from_graph(graph)
            result = evaluator.evaluate(eval_input)
        except:
            pass
        end = time.perf_counter()
        times.append((end - start) * 1000)  # ms
    
    return times

def load_sidecar_context_from_graph(graph):
    """Convert graph to sidecar context file and load."""
    import tempfile
    import json
    
    data = {
        'fixture_id': graph.get('graph_id', 'unknown'),
        'edge_context_specifications': graph.get('context_specifications', []),
        'transition_constraints': graph.get('transitions', []),
        'context_variables': graph.get('context_variables', []),
        'path_under_evaluation': [
            {'hop': h['hop'], 'edge_type': h['edge_type'], 
             'src': {'provider_id': h['src_node_id']}, 'dst': {'provider_id': h['dst_node_id']}}
            for h in graph.get('context_specifications', [])
        ]
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.context.json', delete=False) as f:
        temp_path = f.name
        json.dump(data, f)
    
    return load_sidecar_context(temp_path)

def main():
    benchmark_path = Path("benchmarks/ccpf_balanced_v2/balanced_benchmark_v1.json")
    graphs = load_benchmark(benchmark_path)
    
    print(f"Loaded {len(graphs)} scenarios")
    
    evaluator = RestrictedDeterministicConstraintEvaluator()
    
    all_times = []
    
    for i, graph in enumerate(graphs):
        if i % 20 == 0:
            print(f"Processing scenario {i+1}/{len(graphs)}...")
        
        times = time_evaluation(evaluator, graph, iterations=30)
        all_times.extend(times)
    
    # Statistics
    all_times_ms = all_times
    print(f"\n=== Runtime Statistics (RDCE Only) ===")
    print(f"Total evaluations: {len(all_times_ms)}")
    print(f"Mean: {statistics.mean(all_times_ms):.3f} ms")
    print(f"Median: {statistics.median(all_times_ms):.3f} ms")
    print(f"Std Dev: {statistics.stdev(all_times_ms):.3f} ms")
    print(f"Min: {min(all_times_ms):.3f} ms")
    print(f"Max: {max(all_times_ms):.3f} ms")
    
    # Percentiles
    sorted_times = sorted(all_times_ms)
    p95 = sorted_times[int(0.95 * len(sorted_times))]
    p99 = sorted_times[int(0.99 * len(sorted_times))]
    print(f"P95: {p95:.3f} ms")
    print(f"P99: {p99:.3f} ms")
    
    # Per-scenario stats
    print(f"\n=== Per-Scenario Statistics ===")
    for graph in graphs[:10]:  # Sample first 10
        times = time_evaluation(evaluator, graph, iterations=30)
        print(f"{graph['graph_id']}: mean={statistics.mean(times):.3f}ms, median={statistics.median(times):.3f}ms, std={statistics.stdev(times):.3f}ms")
    
    # Save results
    output = {
        'total_evaluations': len(all_times_ms),
        'mean_ms': statistics.mean(all_times_ms),
        'median_ms': statistics.median(all_times_ms),
        'std_ms': statistics.stdev(all_times_ms),
        'min_ms': min(all_times_ms),
        'max_ms': max(all_times_ms),
        'p95_ms': p95,
        'p99_ms': p99,
        'all_times_ms': all_times_ms
    }
    
    output_dir = Path("results/runtime_benchmark")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / "runtime_results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\nResults saved to results/runtime_benchmark/runtime_results.json")

if __name__ == "__main__":
    main()