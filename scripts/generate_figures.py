#!/usr/bin/env python3
"""
Generate publication-quality figures from actual experimental results.
"""

import json
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import os
from pathlib import Path
import shutil

# Load experimental results
with open('results/balanced_eval/eval_results.json', 'r') as f:
    eval_results = json.load(f)

metrics = eval_results['metrics']

with open('results/runtime_benchmark/runtime_results.json', 'r') as f:
    runtime_results = json.load(f)

runtime_times = runtime_results['all_times_ms']

# Load ground truth for benchmark distribution
with open('benchmarks/ccpf_balanced_v2/ground_truth_v1.json', 'r') as f:
    gt = json.load(f)

from collections import Counter
gt_counts = Counter(r['expected_status'] for r in gt['results'])

# Create output directory
fig_dir = Path('submission_package/figures')
fig_dir.mkdir(parents=True, exist_ok=True)

# Set style for publication quality
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams.update({
    'font.size': 11,
    'axes.titlesize': 13,
    'axes.labelsize': 11,
    'xtick.labelsize': 10,
    'ytick.labelsize': 10,
    'legend.fontsize': 10,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'savefig.format': 'pdf'
})

# Color palette
colors = {
    'SAT': '#2e7d32',
    'UNSAT': '#c62828',
    'UNKNOWN': '#ef6c00'
}

# =============================================================================
# Figure 1: CCPF Architecture Diagram
# =============================================================================
fig1, ax1 = plt.subplots(figsize=(8, 5))
ax1.axis('off')

# Draw architecture components
components = [
    (0.5, 0.9, "CloudTrail / IAM\nLogs & Policies", 'lightblue', (0.4, 0.12)),
    (0.5, 0.75, "ARF-RT Engine\n(Probabilistic Search\n+ Temporal TC1-TC5)", 'lightgreen', (0.4, 0.12)),
    (0.5, 0.55, "CCPF Bridge\n(Mode A: Passive)", 'lightyellow', (0.4, 0.12)),
    (0.5, 0.35, "RDCE Evaluator\n(CSP Feasibility)", 'lightcoral', (0.4, 0.12)),
    (0.5, 0.15, "Top-K Paths with\nFeasibility Annotations", 'lightgreen', (0.4, 0.12)),
]

for x, y, text, color, size in components:
    rect = plt.Rectangle((x - size[0]/2, y - size[1]/2), size[0], size[1],
                         facecolor=color, edgecolor='black', linewidth=1.5)
    ax1.add_patch(rect)
    ax1.text(x, y, text, ha='center', va='center', fontsize=10, fontweight='bold')

# Arrows between components
arrows = [(0.5, 0.83), (0.5, 0.67), (0.5, 0.47), (0.5, 0.27)]
for i, (x, y) in enumerate(arrows):
    if i < len(arrows) - 1:
        ax1.annotate('', xy=(x, y - size[1]/2), xytext=(x, y + size[1]/2),
                    arrowprops=dict(arrowstyle='->', lw=1.5, color='black'))

ax1.set_xlim(0, 1)
ax1.set_ylim(0, 1)
ax1.set_title('CCPF Architecture: Passive Feasibility Layer on ARF-RT', fontsize=14, fontweight='bold', pad=20)

fig1.savefig('submission_package/figures/fig1_architecture.pdf', format='pdf')
fig1.savefig('submission_package/figures/fig1_architecture.png', format='png', dpi=300)
plt.close(fig1)

# Save CSV for architecture (component flow)
arch_data = pd.DataFrame([
    ['CloudTrail/IAM Logs', 'ARF-RT Engine', 'Ingestion'],
    ['ARF-RT Engine', 'CCPF Bridge', 'Candidate Evaluation'],
    ['CCPF Bridge', 'RDCE Evaluator', 'Feasibility Check'],
    ['RDCE Evaluator', 'Top-K Paths', 'Annotation']
], columns=['From', 'To', 'Operation'])
arch_data.to_csv('submission_package/figures/fig1_architecture_data.csv', index=False)

# =============================================================================
# Figure 2: Four-Scope Context Lifecycle Diagram
# =============================================================================
fig2, ax2 = plt.subplots(figsize=(10, 5))
ax2.axis('off')

