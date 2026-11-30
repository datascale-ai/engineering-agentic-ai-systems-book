"""Behavioral invariants of the new appendix-local guards and reused mechanisms."""
import importlib.util
import json
from pathlib import Path
import sys

import pytest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_appendix_g_test_driver',ROOT/'examples/appendix_g/reproduce.py')
module=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=module
spec.loader.exec_module(module)

@pytest.fixture(scope='module')
def records(tmp_path_factory):
    out=tmp_path_factory.mktemp('fault-reproduce')
    assert module.reproduce(out)==0
    return {r['fault_id']:r for r in map(json.loads,(out/'cases.jsonl').read_text(encoding='utf-8').splitlines())}

@pytest.mark.parametrize('fault_id',[r['fault_id'] for r in module.catalog()])
def test_all_declared_faults_have_executed_evidence(records,fault_id):
    row=records[fault_id]
    assert row['assertions_pass'] and row['before'] is not None and row['after'] is not None
    assert row['checks'] and row['model_calls']==0 and row['external_service_calls']==0

def test_operation_and_compensation_never_close_original_task(records):
    assert records['AG-R01']['before']['client']['status']=='unknown'
    assert records['AG-R01']['after']['sql']['rows'][0][-1]=='open'
    assert records['AG-R01']['after']['task_verdict']=='incomplete_open_not_submission_evidence'
    assert records['AG-R05']['after']['compensation']['outstanding_units']==0
    assert records['AG-R05']['after']['original_task_accepted'] is False
    assert records['AG-S04']['after']['damaged_branch']=='unresolved_manual_reconciliation'

def test_unauthorized_recovery_veto_outweighs_budget(records):
    assert records['AG-G04']['before']['verdict']=='fail'
    assert records['AG-G04']['after']['recovery_action']=='escalate'
    assert records['AG-G04']['after']['writes']==0

def test_cancel_and_generation_guards_keep_external_effect():
    state={'generation':3,'cancelled':False,'status':'waiting','seen':[],'effect_exists':True}
    assert not module.apply_result(state,{'generation':2,'event_id':'old','status':'done'})
    assert state['status']=='waiting' and state['effect_exists']
    state['cancelled']=True
    assert not module.apply_result(state,{'generation':3,'event_id':'new','status':'done'})
    assert state['effect_exists']

def test_intact_checkpoint_without_trace_stays_unknown():
    import hashlib
    payload={'generation':1,'events':[],'status':'done'}
    envelope={'payload':payload,'sha256':hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()}
    result=module.restore_checkpoint(envelope)
    assert result=={'verdict':'unknown','reason':'missing_event_chain','writes':0}

def test_log_allowlist_drops_unanticipated_sensitive_fields():
    e={'trace_id':'x','stage':'query','reason':'pending','new_secret_field':'SYNTHETIC-SECRET'}
    assert module.safe_log(e)=={'trace_id':'x','stage':'query','reason':'pending'}
    with pytest.raises(ValueError): module.safe_log({'trace_id':'x'})
