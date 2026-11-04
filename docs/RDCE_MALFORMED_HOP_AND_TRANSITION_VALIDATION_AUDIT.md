# RDCE Malformed-Hop and Transition Metadata Validation Audit

**Audit date:** 2026-11-01  
**Scope:** `research/ccpf/rdce.py`, evaluator contract, and RDCE regression tests  
**Mode:** A only; diagnostic evaluator; no search pruning or score changes

## 1. Finding and rationale

The RDCE stores context in dictionaries keyed by `HopContextSpec.hop`. Before this audit, malformed hop identifiers could cause separate request-scope slices to share a dictionary key. A concrete counterexample used two hop records both numbered `1`, one requiring `aws:SourceIp` in `10.0.0.0/24` and the other requiring it in `192.168.0.0/24`. The evaluator could combine those independent REQUEST requirements and report `UNSAT`. That verdict is not justified by the supplied malformed path metadata.

The transition loop also previously skipped or failed to resolve some malformed declarations without surfacing an unsupported-input result. A declared identity derivation with no source-produced value could be silently treated as no effective binding, and unknown relation names or dangling/reversed endpoints could be ignored by the semantics that knew only supported relation types.

The contract's tri-state policy requires unsupported or malformed inputs to remain `UNKNOWN`, rather than being converted to a confident SAT or UNSAT conclusion. The following boundary checks now implement that policy for the cases listed below.

## 2. Implemented guards

### 2.1 Hop identifiers

Before building any scope map, RDCE now requires each `hop` value to be an exact Python `int` (not `bool`), positive, unique, and strictly increasing in supplied path order.

- Duplicate identifiers: `UNKNOWN / INVALID_HOP_SEQUENCE`.
- Decreasing or out-of-order identifiers: `UNKNOWN / INVALID_HOP_SEQUENCE`.
- Zero or negative identifiers: `UNKNOWN / INVALID_HOP_SEQUENCE`.
- Boolean/non-integer identifiers: `UNKNOWN / INVALID_HOP_SEQUENCE`.
- Sparse increasing identifiers are accepted. This preserves path excerpts that retain an original global hop index, including the tested isolated `hop=2` case. The guard does not require each supplied list to renumber its first element to `1` or to be contiguous.

The guard runs before any hop store is allocated or populated. It therefore prevents invalid keys from aliasing two otherwise distinct hop scopes.

### 2.2 Transition metadata

Before the transition evaluator runs, each declaration must satisfy:

- `from_hop` and `to_hop` are exact integers;
- both endpoints refer to hop identifiers present in this input;
- the relation is forward (`from_hop < to_hop`);
- `relation_type` is one of `EQUAL`, `PIVOT_TRANSITION`, `IDENTITY_DERIVATION`, or `ROLE_ASSUMPTION`;
- `variable` is a non-empty string.

Violations return `UNKNOWN` with one of:

- `INVALID_TRANSITION_ENDPOINTS`
- `UNSUPPORTED_TRANSITION_TYPE`
- `MISSING_TRANSITION_VARIABLE`

After HOP context production has been evaluated, an `IDENTITY_DERIVATION` must also find a non-empty source-produced value for its declared variable. Otherwise the result is `UNKNOWN / MISSING_IDENTITY_PRODUCTION`.

### 2.3 Produced-context operation and shape validation

The `ProducedStateModification` record shape mentions `SET`, `CLEAR`, and `RESET`, but the evaluator's production ingestion currently writes `produced_state[hop][key] = value` without dispatching on `operation`. Treating a `CLEAR` or `RESET` record as a `SET` would be a silent semantic substitution. Until the contract specifies the value/lifetime behavior of those operations and RDCE implements it, the evaluator now supports `SET` only and returns `UNKNOWN / UNSUPPORTED_PRODUCED_OPERATION` for `CLEAR`, `RESET`, and other operation values.

The same preflight requires a non-empty string key and a string value. Malformed records return `UNKNOWN / INVALID_PRODUCED_CONTEXT_KEY` or `UNKNOWN / INVALID_PRODUCED_CONTEXT_VALUE`; they are not passed into state maps.

This is a conservative supported-domain boundary, not an implementation of `CLEAR`/`RESET`. The path-level integration design's TR-2 description of `RESET` remains a design requirement, not a claim that RDCE presently performs it.

### 2.4 Intentionally preserved pivot behavior

A `PIVOT_TRANSITION` with no concrete produced rebound origin is **not** changed by this audit. The existing regression `test_pivot_without_produced_rebound_keeps_free_variable_semantics` explicitly specifies that the target hop retains a free REQUEST-scope variable and that its local CIDR predicates remain evaluable. Reclassifying this as malformed would contradict the current tests and implemented contract interpretation. No pivot semantics were changed.