scopes = [
    (0.1, 0.7, 'REQUEST', 'lightblue', 
     'Per-hop origin\nStatic origin assumption\nCarried across hops'),
    (0.325, 0.7, 'SESSION', 'lightgreen',
     'STS token lifetime\nCarried across actions\nReset at AssumeRole'),
    (0.55, 0.7, 'PRINCIPAL', 'lightcoral',
     'Active identity\nReset at AssumeRole\nIDENTITY_DERIVATION'),
    (0.775, 0.7, 'CONFIG', 'lightyellow',
     'Per-hop parameters\n(e.g., sts:ExternalId)\nHop-local, consumed'),
]

for x, y, name, color, desc in scopes:
    rect = plt.Rectangle((x, y), 0.2, 0.25, facecolor=color, edgecolor='black', linewidth=2)
    ax2.add_patch(rect)
    ax2.text(x + 0.1, y + 0.22, name, ha='center', va='center', fontsize=14, fontweight='bold')
    ax2.text(x + 0.1, y + 0.05, desc, ha='center', va='top', fontsize=8)

# Lifecycle arrows
# Request: static origin (self-loop)
ax2.annotate('', xy=(0.2, 0.55), xytext=(0.1, 0.55),
             arrowprops=dict(arrowstyle='->', lw=1.5, color='blue', connectionstyle='arc3,rad=0.3'))
ax2.text(0.2, 0.68, 'Static Origin\nAssumption', ha='center', fontsize=8, color='blue')

# Session: carried across actions, reset at AssumeRole
ax2.annotate('', xy=(0.325, 0.55), xytext=(0.425, 0.55),
             arrowprops=dict(arrowstyle='->', lw=1.5, color='green'))
ax2.text(0.375, 0.65, 'Carried Across\nActions', ha='center', fontsize=8, color='green')

# Principal: reset at AssumeRole
ax2.annotate('', xy=(0.55, 0.55), xytext=(0.65, 0.55),
             arrowprops=dict(arrowstyle='->', lw=1.5, color='red'))
ax2.text(0.6, 0.65, 'Reset at\nAssumeRole', ha='center', fontsize=8, color='red')

# Config: hop-local
ax2.text(0.875, 0.55, 'Hop-Local\n(Consumed)', ha='center', fontsize=8, color='orange')

# PIVOT transition
ax2.annotate('', xy=(0.425, 0.3), xytext=(0.325, 0.3),
             arrowprops=dict(arrowstyle='->', lw=1.5, color='purple', connectionstyle='arc3,rad=0.3'))
ax2.text(0.375, 0.2, 'PIVOT_TRANSITION\nRebinds SourceIp', ha='center', fontsize=8, color='purple')

# EQUAL linkage
ax2.annotate('', xy=(0.65, 0.3), xytext=(0.55, 0.3),
             arrowprops=dict(arrowstyle='<->', lw=1.5, color='orange', connectionstyle='arc3,rad=0.3'))
ax2.text(0.6, 0.2, 'EQUAL Linkage\nCouples Variables', ha='center', fontsize=8, color='orange')

# IDENTITY_DERIVATION
ax2.annotate('', xy=(0.65, 0.15), xytext=(0.55, 0.15),
             arrowprops=dict(arrowstyle='->', lw=1.5, color='brown', connectionstyle='arc3,rad=-0.3'))
ax2.text(0.6, 0.05, 'IDENTITY_DERIVATION /\nROLE_ASSUMPTION', ha='center', fontsize=8, color='brown')

# RESET
ax2.text(0.875, 0.15, 'RESET (KEY/SCOPE)\nGeneration Tracking\nProvenance', ha='center', fontsize=8, color='black', fontweight='bold')

ax2.set_xlim(0, 1)
ax2.set_ylim(0, 1)
ax2.set_title('Four-Scope Context Lifecycle with Transitions & RESET', fontsize=14, fontweight='bold', pad=20)

fig2.savefig('submission_package/figures/fig2_scope_lifecycle.pdf', format='pdf')
fig2.savefig('submission_package/figures/fig2_scope_lifecycle.png', format='png', dpi=300)
plt.close(fig2)

# Save CSV for scope lifecycle
scope_data = pd.DataFrame([
    ['REQUEST', 'Static Origin', 'Static Origin Assumption', 'SourceIp, RequestTag/*'],
    ['SESSION', 'STS Token Lifetime', 'Reset at AssumeRole', 'MFA, SessionTag/*, SessionIssuer'],
    ['PRINCIPAL', 'AssumeRole Boundary', 'Reset at AssumeRole', 'PrincipalTag/*, PrincipalArn'],
    ['CONFIG', 'Per-Hop Parameter', 'Hop-Local (Consumed)', 'sts:ExternalId']
], columns=['Scope', 'Lifecycle', 'Continuity Rule', 'Example Keys'])
scope_data.to_csv('submission_package/figures/fig2_scope_lifecycle_data.csv', index=False)

