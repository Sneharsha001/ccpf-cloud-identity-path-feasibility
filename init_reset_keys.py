with open('research/ccpf/rdce.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add reset_session_keys initialization
old = '''            # 2. Scope bindings and state tracking per hop
            hop_allowed_cidrs: Dict[int, List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network]]] = {}
            hop_denied_cidrs: Dict[int, List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network]]] = {}

            # Three-state key storage: key -> KeyStatus
            hop_principal_keys: Dict[int, Dict[str, KeyStatus]] = {}
            hop_session_keys: Dict[int, Dict[str, KeyStatus]] = {}
            hop_config_keys: Dict[int, Dict[str, KeyStatus]] = {}
            hop_request_keys: Dict[int, Dict[str, KeyStatus]] = {}

            hop_session_bool_domains: Dict[int, Dict[str, Set[bool]]] = {}
            hop_null_assertions: Dict[int, Dict[str, bool]] = {}

            produced_state: Dict[int, Dict[str, Any]] = {}
            produced_attrs: Dict[int, Dict[str, Any]] = {}'''

new = '''            # 2. Scope bindings and state tracking per hop
            hop_allowed_cidrs: Dict[int, List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network]]] = {}
            hop_denied_cidrs: Dict[int, List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network]]] = {}

            # Three-state key storage: key -> KeyStatus
            hop_principal_keys: Dict[int, Dict[str, KeyStatus]] = {}
            hop_session_keys: Dict[int, Dict[str, KeyStatus]] = {}
            hop_config_keys: Dict[int, Dict[str, KeyStatus]] = {}
            hop_request_keys: Dict[int, Dict[str, KeyStatus]] = {}

            hop_session_bool_domains: Dict[int, Dict[str, Set[bool]]] = {}
            hop_null_assertions: Dict[int, Dict[str, bool]] = {}

            # RESET session keys tracking for AssumeRole boundary carry-over
            reset_session_keys: Dict[int, Dict[str, str]] = {}  # hop_num -> {key: value}

            produced_state: Dict[int, Dict[str, Any]] = {}
            produced_attrs: Dict[int, Dict[str, Any]] = {}'''

if old in content:
    content = content.replace(old, new)
    with open('research/ccpf/rdce.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Added reset_session_keys initialization')
else:
    print('ERROR: Could not find initialization section')