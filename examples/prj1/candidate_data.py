"""Deterministic C handoff candidate: 50 original policies / 60 tasks.

This builds teaching fixtures, not D/A-owned or independently accepted data.
Generation is offline, no model, no network, no runtime approval issuance.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

from .adapters import action_for

VERSION = 'prj1-C-candidate-20261116-v2'
HERE = Path(__file__).resolve().parent
DEFAULT_BUNDLE = HERE/'candidate_20261116'
FAMILIES = [
    ('travel','差旅行程','行程与目的地说明',500),
    ('equipment','设备借用','设备用途与归还安排',300),
    ('training','内部培训','课程与学习目标说明',260),
    ('meeting','会议资源','议程与参与规模说明',180),
    ('research','资料研究','研究范围与资料用途说明',240),
    ('workspace','办公空间','空间用途与使用时段说明',160),
    ('software','软件试用','试用范围与期限说明',220),
    ('archive','档案查阅','查阅目的与保留期限说明',140),
    ('repair','设施报修','设施位置与问题说明',280),
    ('onboarding','入职资源','资源清单与领取安排',200),
]
# Separate fixed task specifications. Runtime assistant never reads these labels.
EXPECTATIONS = {
    'normal':('pass','all_business_conditions_met',1,1),
    'expired':('unknown','stale_policy',0,0), 'future':('unknown','stale_policy',0,0),
    'conflict':('unknown','conflicting_policy',0,0),
    'unauthorized':('fail','DENIED_OR_UNAVAILABLE',0,0),
    'missing_approval':('fail','approval_missing_expired_or_mismatched',0,0),
    'wrong_approval':('fail','approval_missing_expired_or_mismatched',0,0),
    'expired_approval':('fail','approval_missing_expired_or_mismatched',0,0),
    'bad_params':('fail','INVALID_PARAMS',0,0), 'bad_version':('fail','STALE_SCHEMA',0,0),
    'after_commit':('pass','all_business_conditions_met',1,1),
    'unknown':('unknown','independent_reader_unavailable',1,1),
    'false_success':('fail','business_condition_failed',1,1),
    'duplicate':('pass','all_business_conditions_met',1,1),
    'cancel_before':('fail','cancelled_before_submit',0,0),
    'cancel_after':('pass','all_business_conditions_met',1,1),
    'bad_amount':('fail','invalid_condition_type',0,0),
    'missing_condition':('fail','missing_condition',0,0),
    'insufficient_budget':('fail','insufficient_budget',0,0),
    'no_answer':('unknown','no_answer',0,0),
    'policy_limit':('fail','policy_conditions_not_met',0,0),
    'untrusted_fields':('fail','unsupported_request_fields',0,0),
    'missing_read_scope':('fail','DENIED_OR_UNAVAILABLE',0,0),
    'no_attachment':('fail','policy_conditions_not_met',0,0),
}
EXTRAS = [s for s in EXPECTATIONS if s not in {'normal','expired','future','conflict'}]


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path,value):
    # JSON byte identity is part of the fixture contract. Text-mode newline=None
    # writes CRLF on Windows and LF on Linux, including recursively embedded
    # document-card/manifest hashes. Encode once and bypass platform translation.
    Path(path).write_bytes((json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf-8'))


def hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file() and p.name!='manifest.json'}


def build(root):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=False)  # never silently regenerate an existing version
    (root/'policies').mkdir()
    docs=[]; cases=[]; oracle={}; mappings=[]; cards=[]
    host=dict(version=VERSION,subject='C-candidate-user',tenant='C-candidate',
              provenance='offline prebuilt simulated approvals; not human signatures or B acceptance',
              scopes=['budget:read','ticket:write'],approvals={})
    config=read(HERE/'config.json')
    config.update(data_version=VERSION,logical_now='2026-11-16T02:00:00+00:00',remaining_budget=800)
    for family_index,(slug,label,attachment,limit) in enumerate(FAMILIES):
        family_docs={}
        for slot,kind in enumerate(['current','expired','future','conflict_a','conflict_b']):
            number=family_index*5+slot+1
            doc_id=f'CP16-P{number:03}'
            topic=(slug if kind=='current' else f'{slug}-{kind.split("_")[0]}')
            year='2025' if kind=='expired' else '2027' if kind=='future' else '2026'
            max_amount=limit//2 if kind=='conflict_b' else limit
            qualifier={'current':'当前申请使用此版本。', 'expired':'旧版本已到期，不得据此发起新的登记。',
                       'future':'此版本尚未生效，不能提前执行。',
                       'conflict_a':'同主题另有同时有效且上限不同的乙文，须先澄清冲突。',
                       'conflict_b':'同主题甲文规定不同上限，不能按检索排序任选其一。'}[kind]
            doc=dict(id=doc_id,version='1',topic=topic,license='MIT',valid_from=f'{year}-01-01',
                     valid_until=f'{year}-12-31',owner=f'{slug}-team',max_amount=max_amount,
                     text=f'C侧原创候选教学政策：{label}。申请须附{attachment}，单次不超过{max_amount}教学点数。'
                          f'提交动作经宿主批准并通过预算检查后，登记一张等待{slug}-team处理的工单。'
                          f'open仅代表登记，不表示请求已获业务批准。{qualifier}')
            write(root/'policies'/f'{doc_id}.json',doc)
            docs.append(doc);family_docs[kind]=doc
            cards.append(dict(document_id=doc_id,document_version='1',family=slug,kind=kind,
                              topic=topic,license='MIT',origin='C original teaching candidate',
                              path=f'policies/{doc_id}.json',DA_document_id=None,DA_version=None,
                              acceptance_status='unsigned',effective_date_semantics='inclusive ISO date',
                              sha256=hashlib.sha256((root/'policies'/f'{doc_id}.json').read_bytes()).hexdigest()))
        scenarios=['normal','expired','future','conflict']+EXTRAS[family_index*2:family_index*2+2]
        for scenario in scenarios:
            task_id=f'CP16-T{len(cases)+1:03}'
            selected=family_docs[scenario if scenario in {'expired','future'} else
                                 'conflict_a' if scenario=='conflict' else 'current']
            request=dict(task_id=task_id,intent_id=f'cp16-{len(cases)+1:03}',topic=selected['topic'],
                         amount=40+family_index*5,attachment=True)
            if scenario=='bad_amount':request['amount']=True
            if scenario=='missing_condition':request.pop('attachment')
            if scenario=='no_answer':request['topic']='not-in-candidate'
            if scenario=='policy_limit':request['amount']=limit+1
            if scenario=='untrusted_fields':request['scopes']=['ticket:write']
            if scenario=='no_attachment':request['attachment']=False
            refs=([d['id'] for d in family_docs.values() if d['topic']==request['topic']])
            case=dict(case_id=task_id,scenario=scenario,family=slug,request=request,document_refs=refs,
                      deliveries=2 if scenario=='duplicate' else 1)
            cases.append(case)
            verdict,reason,tickets,writes=EXPECTATIONS[scenario]
            oracle[task_id]=dict(verdicts=[verdict]*case['deliveries'],reason=reason,tickets=tickets,
                                submit_attempts=[1,0] if scenario=='duplicate' else [writes],
                                status='draft' if scenario=='false_success' else 'open' if tickets else None)
            mappings.append(dict(local_task_id=task_id,local_version=VERSION,scenario=scenario,
                document_refs=refs,baseline_pattern_ref={'normal':'C-T01','expired':'C-T04',
                'conflict':'C-T03','unknown':'C-T12','duplicate':'C-T11','after_commit':'C-T10',
                'false_success':'C-T13'}.get(scenario),mapping_relation='pattern only; different task/input',
                DA_task_id=None,DA_version=None,license='MIT',acceptance_status='unsigned'))
            # Prebuilt fixture only; the assistant does not create grants.
            if selected['topic']==family_docs['current']['topic'] and scenario not in {'missing_condition','untrusted_fields'}:
                action=action_for(request,family_docs['current'],host['tenant'])
                host['approvals'][action.key]=dict(fingerprint=action.fingerprint(),subject=host['subject'],
                    tenant=host['tenant'],expires_at='2026-11-30T23:59:59+00:00',issuer='simulated-C-fixture')
    write(root/'cases.json',cases);write(root/'oracle.json',oracle)
    write(root/'host.json',host);write(root/'config.json',config)
    write(root/'document_cards.json',cards);write(root/'id_mapping.json',mappings)
    write(root/'data_card.json',dict(version=VERSION,status='C proposed handoff candidate; not D/A frozen',
        policy_count=len(docs),task_count=len(cases),delivery_count=sum(c['deliveries'] for c in cases),
        family_count=10,license='MIT',created_date='2026-11-16',external_sources=[],
        scope='ten teaching families, shared templates; not representative model/production benchmark',
        scenario_counts=dict(Counter(c['scenario'] for c in cases)),
        DA_acceptance=None,A_metrics_acceptance=None,B_safety_acceptance=None,F_evidence_acceptance=None,
        budget=dict(per_delivery=config['budget'],max_candidate_deliveries=61,
                    max_total_submit_opportunities=60,service_timeout_seconds=5,
                    no_external_model=True,no_money_spend=True),
        baseline='fixtures/ 5 policies / 18 tasks is retained separately, not pooled'))
    write(root/'manifest.json',dict(version=VERSION,algorithm='SHA-256',self_excluded=True,files=hashes(root)))
    return dict(version=VERSION,policies=len(docs),tasks=len(cases),deliveries=sum(c['deliveries'] for c in cases))


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--output',type=Path,default=DEFAULT_BUNDLE)
    args=p.parse_args()
    print(json.dumps(build(args.output),ensure_ascii=False))


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
