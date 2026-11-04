# Archive Comparison and Reconciliation Report

**Audit date:** 2026-11-01  
**Active workspace:** `/mnt/data/CCPF_RECONCILED_WORKSPACE`  
**Protected baseline:** `C:\SNEHARSHA\ANTIGRAVITY\Artifact\ARF-RT-BASELINE` — not accessed or modified.

## 1. Decision

The main project archive `ARF-RT-TEMPORAL(2).zip` is the base source. The Kimi archive supplies newer RDCE logic, newer versions of selected formal documents, and 20 Kimi-only project files after removing environment/build/cache artifacts. The reviewed LLM-decision-logging archive was used as a third comparison source; it contributes no unique implementation or test files that are not already represented in the selected Kimi tree. Its older conflicting copies were not allowed to overwrite the Kimi variants.

Both uploaded source ZIP files were left unchanged. No Git/GitHub command was run.

## 2. Archive fingerprints

| Archive | Raw ZIP entries | SHA-256 |
|---|---:|---|
| `ARF-RT-TEMPORAL(2).zip` | 4,536 | `eabac36a709b778f8a4c6339eeb43ebf9ccef970e9e77b164b89dfef67d81781` |
| `Kimi_Agent_Shared attachments(3).zip` | 502 | `c9f10d18277948f9a13def2412ae9902b7b34e3f248c198d80e931a68a55b1df` |
| `ARF-RT-TEMPORAL-LLM-decision-logging-reviewed(2).zip` | 290 | `6278c824190f43cc4e67175c972b2aabbebcc660bb61d0e5b3e80e01d54ea237` |

The 4,536 / 502 / 290 counts are raw ZIP entries, including environment and generated material. After filtering `.git`, `.venv`, `__pycache__`, `.pytest_cache`, `.hypothesis`, `.pyc` and `*.egg-info`, the main archive contributes 283 files and Kimi contributes 303. All 283 main-archive files have matching paths in Kimi: **276 shared files are byte-identical and 7 shared files differ by SHA-256**. Kimi supplies 20 additional files, for 303 selected project files in the reconciled workspace.

## 3. Shared-file content differences

The following seven shared files differed by SHA-256 after path normalization. The Kimi versions are selected in the active workspace; the corresponding main-archive versions are preserved under `CCPF_RECONCILIATION_EVIDENCE/variants/main/` and the selected Kimi versions under `.../variants/kimi/`.

| File | Difference observed | Selected source and rationale |
|---|---|---|
| `research/ccpf/rdce.py` | Kimi includes explicit pivot-rebound handling and EQUAL SourceIp connected-component logic. | **Kimi** — contains the reported pivot-denial and equality-linkage corrections, with matching regression tests. |
| `arf_rt/temporal/__init__.py` | Public package export surface differs. | **Kimi** — paired with the newer temporal/LLM feature files. |
| `docs/O1_FORMAL_SOUNDNESS_PROOF.md` | Formal-evidence addendum differs. | **Kimi** — preserves the later evidence and the explicit empirical-only classification. |
| `docs/O2_SCOPE_RESET_FORMAL_PROOF.md` | Scope-reset proof/addendum differs. | **Kimi** — paired with the newer O2 inductive-validation document. |
| `docs/O3_CLAIM2_LEMMA21_INDUCTIVE_PROOF.md` | Claim 2 proof and pivot/equality addenda differ. | **Kimi** — contains the newer correction record and transition discussion. |
| `docs/O3_MONOTONIC_UNSAT_FORMAL_PROOF.md` | O3 claim classifications/evidence differ. | **Kimi** — contains the newer claim-level summary. |
| `docs/O4_SCORE_INVARIANCE_FORMAL_PROOF.md` | Score-invariance proof addendum differs. | **Kimi** — more recent documented Mode A evidence. |

The comparison is based on file content hashes, not modification timestamps. The seven selected versions were preserved as explicit alternatives; no blind overlay was used for these conflicts.

## 4. Kimi-only project files retained (20)

- `arf_rt/adapters/llm.py`
- `arf_rt/temporal/budget.py`
- `arf_rt/temporal/decision_log.py`
- `arf_rt/temporal/guard.py`
- `runtime_cli.py`
- `docs/LLM_DECISION_LOGGING_REVIEW.md`
- `docs/O2_SCOPE_RESET_INDUCTIVE_VALIDATION.md`
- `docs/O3_CLAIM3_RDCE_STRUCTURAL_INDUCTION_PROOF.md`
- `docs/O6_SEARCH_BOUND_ADMISSIBILITY_FINAL_PROOF.md`
- `docs/O7_TOP_K_COMPLETENESS_FINAL_PROOF.md`
- `docs/O7_TOP_K_CONDITIONS_C1_C5_AUDIT.md`
- `docs/RESEARCH_CONTINUATION_BASELINE.md`
- `tests/research/test_equal_linkage.py`
- `tests/research/test_pivot_monotonicity.py`
- `tests/unit/test_decision_log.py`
- `verification/proof_validation/check_q8_monotonicity.py`
- `verification/proof_validation/check_rdce_return_inventory.py`
- `verification/proof_validation/validate_o2_scope_reset.py`
- `verification/proof_validation/validate_o3_monotonicity.py`
- `verification/proof_validation/validate_o7_topk.py`