## 3. Regression coverage

New/updated regression coverage in `tests/research/test_rdce.py` exercises:

- duplicate hop numbers;
- out-of-order hop numbers;
- non-integer / Boolean hop numbers;
- zero hop number;
- an isolated sparse hop with original positive index `2` remains accepted;
- absent, dangling, and backwards transition endpoints;
- unsupported transition relation type;
- identity derivation without a corresponding source-produced value;
- unsupported CLEAR/RESET/unknown produced operations;
- empty produced-context key;
- non-string produced-context value.

The full research test partition passes: **185 passed** after the produced-context guards. The RDCE-specific test file passes **62 passed**. The exact research command is:

```bash
python -m pytest -q tests/research --ignore=tests/research/test_rdce_property_based.py
```

## 4. Structural return audit

Executed:

```bash
python verification/proof_validation/check_rdce_return_inventory.py
```

Current AST result:

| Return class | Count |
|---|---:|
| SAT | 1 |
| UNSAT | 16 |
| UNKNOWN | 36 |
| **Total** | **53** |

The checker reported zero structural check failures, and confirmed the exception trap returns UNKNOWN. The inventory script checks return-site structure and rationale-field presence. It does **not** prove the semantic soundness of all UNSAT branches or prove that the supported fragment is complete.

This supersedes older proof-document counts of 45 returns (1 SAT, 16 UNSAT, 28 UNKNOWN), the interim 46-return count, and the subsequent 50-return count before produced-context boundary checks. Those counts predate the latest boundary-validation branches.

## 5. Reproduced differential evidence

### O2 scope-reset differential

```bash
python verification/proof_validation/validate_o2_scope_reset.py
```

- 69,560 instances evaluated;
- 59,842 RDCE UNSAT;
- 9,718 RDCE SAT;
- 0 unexpected UNKNOWN;
- 0 reference-model mismatches.

This validator exercises its declared string/Boolean scope battery. It uses a per-hop `aws:UserAgent` REQUEST string; it is not a direct SourceIp/CIDR or concrete pivot-produced-IP proof. Its result is empirical support for the tested model, not a universal proof of every O2 transition case.

### O3 prefix-extension differential

```bash
python verification/proof_validation/validate_o3_monotonicity.py
```

- 40,000 random prefix/extension trials attempted;
- 36,777 applicable instances checked;
- 11,781 UNSAT prefixes exercised;
- 24,996 SAT prefixes exercised;
- 3,223 draws returned UNKNOWN before extension and were skipped as outside the validator's applicable Safe-Fragment domain;
- 0 counterexamples.

The accurate executed count is **36,777 applicable cases**, not 40,000 successful evaluations. The checker is seeded and finite. It provides empirical evidence for its generator and Safe-Fragment assumptions; it does not establish a universal theorem.

## 6. Current proof classification

- The hop/transition boundary guards are **implemented and regression-tested**.
- The differential validators are **EMPIRICALLY SUPPORTED** for their explicit generated domains.
- The RDCE return inventory is **MACHINE-VERIFIED source-structure evidence**, not a semantic proof assistant result.
- O3 Claim 3 remains **OPEN**. Revised I1-P is a phase-aware handwritten source argument under stated assumptions. I2 (semantic store monotonicity), I3 (UNSAT soundness across every return), and I4 (UNKNOWN conservativeness across every unsupported/malformed case) still require a complete source-level audit and independent review.
- No Lean, Coq, Isabelle, or SMT theorem-prover proof was executed.

## 7. Scope and non-effects

The production ARF-RT search implementation (`arf_rt/engine/paths.py`) was not modified. No Bayesian score, Q8 calculation, candidate order, Top-K ranking, path identifier, or tie-break was changed. No pruning path was added. Mode B remains disabled and unauthorized.

## 8. Open semantic questions

The boundary checks do not settle these separate contract questions:

1. The evaluator now rejects `CLEAR` and `RESET` as UNKNOWN; their exact semantics, scope targets, and value requirements must be added to the normative evaluator contract before implementing them.
2. `IDENTITY_DERIVATION` checks the existence of a source-produced value and the generic produced-value preflight requires a string, but the exact key/value grammar for each derived context type still needs a formal domain statement.
3. CIDR pivot production currently accepts values parsed by the IP helper. Whether a pivot-produced network must be a concrete host address or may denote a network requires explicit contract language before tightening validation.

These questions remain OPEN and must not be resolved by guessing.


## 9. Formal-tool availability

The current environment has no `lean`, `coqc`, `isabelle`, `z3`, `cvc5`, or `why3` executable, and no Python `z3` package. The Python AST return checker and finite differential validators are therefore not accompanied by a theorem-prover proof in this run. The Python `hypothesis` package is also unavailable, so the 20 property-based tests remain unexecuted.
