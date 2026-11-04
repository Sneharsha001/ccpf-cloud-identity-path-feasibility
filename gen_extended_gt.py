import json
import sys
from pathlib import Path
sys.path.insert(0, 'scripts')
from z3_oracle_v2 import generate_ground_truth

# Generate ground truth for extended dataset
result = generate_ground_truth(
    Path('research-results/v1.0/datasets/exp_extended_v1.json'),
    Path('research-results/v1.0/ground_truth/exp_extended_v1_ground_truth_v1.json')
)

print(f'Generated {len(result["results"])} ground truth results')
for r in result['results'][:10]:
    print(f'  {r}')

# Count by status
from collections import Counter
counts = Counter(r['ground_truth'] for r in result['results'])
print(f'\nDistribution: {dict(counts)}')