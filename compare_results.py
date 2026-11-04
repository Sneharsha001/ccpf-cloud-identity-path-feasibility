import json

configs = ['baseline', 'ccpf_passive', 'no_lifecycle', 'no_clear', 'no_reset', 'no_generation']
results = {}

for config in ['baseline', 'ccpf_passive', 'no_lifecycle', 'no_clear', 'no_reset', 'no_generation']:
    with open(f'research-results/v1.0/results/{config}_v1.json', 'r') as f:
        data = json.load(f)
        for r in data['results']:
            gid = r['graph_id']
            if gid not in results:
                results[gid] = {}
            results[gid][config] = r.get('predicted', 'ERROR')

# Check for differences
differences = 0
for gid, preds in results.items():
    preds_set = set(preds.values())
    if len(preds_set) > 1:
        differences += 1
        print(f'DIFFERENCE for {gid}: {preds}')

print(f'Total differences: {differences}')

# Also check for specific graph differences
print('\nSample predictions for exp_small_001:')
for config in ['baseline', 'ccpf_passive', 'no_lifecycle', 'no_clear', 'no_reset', 'no_generation']:
    print(f'  {config}: {results["exp_small_001"].get(config, "MISSING")}')

print('\nSample predictions for exp_small_013 (the UNSAT one):')
for config in ['baseline', 'ccpf_passive', 'no_lifecycle', 'no_clear', 'no_reset', 'no_generation']:
    print(f'  {config}: {results["exp_small_013"].get(config, "MISSING")}')

print('\nSample predictions for exp_small_002:')
for config in ['baseline', 'ccpf_passive', 'no_lifecycle', 'no_clear', 'no_reset', 'no_generation']:
    print(f'  {config}: {results["exp_small_002"].get(config, "MISSING")}')

print('\nSample predictions for exp_small_013 (the UNSAT one):')
for config in ['baseline', 'ccpf_passive', 'no_lifecycle', 'no_clear', 'no_reset', 'no_generation']:
    print(f'  {config}: {results["exp_small_013"].get(config, "MISSING")}')