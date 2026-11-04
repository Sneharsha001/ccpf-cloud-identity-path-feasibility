# ARF-RT Source Recovery and Search Implementation Audit

**Audit date:** 2026-11-01  
**Workspace:** `CCPF_RECONCILED_WORKSPACE`  
**Scope:** Recovery provenance, original search source, O6 bound admissibility, O7 Top-K extraction, and Mode-A integration behavior.

## 1. Executive result

The original ARF-RT Python source was recoverable from the Git object database embedded in `ARF-RT-TEMPORAL(2).zip`. No Git/GitHub command was executed. A small read-only parser decoded the archived loose and packed Git objects, recomputed each Git object ID from its canonical `type size\0payload` representation, and exported the tree referenced by the archived `temporal-context-dev` ref.

The recovered development-branch tree contains 219 tracked file entries, including all 15 `arf_rt/engine/*.py` source modules. The source for `arf_rt/engine/paths.py` has Git blob ID:

`828aff6999b70d904070ec73218f468927366cd9`

The archived local branch commit is `e95b44316376ecc57193f7e67c25fbc1e67fb1d7`. Its parent is `27edc86ba9eef4afe853654f92cb2f04fa1db074`, which matches the archived `refs/remotes/origin/temporal-context-dev` tracking ref. Both commits contain the same blob IDs for all 15 engine modules. The archived `main` ref (`3c75966c76519eafb6f308a72a81490d67c213e6`) did not contain those engine files. This identifies the recovered source as the content of the archived development branch, not the absent `main` checkout.

The working directory was reconstructed additively: 164 previously absent files from the 219-entry branch snapshot were added, and 55 paths already present in the CCPF workspace were preserved without overwrite. Among the 55 existing paths, 22 were identical to the archived branch version and 33 differed; the existing workspace versions were retained for those 33 conflicts. The resulting workspace is therefore an intentional mixed research workspace, not a byte-for-byte checkout of either branch.

`paths.py` now imports successfully with its restored package dependencies. O6/O7 can be assessed against real source, subject to the assumptions below. No production algorithm code was changed as part of recovery.

## 2. Provenance and recovery procedure

Evidence retained under `CCPF_RECONCILIATION_EVIDENCE/`:

- `git_commit_snapshot_temporal_context_dev/` — exported 219-file commit tree.
- `git_commit_snapshot_report.json` — archived refs, commit/tree IDs, engine blob IDs and object-resolution details.
- `git_commit_snapshot_filelist.txt` — tree file listing.
- `git_object_recovery/arf_rt/engine/` — recovered engine source copies.
- `dev_branch_merge_report.json` — additive workspace merge manifest, including SHA-256 hashes for new files.
- `recover_git_objects.py` — source of the read-only object parser.

For a Git object with type `blob`, the parser checked:

`SHA1(b"blob " + decimal_byte_length + b"\\0" + raw_payload) == archived_object_id`

The same canonical Git object-ID check was applied while decoding the commit/tree/blob object graph. This is integrity/provenance evidence against the contents of the uploaded archive; it is not a cryptographic signature from a repository host and does not prove that the archived branch was the branch used in any external publication.

The 15 source modules recovered under `arf_rt/engine/` are:

- `__init__.py`
- `belief.py`
- `constraints.py`
- `correlation.py`
- `decay.py`
- `episode.py`
- `eval.py`
- `executor.py`
- `feature_schema_registry.py`
- `paths.py`
- `planner.py`
- `snapshot.py`
- `templates.py`
- `updater.py`
- `whatif.py`

An additional 28 missing base-package modules and supporting files were restored from the same tree, including `arf_rt/config.py`, `arf_rt/util/canon.py`, the adapters, models, storage and original tests/fixtures. This was necessary for the source to import and for the original baseline suite to execute.

## 3. Actual `search_top_k()` behavior

The audited source is `arf_rt/engine/paths.py`.

1. Lines 49–64 load the objective and compute correlation if the caller did not provide a precomputed correlation object.
2. Lines 88–114 read edges in `edge_id COLLATE BINARY` order and compute each edge's Q8 probability with `edge_p_q8`.
3. Lines 116–133 resolve the path's p-worst and p-best representative probabilities through the correlation result.
4. Lines 149–161 push one root state per sorted start node. Each root has `p_worst_q8 = Q8`, path length 0 and an empty sequence string.
5. Lines 163–184 pop best-first states. A target is terminal only when path length is greater than zero; the path is recorded and is not expanded further.
6. Lines 186–207 prevent a repeated node and perform the optional CCPF candidate-hop audit. The RDCE return value is ignored; an exception is caught. The source explicitly says every candidate continues to baseline expansion and heap insertion.
7. Lines 209–228 update p-worst/p-best scores. A previously unseen p-worst signature multiplies by its representative edge probability; an already-seen signature contributes the neutral Q8 factor.
8. Lines 230–244 push the extension with heap prefix `(-new_pw_q8, plen + 1, canonical_json(new_edges), ...)`.
9. The loop ends after `k` target pops or an empty heap.

The effective complete-path rank key is therefore:

