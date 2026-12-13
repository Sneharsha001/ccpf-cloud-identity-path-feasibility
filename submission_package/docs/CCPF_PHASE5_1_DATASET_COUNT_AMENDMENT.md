# CCPF Phase 5.2: Dataset Count Amendment

**Date:** 2026-11-04  
**Amendment to:** CCPF_PHASE5_1_BENCHMARK_SPECIFICATION.md

## Dataset Count Correction

**Issue:** The benchmark specification states "Total: 120 graphs" (50+50+20=120) but lists 4 datasets totaling 140 (50+50+20+20=140).

**Resolution:** The canonical dataset size is **140 graphs** (50 small + 50 medium + 20 large + 20 edge cases = 140).

**Correction:** The "Total: 120 graphs" statement in Section 1.1 is amended to "Total: 140 graphs".

**Amended Section 1.1:**
| Tier | Graph Nodes | Graph Edges | Max Path Length | Target Count |
|---|---|---|---|---|
| **Small** | 10-20 | 15-30 | 2-3 | 50 |
| **Medium** | 50-100 | 100-200 | 4-6 | 50 |
| **Large** | 200-500 | 500-1000 | 8-12 | 20 |
| **Edge** | Mixed | Mixed | Mixed | 20 |

**Total:** 140 graphs (50 + 50 + 20 + 20 = 140)

The "Total: 120 graphs" statement is corrected to "Total: 140 graphs".

This correction propagates to all downstream calculations:
- Total experimental graphs: 140
- Total experimental runs: 140 graphs × 6 configs × 10 reps = 8,400 runs
- Expected experiment duration: ~2 hours (updated from ~2 hours estimate)

All downstream calculations in Phase 5.1 documents are understood to use 140 as the canonical count.