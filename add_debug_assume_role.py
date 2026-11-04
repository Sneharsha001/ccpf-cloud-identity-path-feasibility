with open('research/ccpf/rdce.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''                    if not is_role_assumption_transition:
                        # Standard action continuation: carry principal keys, session keys, and session bools
                        hop_principal_keys[hop_num] = {
                            k: v for k, v in hop_principal_keys[prev_hop_num].items()
                        }
                        hop_session_keys[hop_num] = {
                            k: v for k, v in hop_session_keys[prev_hop_num].items()
                        }
                        hop_session_bool_domains[hop_num] = {
                            k: v for k, v in hop_session_bool_domains[prev_hop_num].items()
                        }
                    else:
                        # AssumeRole transition boundary:
                        # Caller session state (MFA, session keys) resets to fresh session
                        hop_session_keys[hop_num] = {}
                        hop_session_bool_domains[hop_num] = {}
                        # Caller principal keys reset (do not survive boundary)
                        hop_principal_keys[hop_num] = {}

                        # Target role attached tags produced in AssumeRole hop become initial principal keys on hop_num
                        for p_key, p_val in produced_state.get(prev_hop_num, {}).items():
                            if p_key.startswith("aws:PrincipalTag/") and isinstance(p_val, str):
                                hop_principal_keys[hop_num][p_key] = make_present(p_val)'''

new = '''                    if not is_role_assumption_transition:
                        # Standard action continuation: carry principal keys, session keys, and session bools
                        hop_principal_keys[hop_num] = {
                            k: v for k, v in hop_principal_keys[prev_hop_num].items()
                        }
                        hop_session_keys[hop_num] = {
                            k: v for k, v in hop_session_keys[prev_hop_num].items()
                        }
                        hop_session_bool_domains[hop_num] = {
                            k: v for k, v in hop_session_bool_domains[prev_hop_num].items()
                        }
                        print(f"DEBUG:   Standard carry-over: hop_principal_keys[{hop_num}] = {dict((k, v.state.name) for k, v in hop_principal_keys[hop_num].items())}", file=sys.stderr)
                    else:
                        # AssumeRole transition boundary:
                        print(f"DEBUG:   AssumeRole boundary detected!", file=sys.stderr)
                        print(f"DEBUG:   hop_principal_keys[{prev_hop_num}] before clear = {dict((k, v.state.name) for k, v in hop_principal_keys[prev_hop_num].items())}", file=sys.stderr)
                        print(f"DEBUG:   produced_state[{prev_hop_num}] = {produced_state.get(prev_hop_num, {})}", file=sys.stderr)
                        hop_session_keys[hop_num] = {}
                        hop_session_bool_domains[hop_num] = {}
                        # Caller principal keys reset (do not survive boundary)
                        hop_principal_keys[hop_num] = {}

                        # Target role attached tags produced in AssumeRole hop become initial principal keys on hop_num
                        for p_key, p_val in produced_state.get(prev_hop_num, {}).items():
                            if p_key.startswith("aws:PrincipalTag/") and isinstance(p_val, str):
                                hop_principal_keys[hop_num][p_key] = make_present(p_val)
                        print(f"DEBUG:   hop_principal_keys[{hop_num}] after restore = {dict((k, v.state.name) for k, v in hop_principal_keys[hop_num].items())}", file=sys.stderr)'''

if old in content:
    content = content.replace(old, new)
    with open('research/ccpf/rdce.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS: Added debug prints to AssumeRole boundary')
else:
    print('NOT FOUND: AssumeRole boundary')
    # Find similar text
    idx = content.find('Standard action continuation')
    if idx >= 0:
        print('Found at:', idx)
        print(repr(content[idx:idx+300]))