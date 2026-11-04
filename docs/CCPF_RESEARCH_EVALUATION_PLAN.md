# CCPF Research Evaluation Plan

**Project:** Context-Conditioned Path Feasibility for Probabilistic Cloud Identity Attack-Path Analysis
**Artifact:** ARF-RT v1.2 temporal extension on branch `temporal-context-dev`
**Document Status:** DESIGN-ONLY PHASE - No production code may be modified without explicit researcher authorization.
**Authored by:** Prompt 10 - CCPF Research Evaluation Design Gate
**Date:** 2026-10-20
**Branch:** `temporal-context-dev`
**Starting Commit:** `27edc86`
**Document Version:** 1.0

> **STOP RULE**: This document defines what experiments would be authorized once the researcher issues explicit approval. It does NOT authorize implementation, code modification, algorithm changes, or commits/pushes. The 15% performance gate remains UNMET. Operating decision is Option C.

---

## Table of Contents

1. Executive Summary
2. Evidence Limitations and Honest Scope Acknowledgment
3. Scope and Non-Goals
4. Research Questions and Falsifiable Hypotheses
5. Baselines
6. Correctness Fixture Matrix
7. Search-Invariance Protocol
8. Performance Pre-Registration
9. Search-Utility Experiment
10. Dataset and Assumption Policy
11. Threats to Validity
12. Acceptance Gates
13. Novelty Limits
14. Decision Table
15. Next Authorized Steps

---

## 1. Executive Summary

### 1.1 What CCPF Is

