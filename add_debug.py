with open('research/ccpf/rdce.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''            # 3. Iterate through hops sequentially
            iteration_count = 0
            for hop_idx, hop in enumerate(input_data.hops, start=1):
                hop_num = hop.hop
                hop_principal_keys[hop_num] = {}
                hop_session_keys[hop_num] = {}
                hop_config_keys[hop_num] = {}
                hop_request_keys[hop_num] = {}
                hop_session_bool_domains[hop_num] = {}
                hop_null_assertions[hop_num] = {}
                produced_state[hop_num] = {}
                produced_attrs[hop_num] = {}

                # Carry-over / scope reset from previous hop
                if hop_idx > 1:
                    prev_hop = input_data.hops[hop_idx - 2]
                    prev_hop_num = prev_hop.hop

                    # Determine if transition entering hop_num was an AssumeRole boundary
                    is_role_assumption_transition = (
                        prev_hop.edge_type == "sts:AssumeRole"
                        or any(
                            t.from_hop == prev_hop_num
                            and t.to_hop == hop_num
                            and t.relation_type in ("IDENTITY_DERIVATION", "ROLE_ASSUMPTION")
                            for t in input_data.transition_constraints
                        )
                    )

                    if not is_role_assumption_transition:
                        # Standard action continuation: carry principal keys, session keys, and session bools
                        hop_principal_keys[hop_num] = {
                            k: v for k, v in hop_principal_keys[prev_hop_num].items()
                        }'''

new = '''            # 3. Iterate through hops sequentially
            iteration_count = 0
            for hop_idx, hop in enumerate(input_data.hops, start=1):
                hop_num = hop.hop
                hop_principal_keys[hop_num] = {}
                hop_session_keys[hop_num] = {}
                hop_config_keys[hop_num] = {}
                hop_request_keys[hop_num] = {}
                hop_session_bool_domains[hop_num] = {}
                hop_null_assertions[hop_num] = {}
                produced_state[hop_num] = {}
                produced_attrs[hop_num] = {}

                # DEBUG
                import sys
                print(f"DEBUG: Starting hop {hop_num} (edge_type={hop.edge_type})", file=sys.stderr)
                print(f"DEBUG:   produced_context: {[(p.operation, p.key, p.value, p.scope) for p in hop.produced_context]}", file=sys.stderr)
                print(f"DEBUG:   required_context: {[(p.key, p.operator, p.values, p.scope) for p in hop.required_context]}", file=sys.stderr)

                # Carry-over / scope reset from previous hop
                if hop_idx > 1:
                    prev_hop = input_data.hops[hop_idx - 2]
                    prev_hop_num = prev_hop.hop

                    # Determine if transition entering hop_num was an AssumeRole boundary
                    is_role_assumption_transition = (
                        prev_hop.edge_type == "sts:AssumeRole"
                        or any(
                            t.from_hop == prev_hop_num
                            and t.to_hop == hop_num
                            and t.relation_type in ("IDENTITY_DERIVATION", "ROLE_ASSUMPTION")
                            for t in input_data.transition_constraints
                        )
                    )
                    print(f"DEBUG:   hop_idx={hop_idx}, prev_hop_num={prev_hop_num}, is_role_assumption_transition={is_role_assumption_transition}", file=sys.stderr)
                    print(f"DEBUG:   prev_hop edge_type={prev_hop.edge_type}", file=sys.stderr)

                    if not is_role_assumption_transition:
                        # Standard action continuation: carry principal keys, session keys, and session bools
                        hop_principal_keys[hop_num] = {
                            k: v for k, v in hop_principal_keys[prev_hop_num].items()
                        }'''

if old in content:
    content = content.replace(old, new)
    with open('research/ccpf/rdce.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS: Added debug prints to carry-over logic')
else:
    print('NOT FOUND: carry-over logic')