## 5. Reviewed archive reconciliation

The reviewed archive's distinct RDCE and formal-document versions are older than the selected Kimi variants for the seven conflicts. Its LLM decision-logging implementation is represented in the Kimi archive and selected workspace. No reviewed-only production or test file was identified. The reviewed versions of `LLM_DECISION_LOGGING_REVIEW.md`, O1/O2/O3 Claim 2/O3 monotonicity/O4, and RDCE were retained as comparison evidence, not selected over the Kimi versions.

## 6. Missing original ARF-RT source

The project package metadata (`arf_rt.egg-info/SOURCES.txt`, retained under `CCPF_RECONCILIATION_EVIDENCE/metadata/`) lists 15 `arf_rt/engine/*.py` source modules, including:

- `arf_rt/engine/paths.py`
- `belief.py`, `constraints.py`, `correlation.py`, `decay.py`, `episode.py`, `eval.py`, `executor.py`, `feature_schema_registry.py`, `planner.py`, `snapshot.py`, `templates.py`, `updater.py`, `whatif.py`, and `__init__.py`.

None of those `.py` source files exists in the main, Kimi, or reviewed archive's clean source tree. The main archive does contain 15 CPython 3.12 `.pyc` files for the engine package. They are preserved separately under `CCPF_RECONCILIATION_EVIDENCE/bytecode/arf_rt/engine/`; they were **not** placed into the active source tree or treated as source. The current environment is CPython 3.13.5, so this bytecode is not directly executable/disassemblable by the current interpreter. No compatible decompiler was available.

Also absent from the archive root are a normal source dependency manifest such as `pyproject.toml`, `setup.py`, or `requirements*.txt`. The retained package metadata reports Python `>=3.10`, runtime dependency `pydantic>=2.0`, and optional dev dependency `pytest>=7.0`.

**Impact:** the RDCE/CCPF and bridge layers can be audited and tested, but production path-search semantics, heap ordering, ranking, terminal handling, and the bridge's call-site integration cannot be independently re-verified. O6/O7 are therefore proven only for their documented/reference algorithm, not yet transferred to the actual shipped engine implementation.

## 7. Workspace construction

`/mnt/data/CCPF_RECONCILED_WORKSPACE` is the single writable workspace. It contains the clean 303-file source merge plus five new audit deliverables, for 308 distributable files in total. The workspace does not contain `.git`, `.venv`, `.hypothesis`, bytecode caches, or the protected baseline. Comparison variants, archive hashes, original engine bytecode and package metadata are kept separately in `/mnt/data/CCPF_RECONCILIATION_EVIDENCE`.

A SHA-256 manifest of selected workspace files and the conflict variants is stored at `CCPF_RECONCILIATION_EVIDENCE/manifest.json`.

---

**Reconciliation classification:** COMPLETE for the files supplied in the three archives; **BLOCKED** for a complete original ARF-RT source reconstruction pending authoritative recovery of the 15 engine source modules.


## Source-tree recovery and fixture-schema reconciliation — 2026-11-01

The main archive's embedded object database yielded the exact archived `temporal-context-dev` source tree at commit `e95b44316376ecc57193f7e67c25fbc1e67fb1d7`. The source tree has 219 tracked blobs/files; 164 previously missing paths were restored and 55 paths already present in the active CCPF workspace were preserved rather than overwritten. This restored `arf_rt/engine/paths.py` and the complete 15-module engine directory, along with missing base-package modules and tests.

Two fixtures had cross-generation schema conflicts. The main-archive versions of `tests/fixtures/diamond_scenario.json` and `tests/fixtures/primary_realistic_scenario.json` were path-summary JSON, not original ARF-RT seed input. The selected dev-branch versions match the baseline seed loader's `nodes`/`edges`/`objectives`/`observations` schema. The main-archive variants and both SHA-256 values are preserved under `CCPF_RECONCILIATION_EVIDENCE/conflicting_fixture_variants/`. This restored test compatibility without modifying tests, assertions, or the loader.

No Git commands were executed; object recovery and hash validation were performed directly against archived object data. See `ARF_RT_SOURCE_RECOVERY_AND_SEARCH_AUDIT.md` for commit/tree provenance.