`(-p_worst_q8, path_length, canonical_json(edge_id_sequence))`

The implementation tracks `p_best_q8` for returned metadata, but it is not part of the heap priority. The CCPF verdict is not part of the key.

### Candidate domain

For this proof, the eligible set consists of positive-length paths that:

- start at a configured start node;
- follow directed edges present in the `edges` table;
- do not repeat a node;
- have length no greater than the objective's `max_depth`;
- first reach a configured target at their final node (a positive-length target-reaching state is terminal and is not expanded).

A root state at length zero is not itself treated as a terminal candidate, even if a configured start node also belongs to the target set, because the implementation tests `plen > 0`.

## 4. Q8 extension bound (O6 production-source correspondence)

Let `Q = 100,000,000`. For integer inputs `alpha_i, beta_i` with `alpha_i >= 0`, `beta_i >= 0`, and `alpha_i + beta_i > 0`, `edge_p_q8` returns:

`ep = floor(alpha_i * Q / (alpha_i + beta_i))`.

Since `alpha_i <= alpha_i + beta_i`, it follows that `0 <= ep <= Q`.

For `0 <= p <= Q`, `grouped_product_q8(p, ep) = floor(p * ep / Q) <= p`.

If the current path already contains the relevant `p_worst_sig`, the implementation does not multiply again; the effective factor is `Q`, and `floor(p * Q / Q) = p`. Otherwise, it multiplies by the representative edge probability, which is in `[0,Q]` because it is computed through the same `edge_p_q8` function. Thus every actual p-worst extension satisfies:

`p_worst_partial_q8(child) <= p_worst_partial_q8(parent)`.

This establishes that the current partial p-worst score is an **upper bound for maximization** on every completion of that prefix. Equivalently, its negation is a lower bound under the dual minimization view. The production algorithm does not calculate an explicit `h(S)` or `actual_cost(S')`; those were explanatory symbols in the earlier A*-style write-up, not variables in `paths.py`. The real implemented bound is `p_worst_partial_q8` itself.

### Assumptions / domain restrictions

- All edge rows fetched for the search have integer, nonnegative `alpha_i`/`beta_i` and nonzero sum. The `EdgeInput` model checks nonnegativity, but zero-plus-zero is not rejected there; `edge_p_q8` raises if the sum is zero. A valid execution of the search therefore needs this stronger condition for every row it processes.
- A caller-supplied `correlation` object, if provided, must correspond to the same edge set and representative probabilities for the current search. If omitted, the source computes it from the connection before expansion.
- The graph/objective snapshot used by a search call is treated as fixed for the duration of the call.
- The graph is finite; `max_depth` and `k` are positive, as required by `ObjectiveInput`.

The arithmetic lemma is a mathematical proof from the implementation's integer formulas. The executable Q8 script is additional finite empirical validation, not a proof by exhaustive enumeration over every integer input.

## 5. Top-K completeness (O7 production-source correspondence)

Define `R(P) = (-p_worst_q8(P), |P|, canonical_json(edge_ids(P)))` for eligible terminal paths. The source uses the same tuple components, in the same order, as the first three heap tuple fields.

**Prefix lemma.** For every eligible path `P` and every proper prefix `S` before its first target-reaching endpoint, `S` is generated by the search if the search continues far enough to pop its ancestors. Its score satisfies `p(S) >= p(P)` by the Q8 extension bound, and its length satisfies `|S| < |P|`. Therefore its heap key is strictly earlier than `P`'s terminal key: if the score bound is strict, the primary component decides; if the scores are equal, the shorter prefix length decides. No property of `canonical_json(S)` being a string prefix of `canonical_json(P)` is required (in general, that string-prefix assertion is false because JSON array closing brackets and commas intervene).

**Extraction theorem.** Suppose a terminal candidate `P` is popped. If an unreturned eligible candidate `Q` ranked earlier than `P` existed, one of Q's proper prefixes would have a heap key earlier than `P` by the prefix lemma. Since each such prefix is simple, nonterminal and within the depth limit, its ancestors expand it and it remains eligible for heap expansion. The best-first heap would therefore pop that prefix, continue generating the next prefix, and ultimately generate `Q` before popping `P`, a contradiction. Consequently, every terminal pop is the minimum-ranked not-yet-returned eligible path. By induction, stopping after `k` terminal pops returns exactly the first `k` eligible paths in rank order; if fewer than `k` exist, the heap exhausts and returns all of them.

This is a proof for the recovered implementation under the assumptions above. It is not a proof that Mode B pruning is safe. The O7 Mode-B argument still depends on C1–C5, especially O1 solver soundness and O3 physical/implementation monotonicity, and those gates are not all closed.

## 6. CCPF Mode A call-site audit

The source supports the following limited conclusions:

- `search_top_k()` optionally initializes the bridge when `ccpf_guard` is enabled (lines 66–81).
- Each candidate-edge hook is invoked before baseline score calculation (lines 194–205). Its returned `PathEvaluationResult` is not assigned to a branch condition or score. Exceptions are caught, then the candidate proceeds (lines 204–207).
- The heap push and ranking fields are computed from baseline edge/correlation data only (lines 209–244).
- In `search_and_store_top_k()`, all baseline paths are searched and stored, and the transaction is committed at line 309 before optional full-path annotation begins at lines 311–334.
- The full-path annotation function documents non-mutation/no score or ordering changes and does not control which paths are searched or stored.