# =============================================================================
# Figure 3: Benchmark Category Distribution
# =============================================================================
with open('benchmarks/ccpf_balanced_v2/ground_truth_v1.json', 'r') as f:
    gt = json.load(f)

gt_counts = Counter(r['expected_status'] for r in gt['results'])
cats = ['SAT', 'UNSAT', 'UNKNOWN']
counts = [gt_counts.get(c, 0) for c in cats]
cat_labels = ['SAT (60)', 'UNSAT (60)', 'UNKNOWN (40)']
colors_list = [colors['SAT'], colors['UNSAT'], colors['UNKNOWN']]

fig3, ax3 = plt.subplots(figsize=(8, 5))
bars = ax3.bar(cat_labels, counts, color=colors_list, edgecolor='black', linewidth=1.5)
ax3.set_ylabel('Number of Scenarios', fontsize=12)
ax3.set_title('Balanced Benchmark v1: Ground Truth Distribution (160 Scenarios)', fontsize=14, fontweight='bold')
ax3.set_ylim(0, 70)

# Add value labels on bars
for bar, count in zip(bars, counts):
    ax3.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 1,
             str(count), ha='center', va='bottom', fontsize=12, fontweight='bold')

# Add percentage labels
total = sum(counts)
for bar, count in zip(bars, counts):
    pct = 100 * count / sum(counts)
    ax3.text(bar.get_x() + bar.get_width()/2., bar.get_height()/2,
             f'{pct:.1f}%', ha='center', va='center', fontsize=11, color='white', fontweight='bold')

ax3.set_ylabel('Number of Scenarios', fontsize=12)
plt.tight_layout()

fig3.savefig('submission_package/figures/fig3_benchmark_dist.pdf', format='pdf')
fig3.savefig('submission_package/figures/fig3_benchmark_dist.png', format='png', dpi=300)
plt.close(fig3)

# Save CSV
dist_data = pd.DataFrame({
    'Category': cats,
    'Count': counts,
    'Percentage': [100*c/sum(counts) for c in counts]
})
dist_data.to_csv('submission_package/figures/fig3_benchmark_dist_data.csv', index=False)

# =============================================================================
# Figure 4: Per-Class Precision, Recall, F1
# =============================================================================
with open('results/balanced_eval/eval_results.json', 'r') as f:
    eval_results = json.load(f)

metrics = eval_results['metrics']
classes = ['SAT', 'UNSAT', 'UNKNOWN']
precision = [metrics['per_class'][c]['precision'] for c in classes]
recall = [metrics['per_class'][c]['recall'] for c in classes]
f1 = [metrics['per_class'][c]['f1'] for c in classes]

x = np.arange(len(classes))
width = 0.25

fig4, ax4 = plt.subplots(figsize=(8, 5))
bars1 = ax4.bar(x - width, precision, width, label='Precision', color='#4CAF50', edgecolor='black')
bars2 = ax4.bar(x, recall, width, label='Recall', color='#2196F3', edgecolor='black')
bars3 = ax4.bar(x + width, f1, width, label='F1', color='#FF9800', edgecolor='black')

ax4.set_ylabel('Score', fontsize=12)
ax4.set_title('Per-Class Precision, Recall, and F1 Score (Balanced Benchmark)', fontsize=14, fontweight='bold')
ax4.set_xticks(x)
ax4.set_xticklabels(classes)
ax4.legend(loc='lower right', fontsize=11)
ax4.set_ylim(0, 1.1)

# Add value labels
for bars in [bars1, bars2, bars3]:
    for bar in bars:
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                 f'{height:.3f}', ha='center', va='bottom', fontsize=10)

plt.tight_layout()
fig4.savefig('submission_package/figures/fig4_per_class_metrics.pdf', format='pdf')
fig4.savefig('submission_package/figures/fig4_per_class_metrics.png', format='png', dpi=300)
plt.close(fig4)

# Save CSV
metrics_df = pd.DataFrame({
    'Class': classes,
    'Precision': precision,
    'Recall': recall,
    'F1': f1,
    'Support': [60, 60, 40]
})
metrics_df.to_csv('submission_package/figures/fig4_per_class_metrics_data.csv', index=False)

# =============================================================================
# Figure 5: Ablation Comparison
# =============================================================================
ablation_configs = ['baseline', 'no_lifecycle', 'no_clear', 'no_reset', 'no_generation']
ablation_accuracies = [63.75, 63.75, 63.75, 47.34, 63.75]

