with open('research/ccpf/rdce.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add minimal debug to RESET processing
old = '''                    elif operation == "RESET":
                        # RESET establishes a new generation for the targeted context
                        # This must be integrated at the correct transition position per §3.2
                        # Validation was done earlier; here we apply the state transition
                        scope_val = prod.scope if hasattr(prod, 'scope') and prod.scope else ContextScope.UNKNOWN
                        reset_metadata = prod.attributes.get("reset_metadata") if prod.attributes else None
                        
                        if not reset_metadata:
                            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                            return PathEvaluationResult(
                                path_id=input_data.path_id,
                                status=FeasibilityStatus.UNKNOWN,
                                unknown_rationale=(
                                    f"RESET operation missing reset_metadata: hop {hop_num}, key {key}"
                                ),
                                evaluated_hops=hop_idx,
                                solver_duration_ms=elapsed_ms,
                                diagnostic_metadata=diag,
                            )
                        
                        # Apply RESET based on target type
                        if reset_metadata.target_type == TargetType.KEY:
                            self._apply_key_reset(
                                hop_num=hop_num,
                                key=key,
                                scope=scope_val,
                                initializer_source=reset_metadata.initializer_source,
                                generation=reset_metadata.generation_boundary,
                                provenance=reset_metadata.provenance,
                                diag=diag,
                                hop_idx=hop_idx,
                                start_time=start_time,
                            )'''

new = '''                    elif operation == "RESET":
                        import sys
                        print(f"DEBUG RESET START: hop={hop_num}, prod.key={prod.key}, prod.op={prod.operation}, scope_val={prod.scope if hasattr(prod, 'scope') else 'UNKNOWN'}", file=sys.stderr)
                        # RESET establishes a new generation for the targeted context
                        # This must be integrated at the correct transition position per §3.2
                        # Validation was done earlier; here we apply the state transition
                        scope_val = prod.scope if hasattr(prod, 'scope') and prod.scope else ContextScope.UNKNOWN
                        reset_metadata = prod.attributes.get("reset_metadata") if prod.attributes else None
                        
                        if not reset_metadata:
                            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                            return PathEvaluationResult(
                                path_id=input_data.path_id,
                                status=FeasibilityStatus.UNKNOWN,
                                unknown_rationale=(
                                    f"RESET operation missing reset_metadata: hop {hop_num}, key {key}"
                                ),
                                evaluated_hops=hop_idx,
                                solver_duration_ms=elapsed_ms,
                                diagnostic_metadata=diag,
                            )
                        
                        import sys
                        print(f"DEBUG RESET META: target_type={reset_metadata.target_type}, target_key={reset_metadata.target_key}, target_scope={reset_metadata.target_scope}, init={reset_metadata.initializer_source}, gen={reset_metadata.generation_boundary}, prov={reset_metadata.provenance}", file=sys.stderr)
                        
                        # Apply RESET based on target type
                        if reset_metadata.target_type == TargetType.KEY:
                            result = self._apply_key_reset(
                                hop_num=hop_num,
                                key=reset_metadata.target_key,
                                scope=reset_metadata.target_scope,
                                initializer_source=reset_metadata.initializer_source,
                                generation=reset_metadata.generation_boundary,
                                provenance=reset_metadata.provenance,
                                diag=diag,
                                hop_idx=hop_idx,
                                start_time=start_time,
                                reset_session_keys=reset_session_keys,
                            )
                            if result:
                                return result
                        elif reset_metadata.target_type == TargetType.SCOPE:
                            result = self._apply_scope_reset(
                                hop_num=hop_num,
                                scope=reset_metadata.target_scope,
                                initializer_source=reset_metadata.initializer_source,
                                generation=reset_metadata.generation_boundary,
                                provenance=reset_metadata.provenance,
                                diag=diag,
                                hop_idx=hop_idx,
                                start_time=start_time,
                                reset_session_keys=reset_session_keys,
                            )
                            if result:
                                return result
                        else:
                            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                            return PathEvaluationResult(
                                path_id=input_data.path_id,
                                status=FeasibilityStatus.UNKNOWN,
                                unknown_rationale=(
                                    f"Unknown RESET target_type: {reset_metadata.target_type}"
                                ),
                                evaluated_hops=hop_idx,
                                solver_duration_ms=elapsed_ms,
                                diagnostic_metadata=diag,
                            )'''

if old in content:
    content = content.replace(old, new)
    with open('research/ccpf/rdce.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Added minimal debug to RESET processing')
else:
    print('OLD TEXT NOT FOUND')