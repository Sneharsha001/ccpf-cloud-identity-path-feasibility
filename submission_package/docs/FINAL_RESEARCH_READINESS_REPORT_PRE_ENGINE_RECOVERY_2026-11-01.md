# CCPF Research Readiness — Reconciliation and Validation Report

**Date:** 2026-11-01  
**Workspace:** `/mnt/data/CCPF_RECONCILED_WORKSPACE`  
**Research:** CCPF — Typed-Scope Constraint Feasibility Diagnostics for Multi-Hop Cloud Identity Attack Paths  
**Baseline system:** ARF-RT — Risk Topology Engine

## 1. Executive status

The supplied archives have been reconciled into a 303-file source merge; five audit deliverables were added, producing a 308-file distributable working tree after generated caches are removed. The newer Kimi RDCE, bridge-adjacent adapter and LLM decision-logging work, pivot/EQUAL regressions, O2/O3 validators, and formal-document additions are retained. The Kimi fixes have supporting tests and validator evidence. The 689-test conventional suite passes when the property-based module is explicitly excluded because `hypothesis` is absent.

However, this is **not yet a complete source reconstruction of ARF-RT**: all 15 original `arf_rt/engine/*.py` source modules are missing from the ZIPs. The package source list names them and the main archive contains CPython 3.12 bytecode copies, but not source. The missing `arf_rt/engine/paths.py` blocks independent review of actual search priority, path scoring, top-K order, termination, and the CCPF bridge call site. Thus, O6/O7 and full Mode A integration are currently limited to the documented/reference algorithm.

No production implementation change was made beyond choosing the newer Kimi RDCE variant during archive reconciliation. No Git/GitHub commands were run. No protected baseline was accessed. Mode B remains disabled.

## 2. Research identity and paper status

**Research contribution:** path-level CSP-style feasibility diagnostics across multi-hop cloud identity paths, with typed REQUEST, SESSION, PRINCIPAL and CONFIG context, Required/Produced/Carried context, and SAT/UNSAT/UNKNOWN verdicts.

**Academic baseline metadata identified:** Eric Conklin, “ARF-RT: Correlation-Aware Probe Planning for Cloud Identity Attack Paths,” *Proceedings of the 11th IEEE European Symposium on Security and Privacy Workshops (EuroS&PW 2026)*, pp. 432–437, DOI `10.1109/eurospw72509.2026.00059`, ISBN `979-8-3195-2258-0`. The official SeRIM programme confirms title/author/session; page range, DOI and ISBN are corroborated by a secondary proceedings catalogue pending direct IEEE metadata confirmation. The full paper body has not yet been retrieved and read; a technical comparison remains OPEN. See `RESEARCH_BASE_PAPER_AND_RELATED_WORK_AUDIT.md` for source URLs and related-work links.

## 3. Current test execution

Environment: Linux container, Python 3.13.5, pytest 9.0.2.

| Run | Command | Result |
|---|---|---|
| Full collection attempt | `python -m pytest tests/ --collect-only -q` | **Blocked at collection** by `ModuleNotFoundError: hypothesis` in `tests/research/test_rdce_property_based.py`; pytest had collected 689 tests before the error. |
| Conventional suite excluding the unavailable property module | `python -m pytest tests/ --ignore=tests/research/test_rdce_property_based.py -q` | **689 passed, 0 failed**. |
| Category collection with property module excluded | `python -m pytest tests/research tests/unit tests/golden tests/integration --ignore=tests/research/test_rdce_property_based.py --collect-only -q` | 169 research + 506 unit + 13 golden + 1 integration = **689**. |
| Kimi targeted regressions and decision logging | `python -m pytest tests/research/test_equal_linkage.py tests/research/test_pivot_monotonicity.py tests/unit/test_decision_log.py -q` | **47 passed** (subset of the 689, not additive). |

`tests/research/test_rdce_property_based.py` contains 20 property-based test functions but was not executed because Hypothesis is unavailable. A `python -m pip install hypothesis` attempt failed because package-index DNS/network access was unavailable; no dependency was installed. Historical runs (e.g., 703 or 696 tests) are prior-environment results and are not represented as this run's totals.

