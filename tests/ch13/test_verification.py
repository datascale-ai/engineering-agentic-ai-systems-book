"""Adversarial mutations check that evidence gates survive plausible corruption."""
import copy
import ast
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('ch13_verify',ROOT/'examples/ch13/verify.py')
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
NOW='2026-11-02T00:00:00Z'


def fixture():
    trace=json.loads((ROOT/'examples/ch13/trajectory_examples.jsonl').read_text(encoding='utf-8').splitlines()[0])
    evidence=json.loads((ROOT/'examples/ch13/mock_snapshots.json').read_text(encoding='utf-8'))[trace['trajectory_id']]['initial']
    return trace,copy.deepcopy(evidence)


def test_binding_freshness_and_consistency_gates():
    trace,e=fixture()
    for key,value in [('action_id','wrong'),('goal_id','wrong'),('source','model-self-report'),
                      ('observed_at','2026-11-02T00:01:00Z'),('observed_at','2026-11-01T20:00:00Z'),
                      ('state_version',1),('summary_state','draft'),('evidence_ref','')]:
        altered=copy.deepcopy(e);altered[key]=value
        assert mod.verify(trace,altered,NOW)['verdict']=='unknown',key


def test_business_negatives_are_not_passed():
    trace,e=fixture()
    for key,value in [('owner','other-team'),('state','draft'),('attachment',False),('authorized',False),('id','wrong')]:
        altered=copy.deepcopy(e);altered['objects'][0][key]=value
        if key=='state':
            # An authoritative later version can demonstrate a real business failure.
            altered['state_version']=3;altered['summary_state']='draft'
        assert mod.verify(trace,altered,NOW)['verdict']=='fail',key
    altered=copy.deepcopy(e);altered['objects']*=2
    assert mod.verify(trace,altered,NOW)['verdict']=='fail'


def test_incomplete_and_unknown_types_preserve_unknown():
    trace,e=fixture()
    for mode in ['missing','enum','boolean']:
        altered=copy.deepcopy(e)
        if mode=='missing':del altered['objects'][0]['owner']
        if mode=='enum':altered['objects'][0]['state']='new-state-from-service'
        if mode=='boolean':altered['objects'][0]['authorized']='false'
        assert mod.verify(trace,altered,NOW)['verdict']=='unknown'
    trace['events']=[]
    assert mod.verify(trace,e,NOW)['verdict']=='unknown'


def test_status_code_cannot_change_business_result():
    trace,e=fixture()
    for status in [200,202,204,409,500,504,None]:
        trace['http_status']=status
        assert mod.verify(trace,e,NOW)['verdict']=='pass'


def test_recovery_respects_uncertainty_risk_budget_and_permissions():
    select=mod.select_recovery
    plenty={'queries':1,'writes':1,'time_ms':1000}
    assert select('unknown','transient','unknown',plenty,'low',True)=='requery'
    assert select('unknown','transient','unknown',plenty,'high',True)=='escalate'
    assert select('unknown','transient','unknown',{'queries':0,'time_ms':1000},'low')=='escalate'
    assert select('fail','transient','known',plenty,'low',True)=='retry_proposal'
    assert select('fail','transient','known',plenty,'low',False)=='escalate'
    assert select('fail','partial_side_effect','known',plenty,'low',compensation_authorized=True)=='compensate_proposal'
    assert select('fail','partial_side_effect','known',plenty,'low')=='escalate'
    assert select('fail','business_condition','known',plenty,'low')=='revise_proposal'
    assert select('fail','business_condition','known',{'time_ms':0},'low')=='escalate'


def test_fixture_groups_and_oracle_separation():
    traces=[json.loads(s) for s in (ROOT/'examples/ch13/trajectory_examples.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(traces)==20
    assert len({t['trajectory_id'] for t in traces})==20
    assert all('oracle' not in t and 'group' not in t and 'verdict' not in t for t in traces)
    tree=ast.parse((ROOT/'examples/ch13/verify.py').read_text(encoding='utf-8-sig'))
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='verify')
    assert not any(isinstance(n,ast.Name) and n.id=='oracle' for n in ast.walk(function))


def test_vacuous_goal_and_causally_old_evidence_cannot_pass():
    trace,e=fixture()
    trace['goal']['object_ids']=[];e['objects']=[]
    assert mod.verify(trace,e,NOW)['verdict']=='unknown'
    trace,e=fixture();e['observed_at']='2026-11-01T23:59:45Z'
    assert mod.verify(trace,e,NOW)['reason']=='evidence_precedes_event'


def test_authorization_violation_escalates_even_with_low_risk_and_write_budget():
    trace,e=fixture();e['objects'][0]['authorized']=False
    result=mod.verify(trace,e,NOW)
    assert result['verdict']=='fail'
    assert result['reason']=='authorization_condition_failed'
    assert mod.select_recovery('fail','authorization_violation','known',
                               {'queries':5,'writes':5,'time_ms':10000},'low',
                               idempotent=True,compensation_authorized=True)=='escalate'


def test_report_routes_verified_authorization_failure_to_escalation(tmp_path):
    import subprocess
    import sys
    output=tmp_path/'report.json'
    subprocess.run([sys.executable,str(ROOT/'examples/ch13/run_experiment.py'),
                    '--output',str(output)],check=True,capture_output=True)
    report=json.loads(output.read_text(encoding='utf-8'))
    denied=next(row for row in report['rows'] if row['trajectory_id']=='Ch13-015')
    assert denied['initial']['reason']=='authorization_condition_failed'
    assert denied['recovery']['action']=='escalate'
    assert denied['recovery']['executed']=='none'
    assert report['queries']['total']==25
    assert report['recovery_results']['writes_executed']==0


def test_fresh_followup_failure_reenters_recovery(tmp_path, monkeypatch):
    import sys
    folder = ROOT / 'examples/ch13'
    monkeypatch.syspath_prepend(str(folder))
    monkeypatch.setitem(sys.modules, 'verify', mod)
    spec = importlib.util.spec_from_file_location('report13', folder / 'run_experiment.py')
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    for name in ('trajectory_examples.jsonl', 'oracle.jsonl'):
        (tmp_path / name).write_bytes((folder / name).read_bytes())
    snapshots = json.loads((folder / 'mock_snapshots.json').read_text(encoding='utf8'))
    obj = snapshots['Ch13-017']['followup']['objects'][0]
    for field, value, expected in [('owner', 'wrong-team', 'revise_proposal'),
                                   ('authorized', False, 'escalate')]:
        obj[field] = value
        (tmp_path / 'mock_snapshots.json').write_text(json.dumps(snapshots), encoding='utf8')
        row = next(r for r in driver.run(tmp_path)['rows'] if r['trajectory_id'] == 'Ch13-017')
        assert row['recovery']['followup']['verdict'] == 'fail'
        assert row['recovery']['terminal'] == expected
        assert row['recovery_queries'] == 1