Context-Conditioned Path Feasibility (CCPF) is a post-search diagnostic extension to ARF-RT v1.2 that applies a Restricted Deterministic Constraint Evaluator (RDCE) to each Top-K path returned by the existing Bayesian best-first search engine. The RDCE propagates IAM condition constraints hop-by-hop along a reconstructed path and returns one of three verdicts: SAT (path feasible under stated context assumptions), UNSAT (path contains a provable contradiction), or UNKNOWN (constraint type outside the RDCE's deterministic scope).

The RDCE applies a strict binary feasibility multiplier. Paths scored UNSAT are annotated but NOT re-ranked or discarded in the current implementation. CCPF is currently an opt-in diagnostic capability (`ccpf_post_search_annotation=True`), disabled by default, with the <15% performance gate formally UNMET.

### 1.2 Research Purpose of This Document

This document specifies:
- What research claims CCPF can and cannot make, given the current state of the implementation.
- Which specific experiments are authorized to test those claims, with precise operationalizations.
- What constitutes a falsifiable pass or fail for each claim.
- A go/no-go decision table that researcher review must pass before active pruning, search-loop integration, or publication-track experiments proceed.

### 1.3 Current State Summary

| Dimension | Status |
|---|---|
| RDCE correctness (unit + reference harness) | PASS - 16/16 post-search annotation tests, 1066/1066 non-stress tests |
| Reference-evaluator parity (Prompt 9B) | PASS - 100% agreement on identical inputs |
| Performance gate (<15% relative median overhead) | UNMET - Minimal: +45.71%, Complex: +34.33% |
| Operating decision | Option C - Optional diagnostic annotation, disabled by default |
| Active pruning / search-loop integration | NOT IMPLEMENTED - Prohibited until gate is resolved |
| Publication-track readiness | BLOCKED - Requires evaluation plan execution and researcher authorization |

---

## 2. Evidence Limitations and Honest Scope Acknowledgment

### 2.1 Micro-Fixture Baseline Limitation

All existing benchmark measurements use micro-fixtures: a minimal fixture (3 nodes, 1 path, 0.36 ms baseline) and a complex fixture (15 nodes, 5 paths, 2.77 ms baseline). These fixtures are appropriate for correctness testing and unit regression. They are NOT representative of operational deployment topologies.

In production AWS environments, graph traversals over 500-node identity graphs with correlated SCP, permission boundary, and resource-based policy attachments have baseline latencies of 50-500+ ms. At a 50 ms baseline, the observed +0.81 ms absolute annotation overhead represents <1.7% relative overhead, well within the <15% gate.

The UNMET gate verdict is specific to the micro-fixture benchmark. It does not rule out that the gate would be met under realistic operational benchmarks. This distinction is scientifically important and is acknowledged in the Prompt 9D decision memo. No unilateral change to the acceptance criterion is made here.

### 2.2 RDCE Coverage Limitation

The RDCE handles four deterministic constraint types:
- Boolean condition intersection (`aws:MultiFactorAuthPresent`)
- IP subnet intersection (`aws:SourceIp` CIDR overlap)
- String equality and prefix matching (`aws:RequestedRegion`, `aws:PrincipalTag/*`)
- Temporal window intersection (time-of-day/date constraints)

All other condition keys return UNKNOWN. The proportion of real-world paths that receive UNSAT versus UNKNOWN annotations is currently unmeasured on operational graphs and represents a key empirical unknown.

### 2.3 Static-Origin Assumption

CCPF evaluates paths under the static-origin assumption: the attacker's source IP, authentication state, principal tags, and session context are fixed at path entry and do not change across hops. This assumption is formally justified for single-session attack paths but is not universally valid. Multi-session attacks, credential rotation mid-path, or lateral movements through different network zones may violate this assumption.

This is documented in `docs/CCPF_FORMAL_DESIGN_GATE.md` and `docs/CCPF_EVALUATOR_CONTRACT.md`. Any experimental claim that invokes CCPF verdicts must explicitly state that results are conditioned on the static-origin assumption.

### 2.4 No Ground-Truth UNSAT Labels in Operational Data

No external labeled dataset of known-infeasible cloud attack paths exists to validate UNSAT labeling against. All correctness validation is against internally constructed counterexamples derived from formal analysis (Prompts 7-8B). Any publication claim about UNSAT rate or diagnostic value must acknowledge this limitation explicitly.

### 2.5 Annotation Does Not Imply Pruning

The current implementation is strictly post-search annotation. Annotating a Top-K result as UNSAT does not cause any change to rankings, scores, inclusion, or downstream behavior. Any experiment or claim that implies pruning or ranking improvement is outside the authorized scope of the current implementation.

---

## 3. Scope and Non-Goals

### 3.1 In Scope

| Item | Rationale |
|---|---|
| Correctness of RDCE verdicts on formal counterexample fixtures | Core claim; already tested; must remain passing as a regression gate |
| Reference-evaluator parity (integrated annotation vs. direct RDCE call) | Core integrity property; must remain 100% |
| Performance characterization on micro-fixtures | Already measured; must remain documented |
| Performance measurement on realistic enterprise-scale fixtures | Required to resolve UNMET gate for operational credibility |
| UNSAT/UNKNOWN annotation rate on representative synthetic graphs | Required to establish diagnostic value and coverage |
| Search-invariance verification (search results unchanged by annotation) | Required safety property; must be verified before any pruning work begins |
| Novelty framing relative to Zelkova, IAM-MultiPolicyAnalyzer, FMCAD 2024/2025 | Required for honest publication positioning |

### 3.2 Non-Goals

| Item | Reason |
|---|---|
| Active pruning during search | Not implemented; not authorized until correctness+performance gates both pass |
| Admissibility proof of a pruning-integrated heuristic | Future work; requires formal proof obligations not yet scoped |
| End-to-end red-team or penetration test validation | Requires operational access and ethics approval outside this project scope |
| Comparison against commercial CSPM tools | Proprietary baselines; cannot be reproduced |
| Training or fine-tuning any machine learning model | Not part of CCPF's deterministic evaluator design |
| Modifying main or master branches | Permanently prohibited by repository safeguards |

---

## 4. Research Questions and Falsifiable Hypotheses

The following RQs are organized from most foundational (correctness) to most aspirational (novelty).

### RQ1 - Correctness: Does the RDCE produce verdicts consistent with formal constraint semantics?

**Hypothesis H1 (Correctness):**
For every path fixture in the correctness fixture matrix (Section 6), the RDCE produces a verdict that matches the analytically derived ground truth under the static-origin assumption and the constraint taxonomy defined in `docs/CCPF_CONSTRAINT_TAXONOMY.md`.

**Operationalization:** Run `pytest tests/research/ tests/integration/test_post_search_annotation.py` against all fixtures. Record pass/fail per fixture with version pinning.

**Falsification condition:** Any fixture where RDCE verdict differs from analytically derived ground truth. No acceptable error rate - 100% match required.

**Current status:** PASSING (1066/1066 + 16/16 post-search annotation tests).

---

### RQ2 - Parity: Does the integrated annotation path agree with the direct RDCE call?

**Hypothesis H2 (Reference Parity):**
For every path-context pair presented to the integrated annotation layer (`ccpf_bridge.annotate_paths`) and to the direct RDCE evaluator (`RestrictedDeterministicConstraintEvaluator.evaluate`), the verdict produced is identical.

**Operationalization:** Run parity test suite from Prompt 9B on a randomly sampled set of at least 200 distinct (path, context) pairs from the synthetic graph generator. Record any verdict divergence.

**Falsification condition:** A single verdict divergence between integrated and direct evaluator on any (path, context) pair with the same inputs.

**Current status:** PASSING (verified in Prompt 9B audit).

---

### RQ3 - Performance (Micro): What is the relative median overhead of post-search annotation on micro-fixtures?

**Hypothesis H3a (Micro-Fixture Gate):**
The relative median overhead of post-search annotation enabled versus disabled, measured on the minimal (3-node) and complex (15-node) micro-fixtures using 50 paired interleaved trials, will be strictly less than 15%.

**Operationalization:** Re-run the Prompt 9B/9C controlled paired benchmark with fixed random seed, isolated subprocess, and pinned fixture definitions. Report median(annotated) / median(baseline) - 1 as a percentage.

**Falsification condition:** Any result >= 15% on either fixture constitutes a gate failure.

**Current status:** UNMET - Minimal: +45.71%, Complex: +34.33%.

---

### RQ3b - Performance (Operational): What is the relative overhead on realistic enterprise-scale graphs?

**Hypothesis H3b (Operational Scale Gate):**
On a synthetic enterprise-scale graph (>= 500 nodes, >= 2000 edges, realistic IAM condition distribution), the relative median overhead of post-search annotation enabled versus disabled will be strictly less than 15%.

**Pre-registration note (Section 8):** This hypothesis is pre-registered here but may not be tested until researcher authorizes Option D. Fixture generator parameters must be specified before the experiment is run.

**Falsification condition:** Any result >= 15% relative median overhead on the enterprise-scale fixture.

**Current status:** UNMEASURED - Pending researcher authorization.

---

### RQ4 - Search Invariance: Does enabling CCPF annotation change any search result?

**Hypothesis H4 (Search Invariance):**
Enabling `ccpf_post_search_annotation=True` does not change the set of paths returned by `search_top_k()`, their ordering, their scores, or any baseline ARF-RT metric.

**Operationalization:** For each test graph in the fixture matrix, run `search_top_k()` with annotation disabled and enabled. Assert exact equality of returned path lists (IDs, scores, order).

**Falsification condition:** Any difference in returned paths, scores, or order between annotation-enabled and annotation-disabled configurations.

**Current status:** Asserted by design (post-search-only architecture); must be explicitly verified as a formal regression test.

---

### RQ5 - Utility: What fraction of real-world-analogous paths receive informative (non-UNKNOWN) verdicts?

**Hypothesis H5 (Coverage):**
On a representative synthetic graph with IAM condition types drawn from the condition taxonomy at realistic proportions, at least 40% of annotated paths will receive a SAT or UNSAT verdict (rather than UNKNOWN).

**Operationalization:** Generate 10 synthetic graphs per size class (small: 10-50 nodes, medium: 50-200 nodes, large: 200-500 nodes). For each, run annotation on all Top-K=10 returned paths. Compute proportion of SAT+UNSAT verdicts. Report mean +/- 95% CI across graph instances per size class.

**Falsification condition:** Mean coverage < 40% across any size class would challenge the diagnostic utility claim and require a revised framing.

**Pre-registration caveat:** The 40% threshold is a pre-registered minimum for an informative finding, not a gate for correctness. If coverage is lower, the contribution is narrower but not invalid.

**Current status:** UNMEASURED - Pending researcher authorization.

---

### RQ6 - Novelty: Is the CCPF contribution distinguishable from existing published work?

**Hypothesis H6 (Novelty):**
The hop-by-hop constraint propagation with RDCE verdict integration into a probabilistic multi-hop graph search engine is not replicated by Zelkova (FMCAD 2018), IAM-MultiPolicyAnalyzer (FMCAD 2025), Projective Model Counting (FMCAD 2024), PMapper, CartographyCE, or any reviewed related work, as established by the Phase 17 novelty assessment.

**Operationalization:** Claims-framing check (not empirical measurement). Requires researcher review of `docs/PHASE17_RELATED_WORK_NOVELTY_ASSESSMENT.md` against the final evaluated implementation.

**Falsification condition:** Any published prior work that performs path-level multi-hop constraint propagation integrated into a probabilistic graph search engine for IAM attack paths would falsify the novelty claim and require a narrowed contribution framing.

**Current status:** Pending researcher review - Phase 17 assessment is complete but must be cross-checked against final implementation.

---

## 5. Baselines

All experiments must include at least the following baseline conditions. Deviation requires explicit documented justification.

### 5.1 Primary Baselines

| Baseline ID | Description | Controlled Variable |
|---|---|---|
| B-ARF-RT | ARF-RT v1.2 unmodified (`ccpf_post_search_annotation=False`) | Search results, runtime |
| B-RDCE-DIRECT | Direct invocation of `RestrictedDeterministicConstraintEvaluator.evaluate()` on (path, context) pairs, bypassing the bridge | Verdict accuracy |
| B-NULL | Empty context passed to RDCE on every path | Expectation: all SAT (no constraints can be violated without evidence) |
| B-FULL-UNSAT | Constructed paths with provably contradictory constraints at every hop | Expectation: all UNSAT |

### 5.2 Comparison Points (Not Formal Baselines)

These are referenced for framing but cannot be reproduced for controlled comparison:
- Zelkova / IAM Access Analyzer: Not reproducible; framing comparison only.
- PMapper: Reproducible from open-source; may serve as a coverage comparison point (what paths does PMapper flag vs. what CCPF annotates UNSAT). Not a performance comparison.

### 5.3 Baseline Stability Requirement

The B-ARF-RT baseline must be measured in the same execution environment, with the same random seed, interpreter version, SQLite version, and hardware as the experimental condition. Any difference must be reported.

---

## 6. Correctness Fixture Matrix

The following fixture types must all pass before any experiment in RQ1 is considered complete. "Ground truth" means the analytically derived verdict from formal constraint semantics, verified by at least two independent derivations during Prompts 7-8B.

| Fixture ID | Type | Path Length | Constraint Type | Ground Truth | Coverage (Prompt 8B) |
|---|---|---|---|---|---|
| CE-BOOL-MFA | Counterexample | 2 hops | Boolean (`aws:MultiFactorAuthPresent`) | UNSAT | PASSING |
| CE-IP-DISJOINT | Counterexample | 2 hops | IP subnet disjointness (`aws:SourceIp`) | UNSAT | PASSING |
| CE-STRING-MISMATCH | Counterexample | 2 hops | String equality mismatch (`aws:RequestedRegion`) | UNSAT | PASSING |
| CE-TEMPORAL-WINDOW | Counterexample | 2 hops | Temporal window non-overlap | UNSAT | PASSING |
| CE-UNKNOWN-TYPE | Out-of-scope | 1 hop | Non-covered condition key | UNKNOWN | PASSING |
| SAT-COMPATIBLE | Positive | 3 hops | Compatible conditions (all overlap) | SAT | PASSING |
| SAT-EMPTY-CTX | Positive | 3 hops | Empty context (no constraints) | SAT | PASSING |
| CE-MULTIHOP-CHAIN | Counterexample | >= 4 hops | Chain of constraints contradicting at hop 4 | UNSAT | MUST BE ADDED |
| CE-MIXED-TYPES | Counterexample | 3 hops | Mixed types (IP + Boolean), contradiction at hop 2 | UNSAT | MUST BE ADDED |
| SAT-PARTIAL-UNKNOWN | Partial | 3 hops | Partial coverage (some UNKNOWN types mixed with SAT-compatible) | SAT | MUST BE ADDED |

Required Before Any Active Pruning Work:
- All existing fixtures: currently PASS.
- All MUST BE ADDED fixtures: required before Gate G6 (active pruning authorization).

---

## 7. Search-Invariance Protocol

This protocol must be completed and documented before any experiment in RQ4 is reported, and before any active-pruning implementation is considered.

### 7.1 Protocol Steps

1. **Baseline Run**: For each fixture graph G in {minimal, complex, and any new enterprise fixture}, run `search_top_k(G, k=10)` with `ccpf_post_search_annotation=False`. Capture:
   - Exact list of returned path IDs (in order)
   - Score assigned to each path
   - Wall-clock time (median over 20 warm-up + 50 measurement runs)

2. **Annotation Run**: Repeat identical run with `ccpf_post_search_annotation=True`. Capture same outputs.

3. **Invariance Assertion**: Assert:
   - `path_ids_baseline == path_ids_annotated` (exact, ordered)
   - `scores_baseline == scores_annotated` (exact, float equality)
   - No new exceptions or warnings raised

4. **Additional Annotation Fields**: Capture annotation metadata (verdict, constraint type, hop that triggered verdict). Verify these fields are present only when annotation is enabled.

5. **Edge Cases**: Verify invariance when:
   - k > number of paths in graph
   - All paths are UNSAT
   - All paths are SAT
   - RDCE raises UNKNOWN for every constraint

### 7.2 Required Invariance Test Format

The invariance test must be added to `tests/integration/` as a named parametrized test class and must be included in the CI gate. It may not be executed on `main` until researcher authorization.

### 7.3 Invariance Violation Policy

Any invariance violation is a CRITICAL BLOCKER that halts all further work on CCPF until root cause is identified and confirmed resolved.

---

## 8. Performance Pre-Registration

This section pre-registers all performance measurement decisions before any experiment is run. Pre-registration prevents post-hoc metric selection.

### 8.1 Authorized Primary Metric

Relative median overhead:

    Overhead = 100 * (Median(T_annotated) / Median(T_baseline) - 1)

This is the only authorized gate metric. Alternative metrics (mean, 95th percentile, absolute delta, per-pair median) may be reported as supplementary information but may NOT replace the primary metric in gate decisions.

### 8.2 Measurement Protocol

| Parameter | Specified Value |
|---|---|
| Warm-up runs | 20 per condition |
| Measurement runs | 50 per condition |
| Execution order | Interleaved (alternating baseline / annotated) |
| Process isolation | Separate Python subprocess per measurement batch |
| Random seed | Fixed (CCPF_BENCH_SEED=42) |
| SQLite connection | Fresh per batch, not per trial |
| Reported metric | Median of measurement runs |
| Confidence interval | Bootstrapped 95% CI over 10,000 resamples |

### 8.3 Gate Thresholds (Pre-Registered, Cannot Change Without Authorization)

| Fixture Class | Gate Threshold | Authorization Status |
|---|---|---|
| Micro-fixture (<= 15 nodes) | < 15.0% relative median overhead | CURRENT (UNMET) |
| Enterprise-scale fixture (>= 500 nodes) | < 15.0% relative median overhead | Pending researcher authorization (Option D) |
| Dual-threshold alternative (< 15% OR < 1.0 ms absolute) | Both criteria evaluated | Pending researcher authorization (Option D) |

### 8.4 Micro-Fixture Gate Disposition

The micro-fixture gate is recorded as UNMET. As demonstrated formally in Prompt 9D:
- Minimal fixture budget: 54 us
- Observed additional time: 178 us (3.3x over budget)
- Complex fixture budget: 415 us
- Observed additional time: 809 us (1.95x over budget)
- Floor proof: A single indexed SQLite query with row retrieval in CPython requires ~80-120 us, exceeding the minimal budget even if all other work were zero.

The gate cannot be met on sub-millisecond micro-fixtures with any architecture that performs database I/O post-search. This fact is recorded rather than obscured.

### 8.5 What Would Constitute a Real Performance Improvement

1. Enterprise fixture (>= 500 node, >= 50 ms baseline) overhead < 15% without pre-loading or cost shifting.
2. OR: researcher-authorized dual-threshold gate passing, with the micro-fixture budget infeasibility explicitly stated in any publication.

---

## 9. Search-Utility Experiment

This experiment tests whether CCPF annotation provides useful signal beyond what baseline ARF-RT already returns. Authorized for design here but MAY NOT be executed without researcher approval.

### 9.1 Motivation

A diagnostic layer with high UNKNOWN rates provides no actionable signal. A layer with 100% UNSAT verdicts on a graph with no compatible paths provides no filtering signal either. The utility experiment measures whether the RDCE produces informative verdicts at a meaningful rate on graphs constructed to represent realistic IAM environments.

### 9.2 Graph Generation Parameters (Pre-Registered)

| Parameter | Value |
|---|---|
| Node sizes | 10, 50, 100, 200, 500 |
| Graphs per size | 10 |
| Edge condition type distribution | ~35% Boolean, ~25% IP subnet, ~20% String equality, ~10% Temporal, ~10% other (UNKNOWN) |
| Constraint contradiction rate | ~20% of edges |
| Fixed random seed | CCPF_SYNTH_SEED=42 |

### 9.3 Utility Metrics (Pre-Registered)

| Metric | Description |
|---|---|
| Coverage rate | Fraction of Top-K paths receiving SAT or UNSAT (not UNKNOWN) |
| UNSAT detection rate | Fraction of paths receiving UNSAT verdict |
| Verdict stability | For paths evaluated twice with identical inputs, fraction receiving identical verdict |
| Overhead at scale | Relative median overhead on each size class (supplementary to RQ3b) |

### 9.4 Minimum Threshold for Utility Claim

A utility claim is supportable if:
- Mean coverage rate >= 40% across all size classes.
- Verdict stability = 100% (RDCE is deterministic by design).
- UNSAT detection rate >= 5% on graphs with 20% contradictory edges.

If coverage < 40%, the contribution must be reframed as "coverage depends on presence of supported constraint types in deployment environment."

---

## 10. Dataset and Assumption Policy

### 10.1 Authorized Dataset Types

| Dataset Type | Authorization Status | Notes |
|---|---|---|
| Formally constructed counterexample fixtures (Prompts 7-8B) | Authorized | Used for correctness gating only |
| Synthetic graphs with known IAM condition distributions | Authorized with pre-registration | Parameters must be specified before generation; random seed must be fixed and reported |
| Real AWS IAM graphs (anonymized or from open-source demos) | Conditionally authorized | Requires researcher review; cannot contain PII or production credentials |
| Production AWS environment graphs | NOT AUTHORIZED | Requires ethics review, data governance approval, and explicit researcher authorization |

### 10.2 Assumption Registry

Every CCPF result must be associated with a set of explicitly stated assumptions. The following are mandatory disclosures:

| Assumption ID | Description | Scope |
|---|---|---|
| A-STATIC-ORIGIN | Attacker's source context is fixed at path entry and does not change across hops | All CCPF verdicts |
| A-DETERMINISTIC-RDCE | RDCE evaluates deterministically given identical inputs; no probabilistic elements | Parity and invariance claims |
| A-EDGE-METADATA-FIDELITY | Edge constraint metadata accurately reflects underlying IAM policy conditions at graph construction time | All utility and correctness claims |
| A-RDCE-COVERAGE | Only four constraint types are covered deterministically; all others return UNKNOWN | Coverage and utility claims |
| A-POST-SEARCH-ONLY | Current annotation does not affect search results; claims of pruning or ranking improvement are not supported | Performance and utility claims |

### 10.3 Assumption Violation Reporting

If any experimental run reveals a violation of a stated assumption, the run must be halted and reported before results are interpreted.

---

## 11. Threats to Validity

### 11.1 Internal Validity

| Threat | Description | Mitigation |
|---|---|---|
| T-IV-1: Fixture circularity | Correctness fixtures designed by same team that implemented RDCE; passing fixtures may reflect implementation assumptions rather than ground truth | Formally derived ground truth in `docs/CCPF_FORMAL_DESIGN_GATE.md`; requires independent researcher review |
| T-IV-2: Benchmark warm-up confounds | CPython optimizations and SQLite query plan caching may produce artificially fast annotated runs if warm-up runs are shared | Protocol requires fresh connection per batch and separate warm-up phase per condition |
| T-IV-3: Interleaved ordering effect | Alternating baseline/annotated execution may introduce correlated measurement errors | Random starting condition and process isolation mitigate but do not eliminate; must be reported |
| T-IV-4: Fixture unrepresentativeness | Current micro-fixtures are too small to represent operational graphs | Acknowledged in Section 2.1; enterprise-scale fixtures required for RQ3b |
| T-IV-5: Single platform measurements | All benchmarks run on one hardware configuration; results may not generalize | Hardware specification must be reported; replication on at least one alternative platform required before publication |

### 11.2 External Validity

| Threat | Description | Mitigation |
|---|---|---|
| T-EV-1: Synthetic graph non-representativeness | Synthetic graphs may not reflect real IAM graph topology, permission structure, or condition type distribution | Use empirically derived condition type proportions; report sensitivity analysis on distribution parameters |
| T-EV-2: Static-origin assumption scope | Real attacks may involve multi-session or context-shifting tactics that violate the static-origin assumption | Explicitly limit claims to single-session attack paths; document as scope limitation in any publication |
| T-EV-3: UNSAT detection vs. security improvement | A high UNSAT annotation rate does not imply that annotated paths are the paths an attacker would take | Do not claim security improvement without end-to-end red-team evidence; frame contribution as diagnostic enrichment |

### 11.3 Construct Validity

| Threat | Description | Mitigation |
|---|---|---|
| T-CV-1: Overhead metric selection | Relative median overhead may understate practical cost for users running annotation on large result sets | Report absolute overhead per path in addition to relative overall overhead |
| T-CV-2: Coverage metric inflation | Counting SAT as informative may inflate coverage if nearly all paths receive SAT from empty constraints | Report SAT, UNSAT, UNKNOWN counts separately; require UNSAT >= 5% for non-trivial utility claim |
| T-CV-3: Novelty is not correctness | Claiming novelty is a different claim from claiming correctness or utility | Keep novelty framing separate from correctness and utility experimental evidence |

---

## 12. Acceptance Gates

The following gates are ordered: no gate may be attempted before all preceding gates have passed.

### Gate G0 - Repository Safety (PASSED)

- Branch: temporal-context-dev  [PASS]
- HEAD: 27edc86  [PASS]
- No uncommitted changes to production code  [PASS]
- Protected branches (main, master) unmodified  [PASS]
- Untracked files (.agents/, arf_rt/util/text.py) preserved  [PASS]

### Gate G1 - Correctness (PASSED)

- All fixtures in Section 6 rows marked PASSING produce correct verdicts  [PASS]
- Full test suite (1066/1066 non-stress tests) passing  [PASS]
- 16/16 post-search annotation tests passing  [PASS]
- Reference parity: 100%  [PASS]

Blocking for next gate: MUST BE ADDED fixtures in Section 6 must be implemented and passing before Gate G6.

### Gate G2 - Search Invariance (NOT YET FORMALLY TESTED)

- Formal invariance test added to `tests/integration/` with parametrized coverage
- Test passes on all fixture classes: micro, complex, and any enterprise-scale
- No difference in path IDs, scores, or ordering between annotation-enabled and disabled

Status: Protocol specified (Section 7). Formal test not yet added. Must be completed before any active pruning work.

### Gate G3 - Performance Micro-Fixtures (UNMET - RECORDED)

- Relative median overhead < 15% on minimal fixture: UNMET (+45.71%)
- Relative median overhead < 15% on complex fixture: UNMET (+34.33%)
- Sub-millisecond SQLite floor proof: mathematically infeasible to meet on micro-fixtures

Resolution options (require researcher authorization):
- Accept Option C (diagnostic mode, gate permanently UNMET for micro-fixtures)
- Authorize Option D (enterprise benchmark, new gate measurement)

### Gate G3b - Performance Enterprise Scale (NOT YET AUTHORIZED)

- Relative median overhead < 15% on >= 500-node fixture
- Measurement follows pre-registered protocol (Section 8.2)
- Results reproducible on at least two platform configurations

Blocking condition: Researcher must explicitly authorize Option D before this gate can be attempted.

### Gate G4 - Utility (NOT YET MEASURED)

- Mean coverage rate >= 40% across synthetic graph size classes
- Verdict stability = 100%
- UNSAT detection rate >= 5% on graphs with 20% contradictory edges

Blocking condition: Researcher must authorize the utility experiment (Section 9).

### Gate G5 - Novelty Review (NOT YET COMPLETED)

- Researcher confirms Phase 17 novelty assessment matches implemented scope
- No published prior work identified that replicates path-level multi-hop constraint propagation in probabilistic IAM search

Blocking condition: Researcher review of `docs/PHASE17_RELATED_WORK_NOVELTY_ASSESSMENT.md`.

### Gate G6 - Active Pruning Authorization (BLOCKED)

May not be attempted until ALL of the following are true:
- G1: PASSED
- G2: PASSED (formal invariance test required)
- G3 or G3b: PASSED (performance gate on an appropriate fixture class)
- G4: PASSED (utility claim supportable)
- G5: PASSED (novelty confirmed)
- Explicit written researcher authorization for active pruning integration

---

## 13. Novelty Limits

### 13.1 What CCPF Claims as Novel

The specific novel contribution is:

> Integration of a hop-by-hop deterministic constraint propagator (RDCE) with a probabilistic multi-hop Bayesian graph search engine (ARF-RT) for IAM attack-path inference, under a formally stated static-origin assumption, with three-valued verdicts (SAT/UNSAT/UNKNOWN) that preserve search admissibility and do not alter search results.

This is specifically distinguished from prior work as follows:

| Prior Work | What It Does | What CCPF Adds |
|---|---|---|
| Zelkova (FMCAD 2018) | Single-policy SAT checking | Multi-hop path constraint propagation |
| IAM-MultiPolicyAnalyzer (FMCAD 2025) | Multi-policy authorization composition | Sequential hop-level state propagation in a graph search |
| FMCAD 2024 (Projective Model Counting) | IP address space cardinality for a single policy | Binary infeasibility detection for attacker context constraints across a path |
| PMapper | Policy-graph reachability | Constraint-conditioned feasibility (not just reachability) |
| ARF-RT v1.2 (baseline) | Probabilistic multi-hop search | Post-search constraint annotation layer |

### 13.2 What CCPF Does Not Claim

- CCPF does not claim to improve attack path ranking. Active pruning is not implemented. Rankings are unchanged.
- CCPF does not claim to detect all infeasible paths. UNKNOWN verdicts are expected and documented.
- CCPF does not claim sub-millisecond overhead on micro-fixtures. The gate is UNMET and recorded.
- CCPF does not claim novelty in constraint satisfaction techniques. The RDCE uses standard intersection tests; novelty is in the integration context.
- CCPF does not claim that UNSAT paths are paths an attacker cannot take. The RDCE operates under formal assumptions that may not hold in all real attack scenarios.
- CCPF does not claim superiority to Zelkova, Access Analyzer, or IAM-MultiPolicyAnalyzer on their primary problem domains.

### 13.3 Minimum Viable Novelty Statement

The minimum defensible novelty statement that can be made with current evidence:

> CCPF introduces a diagnostic post-search annotation layer for IAM attack-path search results that applies a formally specified, deterministic constraint evaluator (RDCE) to identify paths containing provable IAM condition contradictions under the static-origin assumption. The contribution is the first integration of hop-by-hop constraint propagation into a probabilistic multi-hop graph search engine for cloud identity attack-path inference.

Any stronger claim (e.g., "improves security decision-making," "reduces attacker success probability," "eliminates false positives in attack path ranking") requires additional empirical evidence from the utility experiment (RQ5) and/or end-to-end validation.

---

## 14. Decision Table

This table specifies the researcher authorization required for each next step.

| Decision ID | Action | Requires Authorization | Blocking Gates | Notes |
|---|---|---|---|---|
| D1 | Accept Option C (diagnostic mode, gate UNMET for micro-fixtures) | Researcher acknowledges UNMET gate and scopes contribution as optional diagnostic | None - already operating under Option C | Required to close Prompt 9 formally |
| D2 | Authorize enterprise-scale benchmark (Option D) | Explicit researcher approval of benchmark scope, fixture parameters, and acceptable gate definition | Gate G3 UNMET resolution | Pre-registered parameters in Section 8.3 |
| D3 | Add correctness fixtures marked MUST BE ADDED (Section 6) | Researcher confirms fixture design matches intended counterexamples | Gate G1 extension | Low risk; design-only today |
| D4 | Add formal search-invariance regression test (Section 7) | Researcher approves test structure | Gate G2 | Required before G6 |
| D5 | Execute utility experiment (RQ5, Section 9) | Researcher approves synthetic graph parameters and minimum utility thresholds | Gates G2, G3 or G3b | Pre-registered parameters in Section 9.2 |
| D6 | Researcher review of Phase 17 novelty assessment | Researcher must personally review and confirm or narrow the novelty claim | Gate G5 | Documentation review only |
| D7 | Begin active pruning implementation (Prompt 11+) | Explicit written authorization after G1-G5 all PASSED | Gates G1-G5 all PASSED | Currently BLOCKED |
| D8 | Commit or push any code changes | Researcher approval per change | Varies by change | Stop Rule applies always |
| D9 | Merge into main or master | PERMANENTLY PROHIBITED | None | Repository safeguard, no exceptions |

---

## 15. Next Authorized Steps

### 15.1 Immediately Authorized (Documentation Only)

1. Commit this document (`docs/CCPF_RESEARCH_EVALUATION_PLAN.md`) to `temporal-context-dev` with a `docs(ccpf):` commit message.
2. Update `RESEARCH_STATUS.md` to record Prompt 10 completion, the active operating decision (Option C), the UNMET gate status, and the next authorized steps from this table.
3. Stop for researcher review. No further implementation or code changes.

### 15.2 Blocked Pending Researcher Decisions

| Step | Blocking Decision |
|---|---|
| Enterprise-scale benchmark execution | D2 (Option D authorization) |
| Formal search-invariance test implementation | D4 |
| Utility experiment execution | D5 |
| Novelty review completion | D6 |
| Active pruning design or implementation | D7 (after D1-D6) |
| Any code commit beyond documentation | D8 (per change) |

### 15.3 Stop Rule Restatement

This document closes Prompt 10. Work is halted. The researcher must review this plan and issue explicit decisions before any implementation work resumes. The CCPF performance gate remains UNMET. The active operating decision remains Option C.

---

*End of CCPF Research Evaluation Plan v1.0*
*Document path: docs/CCPF_RESEARCH_EVALUATION_PLAN.md*
*Branch: temporal-context-dev @ 27edc86*
*Authored: 2026-10-20*