## 4. Research validators

| Obligation / validator | Reproduced result | Audit interpretation |
|---|---:|---|
| O2 differential | 69,560; 0 mismatches | Empirical support for the validator's scope-reset/carry model. It uses UserAgent string as REQUEST, not SourceIp CIDR; no concrete pivot origin or StaticOrigin is supplied. |
| O3 prefix-extension monotonicity | 40,000 eligible cases; 0 counterexamples | Empirical support under generator assumptions; finite seeded set, not universal proof. |
| RDCE return inventory | 45 total: 1 SAT / 16 UNSAT / 28 UNKNOWN; 0 AST-structure failures | Source-shape inventory only; not semantic solver soundness proof. |
| Q8 arithmetic | 139,995,988 pairs; 0 violations; 10,000,000 dedup-identity samples | Strong implementation check; general inequality follows from the stated integer arithmetic assumptions. |
| O7 reference model | 1,570 graphs; 9,507 complete paths; 0 A-vs-brute-force mismatches; 1,491 perfect-oracle cases; 0 oracle mismatches | Exact per-instance model/reference comparison. Not a run of the missing production engine; Mode B oracle is idealized. |

**O7 validator qualification:** its output reports 9,507 “KEY-MON spot checks”, but the implementation's numeric check is a tautological unused variable and the active check only tests edge-sequence prefix structure. The separate Q8 arithmetic validator is the relevant empirical support for numeric score non-increase. Do not cite 9,507 as an independent numeric KEY-MON proof.

## 5. O1–O8 status matrix

| Obligation | Current audit classification | Evidence / blocker |
|---|---|---|
| **O1 — Solver soundness** | **EMPIRICALLY SUPPORTED** | RDCE operator tests, 16 explicit UNSAT sites, UNKNOWN fallback/inventory, Kimi regression tests. No theorem-prover proof; actual universal soundness and all operator edge cases remain open. |
| **O2 — Scope reset** | **CONDITIONAL** for full implementation correspondence | Handwritten induction and 69,560 differential instances exist. Validator does not exercise SourceIp CIDRs, concrete pivot rebound, or StaticOrigin. These aspects need direct proof-to-code/test linkage. |
| **O3 Claim 1 — Logical monotonicity** | **PROVEN** in abstract conjunction model | Classical conjunction monotonicity. This alone does not establish physical scope behavior. |
| **O3 Claim 2 — Physical model soundness** | **CONDITIONAL / PROVEN UNDER EXPLICIT ASSUMPTIONS in the written model** | Inductive argument and 40,000 generated cases; implementation correspondence depends on O1/O2 and documented transition assumptions. Not theorem-prover checked. |
| **O3 Claim 3 — RDCE implementation invariants** | **OPEN** (strict I1 proof gap) | The written proof states that completed hop slices are never mutated after their hop, but `rdce.py` rewrites `hop_allowed_cidrs[h_num]` during the later IP-resolution pass (lines 1055 and 1082). The AST inventory is 45/1/16/28 but does not establish semantics. This is a proof/invariant mismatch, not by itself a demonstrated runtime feasibility defect. |
| **O4 — Score invariance** | **EMPIRICALLY SUPPORTED for Mode A bridge design** | Bridge is post-search and returns separate annotations by inspection; no actual engine call-site source, so full integration and score invariance cannot be independently verified end-to-end. |
| **O5 — Tie-break preservation** | **EMPIRICALLY SUPPORTED for Mode A bridge design** | No search ordering fields are intentionally mutated by bridge function; underlying search/heap implementation absent, so bitwise/total-order invariance at engine integration is not certified. |
| **O6 — Search-bound admissibility** | **CONDITIONAL for documented algorithm; BLOCKED for production engine** | Zero-heuristic admissibility follows from Q8 non-increase if documented score/heap objective applies. `paths.py` is missing. The document's “unique maximal static heuristic” claim is not justified without an assumption that a probability-1 completion exists for every state; that stronger claim is OPEN. |
| **O7 — Top-K completeness** | **PROVEN UNDER EXPLICIT ASSUMPTIONS for documented algorithm; BLOCKED for production engine; Mode B CONDITIONAL** | Best-first proof and generated graph reference comparisons. Actual heap, tie-break, terminal, and pruning implementation cannot be checked without `paths.py`. Perfect Mode B oracle is model-only. |
| **O8 — UNKNOWN non-perturbation** | **EMPIRICALLY SUPPORTED for Mode A bridge design** | RDCE returns UNKNOWN conservatively and Mode A annotation design does not prune; end-to-end search integration cannot be verified without engine source. |

