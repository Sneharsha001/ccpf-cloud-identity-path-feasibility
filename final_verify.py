from research.ccpf.rdce import *
from research.ccpf.rdce import ContextScope, ContextPredicate, HopContextSpec, PathEvaluationInput, ProducedStateModification, FeasibilityStatus, TransitionRelation

ev = RestrictedDeterministicConstraintEvaluator()

tests = [
    ('Test 1: CLEAR + Null(true) -> SAT', 
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='Null', values=['true'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.SAT, None),
    ('Test 2: CLEAR + Null(false) -> UNSAT',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='Null', values=['false'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNSAT, None),
    ('Test 3: CLEAR + StringEquals -> UNKNOWN',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='StringEquals', values=['Security'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNKNOWN, None),
    ('Test 4: Repeated CLEAR idempotent',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL), ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='Null', values=['true'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.SAT, None),
    ('Test 5: CLEAR + SET conflict -> UNKNOWN',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='SET', value='Security', scope=ContextScope.PRINCIPAL), ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNKNOWN, None),
    ('Test 6: CLEAR + SET reverse -> UNKNOWN',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL), ProducedStateModification(key='aws:PrincipalTag/Dept', operation='SET', value='Security', scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNKNOWN, None),
    ('Test 7: CLEAR + RESET conflict -> UNKNOWN',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL), ProducedStateModification(key='aws:PrincipalTag/Dept', operation='RESET', value='', scope=ContextScope.PRINCIPAL, attributes={'initializer': 'TARGET_ROLE_ATTRIBUTES', 'target': 'KEY'})])],
     FeasibilityStatus.UNKNOWN, None),
    ('Test 8: Invalid scope/key -> UNKNOWN',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:InvalidKey', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNKNOWN, None),
    ('Test 9: CLEAR after requirements -> UNKNOWN (AssumeRole boundary clears PRINCIPAL)',
     [HopContextSpec(hop=1, edge_type='sts:AssumeRole', src_node_id='Attacker', dst_node_id='Role', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='StringEquals', values=['Security'], scope=ContextScope.PRINCIPAL)], produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='Role', dst_node_id='Bucket', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='Null', values=['true'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNKNOWN, None),
    ('Test 10: CLEAR carries standard -> SAT',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='Null', values=['true'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.SAT, None),
    ('Test 11: REQUEST lifecycle -> SAT',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:RequestTag/Environment', operation='CLEAR', value='', scope=ContextScope.REQUEST)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:RequestTag/Environment', operator='Null', values=['true'], scope=ContextScope.REQUEST)])],
     FeasibilityStatus.SAT, None),
    ('Test 12: AssumeRole boundary -> UNKNOWN (CLEAR does not survive AssumeRole)',
     [HopContextSpec(hop=1, edge_type='sts:AssumeRole', src_node_id='Attacker', dst_node_id='Role', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='Role', dst_node_id='Bucket', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='Null', values=['true'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNKNOWN, None),
    ('Test 13: PIVOT SourceIp -> SAT',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', required_context=[ContextPredicate(key='aws:SourceIp', operator='IpAddress', values=['10.0.0.0/8'], scope=ContextScope.REQUEST)], produced_context=[ProducedStateModification(key='network_execution_origin', operation='SET', value='10.1.1.1')]),
      HopContextSpec(hop=2, edge_type='PIVOT_TRANSITION', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:SourceIp', operator='IpAddress', values=['10.1.0.0/16'], scope=ContextScope.REQUEST)])],
     FeasibilityStatus.SAT, [TransitionRelation(from_hop=1, to_hop=2, variable='aws:SourceIp', relation_type='PIVOT_TRANSITION', formula='SourceIp(e2)=network_execution_origin(e1)')]),
    ('Test 14: Atomicity CLEAR+SET -> UNKNOWN',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='SET', value='Security', scope=ContextScope.PRINCIPAL), ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNKNOWN, None),
    ('Test 15: CLEAR + Null(false) -> UNSAT',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='Null', values=['false'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNSAT, None),
    ('Test 16: CLEAR + Null(false) + StringEquals -> UNSAT',
     [HopContextSpec(hop=1, edge_type='s3:GetObject', src_node_id='A', dst_node_id='B', produced_context=[ProducedStateModification(key='aws:PrincipalTag/Dept', operation='CLEAR', value='', scope=ContextScope.PRINCIPAL)]),
      HopContextSpec(hop=2, edge_type='s3:GetObject', src_node_id='B', dst_node_id='C', required_context=[ContextPredicate(key='aws:PrincipalTag/Dept', operator='Null', values=['false'], scope=ContextScope.PRINCIPAL), ContextPredicate(key='aws:PrincipalTag/Dept', operator='StringEquals', values=['Security'], scope=ContextScope.PRINCIPAL)])],
     FeasibilityStatus.UNSAT, None),
]

all_pass = True
for name, hops, expected, trans in tests:
    kwargs = {}
    if trans:
        kwargs['transition_constraints'] = trans
    r = ev.evaluate(PathEvaluationInput(path_id=name, hops=hops, **kwargs))
    match = r.status == expected
    status = 'PASS' if match else 'FAIL'
    if not match:
        all_pass = False
    print(f'{status}: {name}: {r.status} (expected {expected})')

print('\nAll CLEAR regression tests: ' + ('PASS' if all_pass else 'FAIL'))