This is source-level support for the **Mode A control-flow property** that CCPF verdicts do not prune or rescore paths. It is not a formal proof of all six end-to-end invariants under arbitrary adversarial Python callbacks or sink implementations. It assumes normal bridge behavior and an append-only diagnostic sink. Mode B is not active and no pruning path was implemented or enabled in this continuation.

## 7. Validation executed after source recovery

Commands and results in the active workspace:

- `python -m pytest -q tests/unit/test_paths.py tests/golden/test_golden_topk.py tests/unit/test_correlation.py tests/integration/test_ccpf_bridge.py tests/integration/test_post_search_annotation.py tests/research/test_rdce.py tests/research/test_equal_linkage.py tests/research/test_pivot_monotonicity.py` — **137 passed**.
- `python verification/proof_validation/validate_o7_actual_search.py` — **400 generated graphs, 400 compared, 2,111 eligible paths enumerated, 398 graphs with linked constraint groups, maximum 43 eligible paths in one graph, 38 zero-Q8 paths in the returned Top-K, 0 mismatching graphs**.
- `python verification/proof_validation/check_q8_monotonicity.py` — **139,995,988 pairs checked, zero monotonicity violations; 10 million dedup identity samples passed; underflow case `(1000,1000)->0` confirmed as a score of zero rather than an UNSAT verdict**.
- Original branch baseline, run from the isolated archived snapshot: `python -m pytest tests/unit -q` — **625 passed**; `python -m pytest tests/golden -q --durations=20` — **250 passed**. These are two separately completed runs, 875 distinct tests total.

The active merged workspace full collection reports 1,636 tests but cannot collect the Hypothesis property-based module because `hypothesis` is absent. The merged full-suite execution did not complete within the five-minute limit and disclosed failures; it is not a passing full-suite result. One isolated failure is a schema/fixture mismatch: `tests/golden/test_masscap_diamond.py` routes a CCPF path-format fixture (`scenario_id`, `paths`) through the original ARF-RT seed loader, which expects `nodes`, `edges`, and `objectives`. The test has not been altered or weakened.

## 8. Status and limitations

- Original engine source recovery: **COMPLETE, provenance-checked against archived Git objects**.
- O6 partial-score upper-bound property: **PROVEN under the stated input/correlation assumptions** and source-correspondence checked.
- O7 baseline Top-K completeness: **PROVEN under the stated candidate-domain and source assumptions**; independently differential-tested on 400 generated graphs.
- O3 Claim 3 Store Integrity mismatch: **OPEN**; the RDCE's final IP-resolution pass rewrites `hop_allowed_cidrs` after hop processing. The proof invariant must be corrected to match implementation semantics or the implementation must be changed only after a specification-based defect is demonstrated.
- O7 Mode B pruning theorem: **CONDITIONAL / NOT AUTHORIZED** because O1/O3 and C1–C5 are not all proven at the required level.
- Full merged suite: **NOT COMPLETE** due missing Hypothesis dependency, timeout and the fixture/schema conflict described above.
- Machine-checked proof: **NOT CLAIMED**. No Lean, Coq, Isabelle or SMT proof was executed.

The recovered source enables an accurate audit; it does not by itself close the remaining CCPF solver, transition-semantics or Mode-B proof obligations.


## Mixed-tree fixture reconciliation and latest validation update — 2026-11-01

The recovered source branch and main CCPF archive had two incompatible files at the same fixture paths. Main-archive `diamond_scenario.json` and `primary_realistic_scenario.json` were path-summary fixtures, while the original ARF-RT seed loader expected `nodes`, `edges`, `objectives`, and `observations`. The active workspace now uses the compatible variants from recovered commit `e95b443...`. The main-archive versions and SHA-256 hashes are retained in `CCPF_RECONCILIATION_EVIDENCE/conflicting_fixture_variants/main_archive_preserved/`; dev-branch selections are retained alongside them. The change repaired four unit and ten golden fixture-loading failures without editing the loader, tests, or validation assertions.

Latest partitioned validation after the RDCE input guards: 1,131 unit, 263 golden, 185 research (Hypothesis file excluded), 36 integration, and 30 stress structural/planner tests passed in separately completed runs. Seven EIG evaluation stress tests remain incomplete, and the 20 Hypothesis-based tests were not collected because `hypothesis` is unavailable. Current collection excluding that module is 1,652 tests. Combined-suite invocations timed out, so no all-at-once suite pass is claimed.

Current source-linked search validation: O7 actual-search differential 400 graphs / 2,111 eligible paths / zero mismatches; Q8 arithmetic 139,995,988 pairs / zero violations. O2 validator: 69,560 cases / zero mismatches. O3 validator: 36,777 applicable cases from 40,000 trials attempted / zero counterexamples; 3,223 UNKNOWN prefix draws skipped. These are finite executable checks.