`PROVEN` in this matrix refers only to the stated abstract/model theorem; **no obligation has a proof-assistant machine-checked result in this environment**. See `verification/MACHINE_CHECKED_PROOFS.md`.

## 6. Kimi correction and LLM Decision Logging status

- EQUAL SourceIp connected-component fix: **EMPIRICALLY SUPPORTED** by seven regression tests and source inspection.
- Pivot rebound allowed/denied-CIDR fix: **EMPIRICALLY SUPPORTED** by six regression tests and source inspection.
- Mixed EQUAL/PIVOT ordering matrix: **OPEN**; current suite does not separately test both requested orderings and multiple independent non-singleton components.
- LLM Decision Logging: **34 tests passed** as part of the 47 targeted tests. Coverage includes schema/JSONL, deterministic records, persistence failure, budget atomicity/concurrency, rejection/fallback, secret redaction, adapter isolation, and prune rejection while Mode B is disabled. Source/tests keep this concern separate from the engine/evaluator; no external gateway credentials were changed.

## 7. Security and artifact hygiene

A heuristic scan of the reconstructed source tree found:

- No `.env` / `.env.*` files.
- No PEM private-key headers.
- No common AWS access-key, GitHub PAT, OpenAI key, or long bearer-token patterns.
- No secret values were included in audit output.

This is a targeted pattern scan, not a guarantee that no secret of any format exists. Build/cache artifacts have been removed from the distributable workspace; original engine bytecode and package source metadata are kept in the separate evidence directory.

## 8. Mode A and Mode B

### Mode A

The CCPF bridge function `annotate_paths_feasibility` is documented and written as a strict post-search diagnostic: it returns per-path annotations separately and states that it does not mutate paths, Q8 scores, ranking/order, eligibility or edge selection. This supports a **bridge-level passive design**.

Full Mode A readiness is **CONDITIONAL**, not certified, because the original search source and actual call site are missing. The six invariants INV-1…INV-6 cannot be independently re-established end-to-end from the supplied archives. Keep Mode A as the only active mode.

### Mode B

<badge>NOT AUTHORIZED</badge>

Mode B must remain disabled. O1/O2 proof-to-code correspondence, O3 soundness/monotonicity under complete transition semantics, O4/O5/O8 implementation guarantees, O6 production bound admissibility, O7 production top-K completeness, machine-checked proofs, independent formal review, and explicit researcher authorization are not all satisfied. The perfect-oracle simulation is not authorization evidence.

## 9. Next required research action

**Recover the authoritative original ARF-RT engine source package—especially `arf_rt/engine/paths.py` and its 14 companion engine modules—from the original repository release/artifact or a trusted source copy.** Preserve its provenance and hashes, then re-run O6/O7 and the six Mode A invariant checks against the real engine. Do not reconstruct production source from `.pyc`, tests or prose.

Secondary environment action: provide/install the project's declared test dependency `hypothesis` and rerun full collection plus the property-based test module. This is needed for complete test-suite evidence but does not remove the missing-engine blocker.

---

**Overall research readiness:** useful, reproducible CCPF/RDCE evidence is present, and the archive merge is complete for supplied files; production-engine correspondence and formal theorem-prover verification remain **BLOCKED/OPEN**. Publication preparation can continue, but claims must be restricted to the validated/documented model until source recovery and full-paper review are complete.
