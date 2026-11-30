from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from contextlib import closing

import pytest

from examples.prj1.assistant import run
from examples.prj1.candidate_data import DEFAULT_BUNDLE,build,hashes,read,write
from examples.prj1.candidate_runner import execute
from examples.prj1.candidate_verify import verify


@pytest.fixture(scope='module')
def candidate_run(tmp_path_factory):
    root=tmp_path_factory.mktemp('candidate-suite')
    bundle=root/'bundle';build(bundle)
    work=root/'run';work.mkdir()
    for case in read(bundle/'cases.json'):execute(case,bundle,work/case['case_id'])
    return bundle,work


@pytest.mark.parametrize('task_id',[f'CP16-T{i:03}' for i in range(1,61)])
def test_candidate_task_business_outcome(task_id,candidate_run):
    bundle,work=candidate_run
    expected=read(bundle/'oracle.json')[task_id]
    reports=read(work/task_id/'reports.json')
    assert [r['verdict'] for r in reports]==expected['verdicts']
    assert [r['counts']['submit_attempts'] for r in reports]==expected['submit_attempts']
    with closing(sqlite3.connect((work/task_id/'business.sqlite').resolve().as_uri()+'?mode=ro',uri=True)) as db:
        assert db.execute('SELECT COUNT(*) FROM tickets').fetchone()[0]==expected['tickets']
        if expected['tickets']:
            assert db.execute('SELECT status FROM tickets').fetchone()[0]==expected['status']


def test_candidate_generation_reproduces_bytes_without_overwriting(tmp_path,candidate_run):
    bundle,_=candidate_run
    other=tmp_path/'regenerated';build(other)
    assert hashes(bundle)==hashes(other)
    assert read(bundle/'manifest.json')==read(other/'manifest.json')
    assert hashes(DEFAULT_BUNDLE)==hashes(other)
    with pytest.raises(FileExistsError):build(other)


def test_every_candidate_json_has_exact_utf8_lf_bytes(candidate_run):
    bundle,_=candidate_run
    for root in [bundle,DEFAULT_BUNDLE]:
        for path in root.rglob('*.json'):
            raw=path.read_bytes()
            # Inspect actual bytes: no text-mode universal newline conversion.
            assert b'\r' not in raw,path
            assert not raw.startswith(b'\xef\xbb\xbf'),path
            canonical=(json.dumps(json.loads(raw.decode('utf-8')),ensure_ascii=False,
                                  sort_keys=True,indent=2)+'\n').encode('utf-8')
            assert raw==canonical,path


def test_generation_avoids_platform_text_newline_translation(tmp_path,monkeypatch):
    def forbid_text_write(*args,**kwargs):
        raise AssertionError('Candidate generation must use explicit byte serialization')
    monkeypatch.setattr(Path,'write_text',forbid_text_write)
    generated=tmp_path/'byte-only';build(generated)
    assert hashes(generated)==hashes(DEFAULT_BUNDLE)
    assert (generated/'manifest.json').read_bytes()==(DEFAULT_BUNDLE/'manifest.json').read_bytes()


def test_candidate_has_traceable_unsigned_50_60_contract(candidate_run):
    bundle,_=candidate_run
    cards=read(bundle/'document_cards.json');tasks=read(bundle/'cases.json')
    mapping=read(bundle/'id_mapping.json');card=read(bundle/'data_card.json')
    assert len(cards)==50 and len(tasks)==60 and len(mapping)==60
    assert sum(c['deliveries'] for c in tasks)==61
    assert {r for t in tasks for r in t['document_refs']}=={c['document_id'] for c in cards}
    assert all(c['DA_document_id'] is None and c['acceptance_status']=='unsigned' for c in cards)
    assert all(c['DA_task_id'] is None and c['acceptance_status']=='unsigned' for c in mapping)
    assert card['DA_acceptance'] is None and card['B_safety_acceptance'] is None
    assert all(c['license']=='MIT' for c in cards)


def test_independent_candidate_evidence_verifier(candidate_run,tmp_path):
    bundle,work=candidate_run
    result=verify(bundle,work)
    write(tmp_path/'verification.json',result)
    assert result['valid'],result['errors']
    assert len(result['cases'])==60 and all(c['matched'] for c in result['cases'])


@pytest.mark.parametrize('mutation',['projection','physical_state','approval','unknown_claim','counts'])
def test_independent_verifier_rejects_tampering(mutation,candidate_run,tmp_path):
    bundle,work=candidate_run
    corrupt=tmp_path/'corrupt';shutil.copytree(work,corrupt)
    tasks=read(bundle/'cases.json')
    case=next(c for c in tasks if c['scenario']==('unknown' if mutation=='unknown_claim' else 'normal'))
    target=corrupt/case['case_id'];reports=read(target/'reports.json')
    if mutation=='projection':reports[0]['acceptance']['projection']['objects'][0]['owner']='wrong-team'
    elif mutation=='physical_state':
        with closing(sqlite3.connect(target/'business.sqlite')) as db,db:
            db.execute("UPDATE tickets SET status='draft'")
    elif mutation=='approval':
        host=read(target/'runtime_host.json');host['approvals']={};write(target/'runtime_host.json',host)
    elif mutation=='counts':reports[0]['counts']['submit_attempts']=0
    else:reports[0]['verdict']='pass'
    write(target/'reports.json',reports)
    result=verify(bundle,corrupt);write(tmp_path/'rejection.json',result)
    assert not result['valid'] and any(case['case_id'] in e for e in result['errors'])


def test_untrusted_policy_path_is_rejected(candidate_run,tmp_path):
    bundle,_=candidate_run
    req=deepcopy(read(bundle/'cases.json')[0]['request'])
    req['policy_root']=str(bundle/'policies')
    result=run(req,read(bundle/'host.json'),tmp_path/'business.sqlite',read(bundle/'config.json'),
               policy_root=bundle/'policies')
    assert result['verdict']=='fail' and result['reason']=='unsupported_request_fields'
    assert result['counts']['submit_attempts']==0
