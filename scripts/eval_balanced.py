#!/usr/bin/env python3
"""
Evaluate CCPF on the balanced benchmark.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from research.ccpf.rdce import (
    RestrictedDeterministicConstraintEvaluator,
    load_sidecar_context,
    PathEvaluationInput,
    PathEvaluationResult,
)

def load_benchmark(benchmark_path):
    with open(benchmark_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_ground_truth(gt_path):
    with open(gt_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def evaluate_scenario(evaluator, scenario):
    """Evaluate a single scenario and return the result."""
    graph = scenario['graph']
    
    # Convert graph to PathEvaluationInput
    hops = []
    for spec in graph.get('context_specifications', []):
        hop = spec.get('hop', 1)
        edge_type = spec.get('edge_type', 'unknown')
        src_node_id = spec.get('src_node_id', 'src')
        dst_node_id = spec.get('dst_node_id', 'dst')
        
        required = []
        for rc in spec.get('required_context', []):
            from research.ccpf.rdce import ContextPredicate, ContextScope
            scope_str = rc.get('scope', 'unknown').lower()
            try:
                scope_enum = ContextScope(scope_str)
            except ValueError:
                scope_enum = ContextScope.UNKNOWN
            required.append(ContextPredicate(
                key=rc.get('key', ''),
                operator=rc.get('operator', ''),
                values=rc.get('values', []),
                scope=scope_enum,
                description=rc.get('description')
            ))
        
        produced = []
        for pc in spec.get('produced_context', []):
            from research.ccpf.rdce import ProducedStateModification, ContextScope
            scope_str = pc.get('scope', 'unknown').lower()
            try:
                scope_enum = ContextScope(scope_str)
            except ValueError:
                scope_enum = ContextScope.UNKNOWN
            produced.append(ProducedStateModification(
                key=pc.get('key', ''),
                operation=pc.get('operation', 'SET'),
                value=pc.get('value', ''),
                scope=scope_enum,
                attributes={k: v for k, v in pc.items() if k not in ('key', 'operation', 'value', 'scope')},
                description=pc.get('description')
            ))
        
        hops.append({
            'hop': hop,
            'edge_type': edge_type,
            'src_node_id': src_node_id,
            'dst_node_id': dst_node_id,
            'required_context': required,
            'produced_context': produced
        })
    
    transitions = []
    for tc in graph.get('transitions', []):
        from research.ccpf.rdce import TransitionRelation
        transitions.append(TransitionRelation(
            from_hop=tc.get('from_hop', 1),
            to_hop=tc.get('to_hop', 2),
            variable=tc.get('variable', ''),
            relation_type=tc.get('relation_type', 'EQUAL'),
            formula=tc.get('formula', ''),
            rationale=tc.get('rationale')
        ))
    
    scenario_assumptions = {}
    for cv in graph.get('context_variables', []):
        if cv.get('persistence_model') == 'persistent_under_static_origin_assumption':
            scenario_assumptions['static_origin_assumption'] = True
    
    input_data = {
        'path_id': graph.get('graph_id', 'unknown'),
        'hops': hops,
        'transition_constraints': transitions,
        'scenario_assumptions': scenario_assumptions,
        'caller_config_inputs': {}
    }
    
    # Load as PathEvaluationInput
    from research.ccpf.rdce import load_sidecar_context
    import json as json_module
    
    # Create a temporary sidecar file
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.context.json', delete=False) as f:
        temp_path = f.name
        json_module.dump({
            'fixture_id': graph.get('graph_id', 'unknown'),
            'edge_context_specifications': graph.get('context_specifications', []),
            'transition_constraints': graph.get('transitions', []),
            'context_variables': graph.get('context_variables', []),
            'path_under_evaluation': [{'hop': h['hop'], 'edge_type': h['edge_type'], 'src': {'provider_id': h['src_node_id']}, 'dst': {'provider_id': h['dst_node_id']}} for h in graph.get('context_specifications', [])]
        }, f)
    
    try:
        eval_input = load_sidecar_context(temp_path)
        result = evaluator.evaluate(eval_input)
        return result
    finally:
        import os
        os.unlink(temp_path)

def run_evaluation(config_name, evaluator, scenarios):
    """Run evaluation on all scenarios."""
    results = []
    for scenario in scenarios:
        try:
            # Create evaluator input from scenario graph
            graph = scenario['graph']
            
            # Build hops
            from research.ccpf.rdce import ContextPredicate, ContextScope, ProducedStateModification, TransitionRelation
            
            hops = []
            for spec in scenario['graph'].get('context_specifications', []):
                hop_num = spec.get('hop', 1)
                edge_type = spec.get('edge_type', 'unknown')
                src_node_id = spec.get('src_node_id', 'src')
                dst_node_id = spec.get('dst_node_id', 'dst')
                
                required = []
                for rc in spec.get('required_context', []):
                    scope_str = rc.get('scope', 'unknown').lower()
                    try:
                        scope_enum = ContextScope(scope_str)
                    except ValueError:
                        scope_enum = ContextScope.UNKNOWN
                    required.append(ContextPredicate(
                        key=rc.get('key', ''),
                        operator=rc.get('operator', ''),
                        values=rc.get('values', []),
                        scope=scope_enum,
                        description=rc.get('description')
                    ))
                
                produced = []
                for pc in spec.get('produced_context', []):
                    scope_str = pc.get('scope', 'unknown').lower()
                    try:
                        scope_enum = ContextScope(scope_str)
                    except ValueError:
                        scope_enum = ContextScope.UNKNOWN
                    produced.append(ProducedStateModification(
                        key=pc.get('key', ''),
                        operation=pc.get('operation', 'SET'),
                        value=pc.get('value', ''),
                        scope=scope_enum,
                        attributes={k: v for k, v in pc.items() if k not in ('key', 'operation', 'value', 'scope')},
                        description=pc.get('description')
                    ))
                
                hops.append({
                    'hop': spec.get('hop', 1),
                    'edge_type': spec.get('edge_type', 'unknown'),
                    'src_node_id': spec.get('src_node_id', 'src'),
                    'dst_node_id': spec.get('dst_node_id', 'dst'),
                    'required_context': required,
                    'produced_context': produced
                })
            
            transitions = []
            for tc in scenario['graph'].get('transitions', []):
                transitions.append(TransitionRelation(
                    from_hop=tc.get('from_hop', 1),
                    to_hop=tc.get('to_hop', 2),
                    variable=tc.get('variable', ''),
                    relation_type=tc.get('relation_type', tc.get('relation', 'EQUAL')),
                    formula=tc.get('formula', ''),
                    rationale=tc.get('rationale')
                ))
            
            scenario_assumptions = {}
            for cv in scenario['graph'].get('context_variables', []):
                if cv.get('persistence_model') == 'persistent_under_static_origin_assumption':
                    scenario_assumptions['static_origin_assumption'] = True
            
            input_data = {
                'path_id': scenario['graph_id'],
                'hops': hops,
                'transition_constraints': transitions,
                'scenario_assumptions': scenario_assumptions,
                'caller_config_inputs': {}
            }
            
            # Convert to PathEvaluationInput
            from research.ccpf.rdce import HopContextSpec, HopCallerInputs, CallerConfigInput, ConfigInputStatus
            
            hop_specs = []
            for h in hops:
                hop_specs.append(HopContextSpec(
                    hop=h['hop'],
                    edge_type=h['edge_type'],
                    src_node_id=h['src_node_id'],
                    dst_node_id=h['dst_node_id'],
                    required_context=h['required_context'],
                    produced_context=h['produced_context']
                ))
            
            trans_relations = []
            for t in transitions:
                trans_relations.append(TransitionRelation(
                    from_hop=t.from_hop,
                    to_hop=t.to_hop,
                    variable=t.variable,
                    relation_type=t.relation_type,
                    formula=t.formula,
                    rationale=t.rationale
                ))
            
            caller_inputs = {}
            for h in hops:
                if h.get('caller_config_inputs'):
                    caller_inputs[h['hop']] = HopCallerInputs(
                        hop=h['hop'],
                        inputs={k: CallerConfigInput(key=k, status=ConfigInputStatus(v['status']), value=v.get('value'), validation_error=v.get('validation_error')) 
                               for k, v in h['caller_config_inputs'].items()}
                    )
            
            eval_input = PathEvaluationInput(
                path_id=scenario['graph_id'],
                hops=hop_specs,
                transition_constraints=trans_relations,
                scenario_assumptions=scenario_assumptions,
                caller_config_inputs=caller_inputs
            )
            
            result = evaluator.evaluate(eval_input)
            
            results.append({
                'graph_id': scenario['graph_id'],
                'expected': scenario['expected_status'],
                'predicted': result.status.value,
                'witness': result.witness,
                'contradiction_rationale': result.contradiction_rationale,
                'unknown_rationale': result.unknown_rationale,
                'correct': result.status.value == scenario['expected_status']
            })
        except Exception as e:
            results.append({
                'graph_id': scenario['graph_id'],
                'expected': scenario['expected_status'],
                'predicted': 'ERROR',
                'error': str(e),
                'correct': False
            })
    
    return results

def compute_metrics(results):
    """Compute per-class and overall metrics."""
    from collections import Counter
    
    # Overall
    total = len(results)
    correct = sum(1 for r in results if r['correct'])
    accuracy = correct / total if total > 0 else 0
    
    # Per-class
    classes = ['SAT', 'UNSAT', 'UNKNOWN']
    metrics = {}
    
    for cls in classes:
        cls_results = [r for r in results if r['expected'] == cls]
        if not cls_results:
            metrics[cls] = {'precision': 0, 'recall': 0, 'f1': 0, 'support': 0}
            continue
        
        tp = sum(1 for r in cls_results if r['predicted'] == cls)
        fp = sum(1 for r in results if r['predicted'] == cls and r['expected'] != cls)
        fn = sum(1 for r in cls_results if r['predicted'] != cls)
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        
        metrics[cls] = {
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'support': len(cls_results),
            'tp': tp, 'fp': fp, 'fn': fn
        }
    
    # Confusion matrix
    classes_order = ['SAT', 'UNSAT', 'UNKNOWN']
    confusion = {pred: {true: 0 for true in classes_order} for pred in classes_order}
    for r in results:
        if r['predicted'] in confusion and r['expected'] in confusion[r['predicted']]:
            confusion[r['predicted']][r['expected']] += 1
    
    # Macro and weighted F1
    macro_f1 = sum(metrics[cls]['f1'] for cls in classes) / len(classes)
    total_support = sum(metrics[cls]['support'] for cls in classes)
    weighted_f1 = sum(metrics[cls]['f1'] * metrics[cls]['support'] for cls in classes) / total_support if total_support > 0 else 0
    
    # False SAT rate (predicted SAT but expected not SAT)
    false_sat = sum(1 for r in results if r['predicted'] == 'SAT' and r['expected'] != 'SAT')
    false_sat_rate = false_sat / sum(1 for r in results if r['predicted'] == 'SAT') if sum(1 for r in results if r['predicted'] == 'SAT') > 0 else 0
    
    # False UNSAT rate
    false_unsat = sum(1 for r in results if r['predicted'] == 'UNSAT' and r['expected'] != 'UNSAT')
    false_unsat_rate = false_unsat / sum(1 for r in results if r['predicted'] == 'UNSAT') if sum(1 for r in results if r['predicted'] == 'UNSAT') > 0 else 0
    
    # UNKNOWN rate
    unknown_rate = sum(1 for r in results if r['predicted'] == 'UNKNOWN') / len(results)
    
    return {
        'accuracy': accuracy,
        'per_class': metrics,
        'confusion_matrix': confusion,
        'macro_f1': macro_f1,
        'weighted_f1': weighted_f1,
        'false_sat_rate': false_sat_rate,
        'false_unsat_rate': false_unsat_rate,
        'unknown_rate': unknown_rate,
        'total': total,
        'correct': correct
    }

def main():
    # Load balanced benchmark
    benchmark_path = Path("benchmarks/ccpf_balanced_v2/balanced_benchmark_v1.json")
    gt_path = Path("benchmarks/ccpf_balanced_v2/ground_truth_v1.json")
    
    benchmark = load_benchmark(benchmark_path)
    ground_truth = load_ground_truth(gt_path)
    
    # Create scenarios with ground truth
    scenarios = []
    for graph in benchmark['graphs']:
        gt = next((r for r in ground_truth['results'] if r['graph_id'] == graph['graph_id']), None)
        if gt:
            scenarios.append({
                'graph': graph,
                'graph_id': graph['graph_id'],
                'expected_status': gt['expected_status'],
                'expected_rationale': gt['rationale'],
                'expected_witness': gt['witness'],
                'expected_contradiction': gt['contradiction_rationale'],
                'expected_unknown': gt['unknown_rationale']
            })
    
    print(f"Loaded {len(scenarios)} scenarios")
    
    # Create evaluator
    evaluator = RestrictedDeterministicConstraintEvaluator()
    
    # Run evaluation
    print("Running evaluation...")
    results = run_evaluation("baseline", evaluator, scenarios)
    
    # Compute metrics
    metrics = compute_metrics(results)
    
    # Print results
    print(f"\n=== Overall Results ===")
    print(f"Total: {metrics['total']}")
    print(f"Correct: {metrics['correct']}")
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Macro-F1: {metrics['macro_f1']:.4f}")
    print(f"Weighted-F1: {metrics['weighted_f1']:.4f}")
    print(f"False SAT Rate: {metrics['false_sat_rate']:.4f}")
    print(f"False UNSAT Rate: {metrics['false_unsat_rate']:.4f}")
    print(f"UNKNOWN Rate: {metrics['unknown_rate']:.4f}")
    
    print(f"\n=== Per-Class Metrics ===")
    for cls in ['SAT', 'UNSAT', 'UNKNOWN']:
        m = metrics['per_class'][cls]
        print(f"{cls}: Precision={m['precision']:.4f}, Recall={m['recall']:.4f}, F1={m['f1']:.4f}, Support={m['support']}")
    
    print(f"\n=== Confusion Matrix ===")
    print(f"Predicted \\ Expected | SAT | UNSAT | UNKNOWN")
    for pred in ['SAT', 'UNSAT', 'UNKNOWN']:
        row = metrics['confusion_matrix'][pred]
        print(f"{pred:15} | {row['SAT']:3} | {row['UNSAT']:5} | {row['UNKNOWN']:7}")
    
    # Save results
    output = {
        'metrics': metrics,
        'results': results
    }
    
    output_dir = Path("results/balanced_eval")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / "eval_results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print(f"\nResults saved to results/balanced_eval/eval_results.json")

if __name__ == "__main__":
    main()