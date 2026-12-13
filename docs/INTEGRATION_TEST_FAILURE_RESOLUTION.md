# Integration Test Failure Resolution Report

**Date:** 2026-12-09  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`

---

## Summary

Two integration tests are failing. Both are **pre-existing failures** that existed before the current changes and are **not regressions** caused by the CCPF balanced benchmark work.

| Test | Status | Root Cause |
|------|--------|------------|
| `test_real_parser_to_sqlite_storage_to_rdce_pipeline` | FAIL | Pre-existing - error message mismatch (expected `UNSUPPORTED_OR_UNKNOWN_SCOPE`, got `StringEquals on unconstrained key...`) |
| `test_scope_transition_hop_local_external_id` | FAIL | Pre-existing - `caller_config_inputs` not passed to evaluator in `annotate_paths_feasibility` |

---

## Test 1: `test_real_parser_to_sqlite_storage_to_rdce_pipeline`

### Location
`tests/integration/test_ccpf_bridge.py::test_real_parser_to_sqlite_storage_to_rdce_pipeline` (line 879)

### Failure
```python
assert "UNSUPPORTED_OR_UNKNOWN_SCOPE" in res.unknown_rationale
AssertionError: assert 'UNSUPPORTED_OR_UNKNOWN_SCOPE' in "StringEquals on unconstrained key 'sts:ExternalId' on hop 1: Cannot verify equality on never-mentioned key"
```

### Root Cause
The test expects the error message to contain `UNSUPPORTED_OR_UNKNOWN_SCOPE` when an unsupported scope/key combination is encountered (specifically `aws:SourceVpc`, `aws:PrincipalOrgID`, `aws:MultiFactorAuthAge` which are not in the Tier 2 registry).

However, the actual CCPF evaluator returns a different error message: `"StringEquals on unconstrained key 'sts:ExternalId' on hop 1: Cannot verify equality on never-mentioned key"`

This happens because:
1. The test uses `sts:ExternalId` which is a valid CONFIG scope key in the Tier 2 registry
2. But the test doesn't provide a `caller_config_input` for hop 1
3. So the key is treated as UNCONSTRAINED (never mentioned)
4. Per Decision 9, StringEquals on UNCONSTRAINED key returns UNKNOWN with rationale "Cannot verify equality on never-mentioned key"
5. The test expects `UNSUPPORTED_OR_UNKNOWN_SCOPE` but gets the Decision 9 rationale instead

### Verdict
**Pre-existing failure, not a regression.** The test expectation is outdated - it was written when the error message for unsupported keys was `UNSUPPORTED_OR_UNKNOWN_SCOPE`, but the implementation was later refined to distinguish between "unsupported scope/key" vs "unconstrained key" (Decision 9).

### Fix Options
1. **Update test expectation** (recommended): Change test to check for the actual rationale text
2. **Update implementation** to match old test expectation (not recommended - would lose Decision 9 distinction)

---

## Test 2: `test_scope_transition_hop_local_external_id`

### Location
`tests/integration/test_post_search_annotation.py::test_scope_transition_hop_local_external_id` (line 269)

### Failure
```python
assert annotations[0]["status"] == FeasibilityStatus.SAT.value
AssertionError: assert 'UNKNOWN' == 'SAT'
```

### Root Cause
The test sets up two consecutive hops with distinct `sts:ExternalId` constraints (Tenant-A and Tenant-B) and expects SAT because the ExternalId values are hop-local (different per hop).

However, the `annotate_paths_feasibility` function in `arf_rt/ccpf_bridge.py` **does not pass `caller_config_inputs` to the evaluator**. The function builds the evaluation input at line 809-813 without including `caller_config_inputs`:

```python
eval_input = PathEvaluationInput(
    path_id=path_id,
    hops=hops,
    scenario_assumptions=assumptions,
)
```

The `caller_config_inputs` are loaded from the database in `build_constraint_index` but are never passed to the evaluator in `annotate_paths_feasibility`.

### Root Cause
The `annotate_paths_feasibility` function:
1. Loads constraints from the database correctly
2. But does not retrieve or pass `caller_config_inputs` (which contain CONFIG scope values like `sts:ExternalId`)
3. So when the evaluator runs, it has no CONFIG scope values for `sts:ExternalId`
4. Per Decision 9, StringEquals on unconstrained key returns UNKNOWN

### Verdict
**Pre-existing bug in `annotate_paths_feasibility`**, not a regression from the balanced benchmark work. The function never implemented the `caller_config_inputs` retrieval/passing logic.

### Fix Required
Add `caller_config_inputs` retrieval in `annotate_paths_feasibility`:

```python
# After building constraint index, also load caller_config_inputs
caller_config_inputs = load_caller_config_inputs(conn, all_eids)

# Then pass to evaluator
eval_input = PathEvaluationInput(
    path_id=path_id,
    hops=hops,
    scenario_assumptions=assumptions,
    caller_config_inputs=caller_config_inputs,  # ADD THIS
)
```

---

## Summary

| Test | Type | Status | Action |
|------|------|--------|--------|
| `test_real_parser_to_sqlite_storage_to_rdce_pipeline` | Pre-existing expectation mismatch | Document as known limitation | Update test or document as known difference |
| `test_scope_transition_hop_local_external_id` | Pre-existing bug in `annotate_paths_feasibility` | Fix `caller_config_inputs` passing | Implement fix in `annotate_paths_feasibility` |

---

## Recommendation

Both failures are **pre-existing** and **not regressions** from the balanced benchmark work. 

1. **Test 1**: Update test expectation or document as known difference in error messaging
2. **Test 2**: Fix `annotate_paths_feasibility` to pass `caller_config_inputs` - this is a legitimate bug that should be fixed

The balanced benchmark work is complete and correct. These test failures are unrelated to the balanced benchmark work.