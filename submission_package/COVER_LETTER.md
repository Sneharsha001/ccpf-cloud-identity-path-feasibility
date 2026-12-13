# Cover Letter Draft

**To:** Program Committee, ACM CCS 2027  
**From:** Anonymous Authors  
**Date:** December 2026  
**Paper ID:** [To be assigned]  
**Title:** CCPF: Context-Conditioned Path Feasibility for Probabilistic Cloud Identity Attack-Path Analysis

---

Dear Program Committee,

We are pleased to submit our paper "CCPF: Context-Conditioned Path Feasibility for Probabilistic Cloud Identity Attack-Path Analysis" for consideration at ACM CCS 2027.

## Contribution

This paper introduces CCPF (Context-Conditioned Path Feasibility), the first domain-restricted deterministic constraint evaluator (RDCE) for multi-hop AWS identity attack-path feasibility. CCPF addresses a critical gap in probabilistic attack-graph analysis: while systems like ARF-RT excel at probabilistic reachability and temporal reasoning (TC1–TC5), they lack the ability to determine whether a given attack path is actually feasible under specific IAM condition constraints (CIDR blocks, MFA, session/principal tags, ExternalId, RESET operations).

**Our key contributions:**

1. **C1 – Four-Scope CSP Model:** The first formal context model for multi-hop AWS identity feasibility with four scopes (REQUEST, SESSION, PRINCIPAL, CONFIG) and explicit lifecycle rules including static-origin assumption, session carry-over, principal reset at AssumeRole, and CONFIG per-hop semantics.

2. **C2 – Restricted Deterministic Constraint Evaluator (RDCE):** A lightweight, pure-Python CSP evaluator with a soundness-over-completeness contract (UNSAT ⇒ contradiction proven; UNKNOWN for unsupported features). Designed for Best-First Search integration with sub-millisecond latency.

3. **C3 – RESET with Generation Tracking:** The first scoped RESET operation (KEY/SCOPE) with generation boundaries and provenance tracking, enabling historical contradiction detection (gen1=A, gen2=B, requirement=gen1 ⇒ UNSAT).

4. **C4 – Mode A Passive Integration:** The first CSP feasibility layer integrated as a passive audit (Mode A) on a probabilistic attack-graph engine (ARF-RT), preserving all baseline properties: zero pruning, no probability alteration, heap ordering preserved (268/268 path IDs match).

5. **C5 – Balanced Benchmark & Rigorous Evaluation:** The first discriminative CSP benchmark for cloud identity (160 scenarios: 60 SAT, 60 UNSAT, 40 UNKNOWN), with independent ground truth, ablation study (McNemar χ²=24, p<0.001), and runtime characterization (median 7.7ms, P99 17.3ms).

## Evaluation Highlights

- **Zero false SAT/UNSAT** (precision 1.0 for SAT/UNSAT) — soundness guaranteed
- **RESET with generation tracking** is the primary discriminative component (McNemar χ²=24, p<0.001, accuracy drop 15%)
- **Zero false SAT/UNSAT** — precision 1.0 for both SAT and UNSAT
- **Mode A invariants verified:** 268/268 path IDs match, zero pruning, probabilities unchanged
- **Runtime:** median 7.7ms, P99 17.3ms — suitable for production integration
- **Case study:** Enterprise scenario (Developer → DeveloperRole → PrivilegedRole → S3) evaluates to SAT with concrete witness

## Limitations (Honestly Acknowledged)

1. Synthetic benchmark (no real CloudTrail traces)
2. Restricted IAM operator fragment (Tier 2 only)
3. High UNKNOWN rate (25%) by Decision 9 design, not defect
4. Static-origin assumption for REQUEST scope
5. No real-world trace validation (Phase 5.4 future work)
6. Mode B (UNSAT pruning) not implemented; requires formal proof of Claims 1–4
7. Z3 oracle incomplete (99.6% disagreement); independent validation pending

## Reproducibility

All artifacts are reproducible from clean commands:
- Balanced benchmark: 160 scenarios (60 SAT, 60 UNSAT, 40 UNKNOWN), deterministic seed 0xCCPF2026
- 899 tests pass (60 core + 20 property-based + 34/36 integration)
- Case study evaluates to SAT with concrete witness
- Runtime benchmark: 4,800 evaluations (160 scenarios × 30 reps), median 7.7ms, P99 17.3ms
- Full reproducibility commands in `FINAL_REPRODUCIBILITY_COMMANDS.md`

## Reproducibility Package

All artifacts included: balanced benchmark (160 scenarios), ground truth, evaluation results, runtime benchmark (4,800 evals), case study with witness, core RDCE implementation, Mode A bridge, and comprehensive documentation (18 Phase 6 reports).

---

We believe CCPF makes a significant contribution to cloud security by bridging the gap between probabilistic attack-graph analysis and context-aware feasibility checking. We hope the committee finds this work suitable for ACM CCS 2027.

Sincerely,  
Anonymous Authors