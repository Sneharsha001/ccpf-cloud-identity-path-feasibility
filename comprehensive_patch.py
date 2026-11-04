with open('research/ccpf/rdce.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Fix _apply_key_reset signature
old1 = '''def _apply_key_reset(
        self,
        hop_num: int,
        key: str,
        scope: ContextScope,
        initializer_source: InitializerSource,
        generation: int,
        provenance: Dict[str, Any],
        diag: Dict[str, Any],
        hop_idx: int,
        start_time: float,
    ) -> Optional[PathEvaluationResult]:'''

new1 = '''def _apply_key_reset(
        self,
        hop_num: int,
        key: str,
        scope: ContextScope,
        initializer_source: InitializerSource,
        generation: int,
        provenance: Dict[str, Any],
        diag: Dict[str, Any],
        hop_idx: int,
        start_time: float,
        reset_session_keys: Dict[int, Dict[str, str]],
    ) -> Optional[PathEvaluationResult]:'''

if old1 in content:
    content = content.replace(old1, new1)
    print('1. Updated _apply_key_reset signature')
else:
    print('1. ERROR: Could not find _apply_key_reset signature')

# 2. Fix _apply_scope_reset signature
old2 = '''def _apply_scope_reset(
        self,
        hop_num: int,
        scope: ContextScope,
        initializer_source: InitializerSource,
        generation: int,
        provenance: Dict[str, Any],
        diag: Dict[str, Any],
        hop_idx: int,
        start_time: float,
    ) -> Optional[PathEvaluationResult]:'''

new2 = '''def _apply_scope_reset(
        self,
        hop_num: int,
        scope: ContextScope,
        initializer_source: InitializerSource,
        generation: int,
        provenance: Dict[str, Any],
        diag: Dict[str, Any],
        hop_idx: int,
        start_time: float,
        reset_session_keys: Dict[int, Dict[str, str]],
    ) -> Optional[PathEvaluationResult]:'''

if old2 in content:
    content = content.replace(old2, new2)
    print('2. Updated _apply_scope_reset signature')
else:
    print('2. ERROR: Could not find _apply_scope_reset signature')

# 3. Update _apply_key_reset to track session keys
old3 = '''        if initializer_value is not None and isinstance(initializer_value, str):
            # Initialize with the provided value - new generation
            store[key] = make_present(initializer_value)
            # Record generation info in diag
            if "reset_generations" not in diag:
                diag["reset_generations"] = {}
            diag["reset_generations"][f"hop_{hop_num}_{key}"] = {
                "generation": generation,
                "initializer_source": initializer_source.value,
                "provenance": provenance,
                "is_reset": True,
            }
        else:'''

new3 = '''        if initializer_value is not None and isinstance(initializer_value, str):
            # Initialize with the provided value - new generation
            store[key] = make_present(initializer_value)
            # Record generation info in diag
            if "reset_generations" not in diag:
                diag["reset_generations"] = {}
            diag["reset_generations"][f"hop_{hop_num}_{key}"] = {
                "generation": generation,
                "initializer_source": initializer_source.value,
                "provenance": provenance,
                "is_reset": True,
            }
            # Track RESET session keys for AssumeRole boundary carry-over
            if scope == ContextScope.SESSION:
                if hop_num not in reset_session_keys:
                    reset_session_keys[hop_num] = {}
                reset_session_keys[hop_num][key] = initializer_value
        else:'''

if old3 in content:
    content = content.replace(old3, new3)
    print('3. Updated _apply_key_reset to track session keys')
else:
    print('3. ERROR: Could not find _apply_key_reset body')

# 4. Fix _apply_scope_reset to pass reset_session_keys
old4 = '''            result = self._apply_key_reset(
                hop_num=hop_num,
                key=key,
                scope=scope,
                initializer_source=initializer_source,
                generation=generation,
                provenance=provenance,
                diag=diag,
                hop_idx=hop_idx,
                start_time=start_time,
            )'''

new4 = '''            result = self._apply_key_reset(
                hop_num=hop_num,
                key=key,
                scope=scope,
                initializer_source=initializer_source,
                generation=generation,
                provenance=provenance,
                diag=diag,
                hop_idx=hop_idx,
                start_time=start_time,
                reset_session_keys=reset_session_keys,
            )'''

if old4 in content:
    content = content.replace(old4, new4)
    print('4. Updated _apply_scope_reset call')
else:
    print('4. ERROR: Could not find _apply_scope_reset call')

with open('research/ccpf/rdce.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('All patches applied')