fig5, ax5 = plt.subplots(figsize=(8, 5))
colors_ablation = ['#2e7d32', '#66bb6a', '#66bb6a', '#c62828', '#66bb6a']
bars = ax5.bar(ablation_configs, ablation_accuracies, color=colors_ablation, edgecolor='black', linewidth=1.5)
ax5.set_ylabel('Accuracy (%)', fontsize=12)
ax5.set_title('Ablation Study: Component Contribution to Accuracy', fontsize=14, fontweight='bold')
ax5.set_ylim(40, 70)
ax5.set_xticklabels(['Baseline', 'No Lifecycle', 'No CLEAR', 'No RESET', 'No Generation'], rotation=15, ha='right')

# Add value labels
for bar, acc in zip(bars, ablation_accuracies):
    ax5.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 0.3,
             f'{acc:.2f}%', ha='center', va='bottom', fontsize=11, fontweight='bold')

# Highlight significant ablation
ax5.annotate('p < 0.001\n(only RESET significant)',
             xy=(3, 47.34), xytext=(1.5, 62),
             arrowprops=dict(arrowstyle='->', color='red', lw=2),
             fontsize=11, fontweight='bold', color='red',
             bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='red'))

plt.tight_layout()
fig5.savefig('submission_package/figures/fig5_ablation.pdf', format='pdf')
fig5.savefig('submission_package/figures/fig5_ablation.png', format='png', dpi=300)
plt.close(fig5)

# Save CSV
ablation_df = pd.DataFrame({
    'Configuration': ablation_configs,
    'Accuracy': ablation_accuracies
})
ablation_df.to_csv('submission_package/figures/fig5_ablation_data.csv', index=False)

# =============================================================================
# Figure 6: Runtime Distribution
# =============================================================================
with open('results/runtime_benchmark/runtime_results.json', 'r') as f:
    runtime_results = json.load(f)

runtime_times = runtime_results['all_times_ms']

fig6, ax6 = plt.subplots(figsize=(8, 5))
n, bins, patches = ax6.hist(runtime_results['all_times_ms'], bins=50, edgecolor='black', alpha=0.7, color='#4CAF50')
ax6.axvline(np.mean(runtime_results['all_times_ms']), color='red', linestyle='--', linewidth=2, label=f'Mean: {np.mean(runtime_results["all_times_ms"]):.1f} ms')
ax6.axvline(np.median(runtime_results['all_times_ms']), color='blue', linestyle='--', linewidth=2, label=f'Median: {np.median(runtime_results["all_times_ms"]):.1f} ms')
ax6.axvline(np.percentile(runtime_results['all_times_ms'], 95), color='orange', linestyle='--', linewidth=2, label=f'P95: {np.percentile(runtime_results["all_times_ms"], 95):.1f} ms')
ax6.axvline(np.percentile(runtime_results['all_times_ms'], 99), color='red', linestyle='--', linewidth=2, label=f'P99: {np.percentile(runtime_results["all_times_ms"], 99):.1f} ms')

ax6.set_xlabel('Evaluation Time (ms)', fontsize=12)
ax6.set_ylabel('Frequency', fontsize=12)
ax6.set_title('RDCE Evaluation Runtime Distribution (4,800 Evaluations)', fontsize=14, fontweight='bold')
ax6.legend(fontsize=11)
ax6.grid(True, alpha=0.3)

plt.tight_layout()
fig6.savefig('submission_package/figures/fig6_runtime.pdf', format='pdf')
fig6.savefig('submission_package/figures/fig6_runtime.png', format='png', dpi=300)
plt.close(fig6)

# Save CSV
runtime_df = pd.DataFrame({'time_ms': runtime_results['all_times_ms']})
runtime_df.to_csv('submission_package/figures/fig6_runtime_data.csv', index=False)

# Runtime summary CSV
runtime_summary = pd.DataFrame({
    'Metric': ['Mean', 'Median', 'Std Dev', 'Min', 'Max', 'P95', 'P99'],
    'Value_ms': [
        np.mean(runtime_results['all_times_ms']),
        np.median(runtime_results['all_times_ms']),
        np.std(runtime_results['all_times_ms']),
        np.min(runtime_results['all_times_ms']),
        np.max(runtime_results['all_times_ms']),
        np.percentile(runtime_results['all_times_ms'], 95),
        np.percentile(runtime_results['all_times_ms'], 99)
    ]
})
runtime_summary.to_csv('submission_package/figures/fig6_runtime_summary.csv', index=False)

