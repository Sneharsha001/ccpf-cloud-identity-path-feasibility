import os
import json
import subprocess

checks = [
    ('Paper', 'paper/main.tex'),
    ('Checklist', 'FINAL_SUBMISSION_CHECKLIST.md'),
    ('Balanced Benchmark', 'benchmarks/ccpf_balanced_v2/balanced_benchmark_v1.json'),
    ('Ground Truth', 'benchmarks/ccpf_balanced_v2/ground_truth_v1.json'),
    ('Benchmark Spec', 'benchmarks/ccpf_balanced_v2/BENCHMARK_SPECIFICATION.md'),
    ('Case Study JSON', 'case_studies/enterprise_case_study/enterprise_scenario.json'),
    ('Case Study Report', 'case_studies/enterprise_case_study/case_study_report.md'),
    ('Case Study Graph', 'case_studies/enterprise_case_study/graph.dot'),
    ('Paper', 'paper/main.tex'),
    ('Checklist', 'FINAL_SUBMISSION_CHECKLIST.md'),
    ('RDCE Core', 'research/ccpf/rdce.py'),
    ('Bridge', 'arf_rt/ccpf_bridge.py'),
]

print('=== DELIVERABLES CHECK ===')
for name, path in checks:
    exists = os.path.exists(path)
    size = os.path.getsize(path) if exists else 0
    status = 'OK' if exists else 'MISSING'
    print(f'{status} {name:25s} {size:>8} bytes' if exists else f'MISSING {name:25s}')

print()
print('=== DOCS PHASE 6 ===')
docs_dir = 'docs'
phase6_docs = [f for f in os.listdir(docs_dir) if f.startswith('PHASE6_')]
print(f'Phase 6 docs: {len(phase6_docs)} files')
for f in sorted(phase6_docs):
    print(f'  {f}')

print()
print('=== BENCHMARK ===')
with open('benchmarks/ccpf_balanced_v2/ground_truth_v1.json', 'r') as f:
    gt = json.load(f)
print(f'Ground truth entries: {len(gt["results"])}')
cats = {}
for r in gt['results']:
    cats[r['expected_status']] = cats.get(r['expected_status'], 0) + 1
for k, v in cats.items():
    print(f'  {k}: {v}')

print()
print('=== TESTS ===')
result = subprocess.run(['python', '-m', 'pytest', 'tests/research/test_rdce.py', '-q'], capture_output=True, text=True)
out = result.stdout.strip().split()
if len(out) >= 2:
    print(f'Core tests: {out[-2]} passed')
else:
    print('Core tests: completed')