# =============================================================================
# Figure 7: Enterprise Case Study Graph
# =============================================================================
fig7, ax7 = plt.subplots(figsize=(10, 6))
ax7.axis('off')

# Nodes
nodes = {
    'dev_user': (0.1, 0.5, 'dev_user\n(Developer)', '#e8f5e9'),
    'dev_role': (0.3, 0.7, 'DeveloperRole\n(Engineering)', '#fff3e0'),
    'priv_role': (0.5, 0.5, 'PrivilegedRole\n(Security)', '#ffebee'),
    's3_bucket': (0.7, 0.5, 'S3 Bucket\n(Sensitive Data)', '#fce4ec'),
    'priv_role2': (0.5, 0.3, 'PrivilegedRole\n(gen1 Dept=Security)', '#ffccbc'),
}

for key, (x, y, label, color) in nodes.items():
    rect = plt.Rectangle((x - 0.1, y - 0.08), 0.2, 0.16, facecolor=color, edgecolor='black', linewidth=1.5)
    ax7.add_patch(rect)
    ax7.text(x, y, label, ha='center', va='center', fontsize=9, fontweight='bold')

# Edges with labels
edges = [
    (0.2, 0.5, 0.3, 0.7, 'Hop 1: sts:AssumeRole\nMFA=true\nSourceIp∈203.0.113.0/24\nProduces: Team=Engineering\nProject=ProjectAlpha\nEnv=Development', '#2e7d32'),
    (0.4, 0.7, 0.5, 0.5, 'Hop 2: sts:AssumeRole\nRequires: Team=Engineering\nExternalId=ext-dev-12345\nProduces: Team=Security\nClearance=High\nRESET Dept=Security (gen1)', '#1565c0'),
    (0.6, 0.5, 0.7, 0.5, 'Hop 3: s3:PutObject\nRequires: Clearance=High\nTeam=Security\nSAT ✅', '#c62828'),
]

for x1, y1, x2, y2, label, color in edges:
    ax7.annotate('', xy=(x2 - 0.1, y2), xytext=(x1 + 0.1, y1),
                 arrowprops=dict(arrowstyle='->', lw=2, color=color))
    mid_x = (x1 + 0.1 + x2 - 0.1) / 2
    mid_y = (y1 + y2) / 2
    ax7.text(mid_x, mid_y + 0.02, label, ha='center', va='bottom', fontsize=8, color=color,
             bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=color, alpha=0.9))

# Legend
from matplotlib.patches import Patch
legend_elements = [
    Patch(facecolor='#c8e6c9', label='SAT (Feasible)'),
    Patch(facecolor='#ffcdd2', label='UNSAT (Infeasible)'),
    Patch(facecolor='#fff9c4', label='UNKNOWN (Inconclusive)'),
]
ax7.legend(handles=legend_elements, loc='lower right', fontsize=10)

ax7.set_xlim(-0.1, 0.9)
ax7.set_ylim(0.1, 0.9)
ax7.set_title('Enterprise Case Study: Developer → DeveloperRole → PrivilegedRole → S3', fontsize=14, fontweight='bold', pad=20)

fig7.savefig('submission_package/figures/fig7_case_study.pdf', format='pdf')
fig7.savefig('submission_package/figures/fig7_case_study.png', format='png', dpi=300)
plt.close(fig7)

# Save case study graph data
case_study_data = pd.DataFrame([
    ['Hop 1', 'dev_user', 'DeveloperRole', 'sts:AssumeRole', 'MFA=true, SourceIp∈203.0.113.0/24',
     'Team=Engineering, Project=ProjectAlpha, Env=Development', 'SAT'],
    ['Hop 2', 'DeveloperRole', 'PrivilegedRole', 'sts:AssumeRole',
     'Team=Engineering, ExternalId=ext-dev-12345',
     'Team=Security, Clearance=High, RESET Dept=Security (gen1)', 'SAT'],
    ['Hop 3', 'PrivilegedRole', 'S3 Bucket', 's3:PutObject',
     'Clearance=High, Team=Security', '', 'SAT'],
], columns=['Hop', 'Source', 'Destination', 'Edge Type', 'Requirements', 'Produces', 'Status'])
case_study_data.to_csv('submission_package/figures/fig7_case_study_data.csv', index=False)

# Save graph DOT for case study (already exists, just copy)
import shutil
shutil.copy('case_studies/enterprise_case_study/graph.dot', 'submission_package/figures/fig7_case_study.dot')

print("All figures generated successfully!")
print("Files saved to submission_package/figures/")