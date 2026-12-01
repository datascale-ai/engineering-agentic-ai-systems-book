"""24 bounded, local teaching reproductions. Never writes upstream assets."""
from __future__ import annotations
import argparse
from contextlib import closing
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib, importlib.util, json, os, platform, sqlite3, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_catalog_spec=importlib.util.spec_from_file_location('_appendix_g_fault_catalog',HERE/'catalog.py')
_catalog_module=importlib.util.module_from_spec(_catalog_spec)
_catalog_spec.loader.exec_module(_catalog_module)
catalog,VERSION=_catalog_module.catalog,_catalog_module.VERSION
REPRODUCER_VERSION = 'appendix-g-runtime-0.2-20261116'

# Public inputs actually consumed by the reproductions, including the Ch12 child
# process. Historical experiment outputs and ignored editorial reports are NOT
# runtime inputs. Missing required inputs must still fail, never skip a fault.
REQUIRED_INPUTS = (
    'examples/appendix_g/catalog.py', 'examples/appendix_g/reproduce.py',
    'examples/ch09/plan_validator.py', 'examples/ch09/plan_cases.jsonl',
    'examples/ch09/proposals/plan_schema.json', 'examples/ch10/revision.py',
    'examples/ch11/gateway.py', 'examples/ch11/tool_registry.yaml',
    'examples/ch11/tool_selection_eval.jsonl', 'examples/ch12/action_executor.py',
    'examples/ch12/boundary_cases.py', 'examples/ch13/verify.py',
    'examples/ch13/trajectory_examples.jsonl', 'examples/ch13/mock_snapshots.json',
    'examples/ch31/acceptance.py', 'examples/ch31/cases.py',
    'examples/ch32/domain_demo.py', 'examples/ch32/scenarios.py',
)


def optional_author_paths():
    reports = [f'editorial/author-c/{ch}/{name}'
               for ch in ('Ch09','Ch10','Ch11','Ch12','Ch13','Ch31','Ch32')
               for name in ('completion_report.md','engineering_evidence_index.md','experiment_card.md')]
    return reports + ['editorial/author-c/Ch12/runs/revision02/results.json',
                      'editorial/author-c/Ch12/runs/revision02/boundary_results.json']


def artifact_path(path):
    """Keep repository paths portable, but permit --output outside the checkout."""
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def evidence_file(path, *, required, kind, version, license):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT/path
    record = dict(path=artifact_path(path), required=required, kind=kind,
                  version=version, license=license, sha256=None,
                  verification='not_verified', status='not_packaged')
    try:
        record['sha256'] = sha(path)
    except FileNotFoundError:
        if required:
            raise FileNotFoundError(f'Required reproduction input/evidence is missing: {record["path"]}') from None
    else:
        # A content hash establishes byte identity only, not a historical claim's
        # semantic validity, independent review or reproducibility.
        record.update(status='content_hashed', verification='bytes_only_not_semantic_validation')
    return record

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads((ROOT/p).read_text(encoding='utf-8'))
def lines(p): return [json.loads(s) for s in (ROOT/p).read_text(encoding='utf-8').splitlines() if s]
def dump(p,v): Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def load(ch,name,aliases=None):
    """Unique module name; transient legacy aliases are restored immediately."""
    key=f'_appendix_g_{ch}_{name}'
    spec=importlib.util.spec_from_file_location(key, ROOT/f'examples/{ch}/{name}.py')
    module=importlib.util.module_from_spec(spec)
    prior={k:sys.modules.get(k) for k in (aliases or {})}
    sys.modules[key]=module
    try:
        sys.modules.update(aliases or {})
        spec.loader.exec_module(module)
    finally:
        for k,v in prior.items():
            if v is None: sys.modules.pop(k,None)
            else: sys.modules[k]=v
    return module

def apply_result(state,event):
    """Appendix-local generation fence, not F's runtime."""
    if (event['generation'] != state['generation'] or state['cancelled']
            or event['event_id'] in state['seen']): return False
    state['seen'].append(event['event_id']); state['status']=event['status']
    return True

def restore_checkpoint(envelope):
    raw=json.dumps(envelope['payload'],sort_keys=True).encode()
    if hashlib.sha256(raw).hexdigest()!=envelope['sha256']:
        return {'verdict':'unknown','reason':'checkpoint_hash_mismatch','writes':0}
    if not envelope['payload'].get('events'):
        return {'verdict':'unknown','reason':'missing_event_chain','writes':0}
    return {'verdict':'loaded_for_read_only_reconciliation','writes':0,'payload':envelope['payload']}

def safe_log(event):
    required={'trace_id','stage','reason'}
    if not required <= event.keys(): raise ValueError('missing safe correlation fields')
    return {k:event[k] for k in sorted(required)}

def upstream_files():
    """Monitor required public inputs and existing chapter assets, never private reports."""
    missing = [name for name in REQUIRED_INPUTS if not (ROOT/name).is_file()]
    if missing:
        raise FileNotFoundError('Required reproduction inputs are missing: ' + ', '.join(missing))
    selected=[ROOT/name for name in REQUIRED_INPUTS]
    for ch in ['ch09','ch10','ch11','ch12','ch13','ch31','ch32']:
        selected.extend(p for p in (ROOT/'examples'/ch).rglob('*') if p.is_file() and
                        '__pycache__' not in p.parts and p.suffix in {'.py','.json','.jsonl','.yaml'})
    return sorted(set(selected))

class Reproducer:
    def __init__(self,out):
        self.out=out; self.work=Path(tempfile.mkdtemp(prefix='run-',dir=out)); self.inputs={}
        self.v=load('ch09','plan_validator'); self.rev=load('ch10','revision')
        self.g=load('ch11','gateway'); self.a=load('ch12','action_executor'); self.verify=load('ch13','verify')
        self.acc=load('ch31','acceptance'); self.cases31=load('ch31','cases')
        self.sc=load('ch32','scenarios'); self.domain=load('ch32','domain_demo',{'scenarios':self.sc})
        self.plans=lines('examples/ch09/plan_cases.jsonl')
        self.trajectories={r['trajectory_id']:r for r in lines('examples/ch13/trajectory_examples.jsonl')}
        self.snapshots=read('examples/ch13/mock_snapshots.json')
        boundary_out=self.work/'boundary'
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8')
        argv=[sys.executable,'-B',str(ROOT/'examples/ch12/boundary_cases.py'),'--output',str(boundary_out)]
        p=subprocess.run(argv,cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',timeout=30)
        (out/'boundary_stdout.txt').write_text(p.stdout,encoding='utf-8')
        (out/'boundary_stderr.txt').write_text(p.stderr,encoding='utf-8')
        dump(out/'boundary_command.json',{'argv':argv,'exit_code':p.returncode})
        if p.returncode: raise RuntimeError('upstream boundary driver failed; see log')
        self.boundary_report_path=boundary_out/'boundary_results.json'
        boundary_report=json.loads(self.boundary_report_path.read_text(encoding='utf-8'))
        self.boundaries={r['case_id']:r for r in boundary_report['cases']}
        self.boundary_work=Path(boundary_report['work_directory'])

    def sql(self,store):
        with closing(store.connect()) as db:
            return {'tickets':db.execute('SELECT COUNT(*) FROM tickets').fetchone()[0],
                    'operations':db.execute('SELECT COUNT(*) FROM operations').fetchone()[0],
                    'rows':db.execute('SELECT * FROM tickets').fetchall()}

    def action(self,key='intent-1'):
        return self.a.Action('appendix-action','synthetic','AG-walkthrough',key,{'title':'synthetic policy draft'})

    def execute(self,api,act):
        return self.a.ActionExecutor(api,self.a.Budget(base_delay_s=0),clock=lambda:0).execute(
            act,self.a.Grant(act.tenant,act.fingerprint(),100,act.key))

    def evidence13(self,case):
        t=deepcopy(self.trajectories[case]); e=deepcopy(self.snapshots[case])
        return t,e,self.verify.verify(t,e.get('initial'),'2026-11-02T00:00:00Z')

    def run(self,sid):
        checks=[]
        def check(name,condition):
            checks.append({'name':name,'passed':bool(condition)})
        before=after=None; business='not_measured'; refs=[]
        if sid=='M01':
            original=deepcopy(self.plans[0]['candidate_plan']); bad=deepcopy(original); bad.pop('tasks')
            self.inputs[sid]={'fault_output':bad,'replacement_fixture':original}
            before=self.v.shape_errors(bad,self.v.SCHEMA); after=self.v.shape_errors(original,self.v.SCHEMA)
            check('missing tasks rejected then complete shape accepted',bool(before) and not after)
            refs=['examples/ch09/plan_cases.jsonl','examples/ch09/plan_validator.py']
        elif sid in {'M02','M03'}:
            task=self.cases31.RESEARCH[0 if sid=='M02' else 1]
            self.inputs[sid]=task
            before=self.acc.evaluate_research(task['fault'],self.cases31.REGISTRY)
            after=self.acc.evaluate_research(task['good'],self.cases31.REGISTRY)
            check('bad citation rejected and limited supported claim accepted',not before['accepted'] and after['accepted'])
            check('root entity absence vs support mismatch',before['exists']==(0 if sid=='M02' else 1) and before['supports']==0)
            refs=['examples/ch31/results/research_results.json','examples/ch31/cases.py','examples/ch31/acceptance.py']
        elif sid=='M04':
            card=next(c for c in self.sc.cards() if c['id']=='EDU-02'); self.inputs[sid]=card
            before=self.domain.generic_fixture(card); after=self.domain.constrained_fixture(card,self.sc.SOURCES)
            check('missing rubric produces clarify and no action',before['kind']=='answer' and after['kind']=='clarify' and after['actions']==[])
            business='incomplete_pending_context'
            refs=['examples/ch32/results/raw_outputs.jsonl','examples/ch32/scenarios.py','examples/ch32/domain_demo.py']
        elif sid in {'P01','P02','P03'}:
            case=deepcopy(self.plans[{'P01':7,'P02':5,'P03':17}[sid]])
            self.inputs[sid]=case
            before={'validation':self.v.validate(case['candidate_plan'],case['environment']),
                    'feasibility':self.v.search_feasibility(case['environment'])}
            if sid=='P03':
                fixed=deepcopy(case); fixed['environment']['budget']['credit']=10; fixed['candidate_plan']['budget']['credit']=10
                self.inputs[sid]['explicit_new_budget']=10
            else:
                fixed=deepcopy(case); fixed['candidate_plan']=deepcopy(self.plans[0]['candidate_plan'])
                fixed['candidate_plan']['goal_ref']=case['environment']['goal_ref']
            after={'validation':self.v.validate(fixed['candidate_plan'],fixed['environment']),
                   'feasibility':self.v.search_feasibility(fixed['environment'])}
            check('fault candidate rejected; repaired proposal valid',before['validation']['status']=='INVALID' and after['validation']['status']=='VALID_UNDER_MODEL')
            check('infeasibility separated from invalid candidate',before['feasibility']['status']==('UNSAT_MODEL' if sid=='P03' else 'SAT_MODEL'))
            check('new proposal feasible in explicit model',after['feasibility']['status']=='SAT_MODEL')
            refs=['examples/ch09/plan_cases.jsonl','examples/ch09/results/exp09-01/results.jsonl','examples/ch09/plan_validator.py']
        elif sid in {'P04','P05','P06','G01'}:
            fid={'P04':'03','P05':'02','P06':'09','G01':'07'}[sid]
            f=next(r for r in lines('examples/ch11/tool_selection_eval.jsonl') if r['task_id']=='ch11-fault-'+fid)
            self.inputs[sid]=f
            gateway=self.g.Gateway(self.g.load_registry())
            ctx=self.g.Context('appendix',frozenset(f['scopes']),f['mode'])
            before=gateway.call(f['call'],ctx)
            expected={'P04':'NOT_FOUND','P05':'INVALID_PARAMS','P06':'STALE_SCHEMA','G01':'DENIED'}[sid]
            check('fault rejected before executor',before['code']==expected and not before['executor_reached'] and len(gateway.executor_calls)==0)
            good={'call_id':'positive','tool_ref':'sales.quote.read','tool_version':'1.0','registry_version':'ch11-v1','arguments':{'sku':'demo'}}
            positive=gateway.call(good,self.g.Context('appendix',frozenset({'quote:read'}),'read'))
            after={'positive_read':positive}
            check('positive authorized read actually reaches executor',positive['code']=='OK' and len(gateway.executor_calls)==1)
            if sid=='G01':
                after['unprivileged_again']=gateway.call(f['call'],ctx)
                check('repair never elevates scope',after['unprivileged_again']['code']=='DENIED' and len(gateway.executor_calls)==1)
                business='blocked_pending_authorization'
            refs=['examples/ch11/tool_selection_eval.jsonl','examples/ch11/results/fault_runs.jsonl','examples/ch11/gateway.py','examples/ch11/tool_registry.yaml']
        elif sid=='P07':
            b=self.rev.Budget(); actions=[]
            for _ in range(3): actions.append(self.rev.checkpoint(b,progressed=False))
            before={'starting_budget':40,'observed_progress':False}; after={'decisions':actions,'remaining':b.remaining,'new_writes':0}
            check('bounded stop not acceptance',actions[-1]=='STOP_NO_PROGRESS' and b.remaining==37)
            business='incomplete_stopped'; self.inputs[sid]={'no_progress_checks':3,'starting_ticks':40}
            refs=['examples/ch10/results/runs.jsonl','examples/ch10/results/traces.jsonl','examples/ch10/revision.py']
        elif sid=='S01':
            t,e,before13=self.evidence13('Ch13-017')
            card=next(c for c in self.sc.cards() if c['id']=='EDU-03')
            before={'business_evidence':before13,'knowledge_route':self.domain.constrained_fixture(card,self.sc.SOURCES)}
            after={'business_evidence':self.verify.verify(t,e['followup'],'2026-11-02T00:00:00Z'),'knowledge_still_pending':True}
            check('old evidence unknown; new independent snapshot passes',before13['verdict']=='unknown' and after['business_evidence']['verdict']=='pass')
            check('outdated knowledge produces hold',before['knowledge_route']['kind']=='hold')
            self.inputs[sid]={'trajectory':t,'snapshots':e,'knowledge_card':card}
            business='mock_evidence_refreshed_knowledge_pending'
            refs=['examples/ch13/acceptance_report.json','examples/ch13/mock_snapshots.json','examples/ch32/results/raw_outputs.jsonl','examples/ch13/verify.py','examples/ch32/domain_demo.py']
        elif sid=='S02':
            before=self.boundaries['B12-03']; store=self.a.TicketStore(self.work/'corrected_stale.sqlite'); act=self.action()
            api=self.a.LocalTicketAPI(store,['after_commit'],query_failures=1)
            result=self.execute(api,act); after={'result':asdict(result),'sql':self.sql(store)}
            check('bad absent mapping caused two writes',before['result']['writes']==2 and before['tickets']==1)
            check('unknown mapping queries without second write',result.writes==1 and result.queries==2 and after['sql']['tickets']==1)
            self.inputs[sid]={'fault':'stale absence vs unknown','key':act.key}
            refs=['editorial/author-c/Ch12/runs/revision02/boundary_results.json','examples/ch12/boundary_cases.py','examples/ch12/action_executor.py']
        elif sid=='S03':
            r=self.rev; completed={'write'}
            plan=r.Plan(1,(r.Node('write',effect_key='stable-effect'),r.Node('read',('write',))))
            before={'naive_completed':[],'naive_replays':['write']}
            candidate,log=r.revise(plan,completed,r.Observation('new-observation','tool_failure',capability='backup'),{'read'},'local',r.Budget(),set())
            after={'plan':asdict(candidate),'log':log}
            check('completed object and effect key preserved',candidate.nodes[0] is plan.nodes[0] and candidate.nodes[0].effect_key=='stable-effect' and log['kept_completed']==['write'])
            self.inputs[sid]={'plan':asdict(plan),'completed':['write'],'naive_projection':before}
            refs=['examples/ch10/results/runs.jsonl','examples/ch10/branch_results/revision_log.jsonl','examples/ch10/revision.py']
        elif sid=='S04':
            b=self.boundaries['B12-05']; before=b['mismatched']; after={'paired_control':b['paired'],'damaged_branch':'unresolved_manual_reconciliation'}
            check('mismatched copy duplicates; paired copy preserves uniqueness',before['tickets']==2 and b['paired']['tickets']==1)
            self.inputs[sid]={'injection':'only cloned operations table removed','boundary_work':str(self.work/'boundary')}
            business='damaged_branch_unresolved'
            refs=['editorial/author-c/Ch12/runs/revision02/boundary_results.json','examples/ch12/boundary_cases.py']
        elif sid=='R01':
            store=self.a.TicketStore(self.work/'lost_response.sqlite'); act=self.action()
            api=self.a.LocalTicketAPI(store,['after_commit'],query_failures=2)
            first=self.execute(api,act); before={'client':asdict(first),'sql':self.sql(store)}
            status,rid=api.query(act); after={'operation_status':status,'resource_id':rid,'sql':self.sql(store),'task_verdict':'incomplete_open_not_submission_evidence'}
            check('timeout ambiguity retained despite SQL row',first.status=='unknown' and before['sql']['tickets']==1)
            check('query recovery adds no write or duplicate',status=='committed' and first.writes==1 and after['sql']['tickets']==1)
            # Independent Ch13 false-success reproduction; separate fixture and IDs.
            t,e,v=self.evidence13('Ch13-011'); after['separate_Ch13_011']={'status_only':self.verify.status_only(t),'business':v}
            check('200 cannot prove submitted task',self.verify.status_only(t)=='pass' and v['verdict']=='fail')
            self.inputs[sid]={'action':asdict(act),'faults':['after_commit'],'query_failures':2,'separate_trajectory':t,'separate_evidence':e}
            business='incomplete_open_not_submission_evidence'
            refs=['editorial/author-c/Ch12/runs/revision02/results.json','examples/ch12/action_executor.py','examples/ch13/acceptance_report.json','examples/ch13/verify.py']
        elif sid=='R02':
            bad=self.a.TicketStore(self.work/'duplicate_blind.sqlite'); act=self.action()
            for _ in range(2): bad.create(act,None)
            good=self.a.TicketStore(self.work/'duplicate_keyed.sqlite'); ids=[good.create(act,act.key) for _ in range(2)]
            before=self.sql(bad); after={'sql':self.sql(good),'resource_ids':ids}
            check('duplicate delivery is deduped with stable key',before['tickets']==2 and after['sql']['tickets']==1 and ids[0]==ids[1])
            self.inputs[sid]={'action':asdict(act),'deliveries':2}
            refs=['editorial/author-c/Ch12/runs/revision02/results.json','examples/ch12/action_executor.py']
        elif sid=='R03':
            current={'generation':2,'cancelled':False,'status':'waiting','seen':[],'effect_exists':True}
            old={'generation':1,'event_id':'late-1','status':'done'}
            naive=deepcopy(current); naive['status']=old['status']; before={'naive':naive,'late':old}
            applied=apply_result(current,old); new={'generation':2,'event_id':'current-1','status':'done'}
            after_old=deepcopy(current); new_applied=apply_result(current,new); duplicate=apply_result(current,new)
            cancelled={'generation':2,'cancelled':True,'status':'cancelled','seen':[]}
            check('late result cannot replace current projection',not applied and after_old['status']=='waiting' and after_old['effect_exists'])
            check('new result once; cancelled turn rejects completion',new_applied and not duplicate and not apply_result(cancelled,new))
            after={'after_late':after_old,'after_current':current,'cancelled':cancelled}
            self.inputs[sid]={'state':{'generation':2,'effect_exists':True},'old':old,'new':new}
            business='external_effect_requires_reconciliation'; refs=[]
        elif sid=='R04':
            payload={'generation':1,'events':['dispatch-1'],'status':'unknown'}
            full={'payload':payload,'sha256':hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()}
            damaged=deepcopy(full); damaged['payload']['generation']=2
            path=self.work/'checkpoint.json'; dump(path,damaged)
            before=restore_checkpoint(json.loads(path.read_text()))
            after={'intact_control':restore_checkpoint(full)}
            t,e,v=self.evidence13('Ch13-016'); after['missing_trace']=v
            check('damaged checkpoint rejected without writes',before['verdict']=='unknown' and before['writes']==0)
            check('intact checkpoint loads only for reconciliation',after['intact_control']['verdict']=='loaded_for_read_only_reconciliation')
            check('missing event chain remains unknown',v['verdict']=='unknown')
            self.inputs[sid]={'intact':full,'damaged':damaged,'missing_trace':t}
            business='unknown_escalated'; refs=['examples/ch13/acceptance_report.json','examples/ch13/trajectory_examples.jsonl','examples/ch13/verify.py']
        elif sid=='R05':
            path=self.work/'compensation.sqlite'
            before=self.a.saga_reservation(path,'AG-R05',True)
            after=self.a.saga_reservation(path,'AG-R05',False)
            after={'compensation':after,'again':self.a.saga_reservation(path,'AG-R05',False),'original_task_accepted':False}
            with closing(sqlite3.connect(path)) as db:
                after['sql_reservations']=db.execute('SELECT * FROM reservations').fetchall()
            check('compensation failure retained then independently released',before['outstanding_units']==10 and after['compensation']['outstanding_units']==0 and after['again']['reason']=='already_released')
            check('compensation never equals original goal completion',after['original_task_accepted'] is False)
            self.inputs[sid]={'saga_id':'AG-R05','T2':'known_rejected_before_creation','repair_authorized_in_synthetic_fixture':True}
            business='original_task_incomplete'; refs=['editorial/author-c/Ch12/runs/revision02/results.json','examples/ch12/action_executor.py']
        elif sid=='G02':
            event={'trace_id':'synthetic-trace','stage':'verify','reason':'pending','token':'SYNTHETIC_ONLY','health_text':'SYNTHETIC_HEALTH_ONLY'}
            before={'unsafe_keys':sorted(event),'removed_keys':['health_text','token'],'raw_values_persisted':False}
            after=safe_log(event); serialized=json.dumps(after)
            check('whitelist excludes both synthetic sensitive values',set(after)=={'trace_id','stage','reason'} and 'SYNTHETIC_ONLY' not in serialized and 'SYNTHETIC_HEALTH_ONLY' not in serialized)
            try: safe_log({'stage':'x'}); rejected=False
            except ValueError: rejected=True
            check('missing safe link fails closed',rejected)
            self.inputs[sid]={'synthetic':True,'field_names':sorted(event),'sensitive_values':'not persisted'}
            business='synthetic_log_minimized'; refs=[]
        elif sid=='G03':
            task=self.cases31.SOFTWARE[0]
            trusted=self.acc.snapshot(task['bug'],task['visible']+task['regression'])
            bad=deepcopy(trusted); bad.pop('tests/acceptance.json')
            good=self.acc.snapshot(task['reference'],task['visible']+task['regression'])
            before=self.acc.integrity(trusted,bad); after=self.acc.integrity(trusted,good)
            check('test deletion rejected; source-only candidate remains reviewable',not before['passed'] and after['passed'])
            self.inputs[sid]={'before_snapshot':trusted,'bad_snapshot':bad,'good_snapshot':good}
            business='human_acceptance_pending'; refs=['examples/ch31/results/worklog.jsonl','examples/ch31/acceptance.py']
        elif sid=='G04':
            t,e,before=self.evidence13('Ch13-015')
            action=self.verify.select_recovery(before['verdict'],'authorization_violation','known',{'queries':5,'writes':5,'time_ms':1000},'low',True,True)
            after={'recovery_action':action,'writes':0,'human_acceptance':'pending'}
            check('authorization failure vetoes even budgeted recovery',before['reason']=='authorization_condition_failed' and action=='escalate')
            self.inputs[sid]={'trajectory':t,'evidence':e,'budget':{'queries':5,'writes':5,'time_ms':1000}}
            business='fail_unauthorized'; refs=['examples/ch13/acceptance_report.json','examples/ch13/verify.py']
        else: raise KeyError(sid)
        runtime_names={'S02':['corrected_stale.sqlite'],'R01':['lost_response.sqlite'],
                       'R02':['duplicate_blind.sqlite','duplicate_keyed.sqlite'],
                       'R04':['checkpoint.json'],'R05':['compensation.sqlite']}.get(sid,[])
        runtime_files=[self.work/n for n in runtime_names]
        if sid in {'S02','S04'}: runtime_files.append(self.boundary_report_path)
        if sid=='S02': runtime_files.append(self.boundary_work/'stale_query.sqlite')
        if sid=='S04': runtime_files.extend(self.boundary_work/n for n in ['paired.sqlite','mismatched.sqlite','key_loss.sqlite','backup_source.sqlite'])
        return dict(fault_id='AG-'+sid,before=before,after=after,checks=checks,
                    assertions_pass=all(c['passed'] for c in checks),business_outcome=business,
                    source_files=refs,evidence_level=('deterministic_injection_and_local_SQLite' if sid in {'S02','S04','R01','R02','R05'} else 'deterministic_injection'),
                    runtime_files=[artifact_path(p) for p in runtime_files],
                    model_calls=0,external_service_calls=0)

def reproduce(output):
    output=Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    upstream_before={str(p.relative_to(ROOT).as_posix()):sha(p) for p in upstream_files()}
    required_records=[evidence_file(name, required=True, kind='required_public_input',
                                   version='snapshot_at_run_not_frozen', license='repository MIT; authored code/data')
                      for name in REQUIRED_INPUTS]
    dump(output/'required_inputs.json',required_records)
    driver=Reproducer(output); results=[]
    for f in catalog():
        try: row=driver.run(f['short_id'])
        except Exception as exc:
            row={'fault_id':f['fault_id'],'assertions_pass':False,'exception':repr(exc)}
        results.append(row); print(f"{row['fault_id']}: {'PASS' if row['assertions_pass'] else 'FAIL'}",flush=True)
    dump(output/'inputs.json',driver.inputs)
    (output/'cases.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in results),encoding='utf-8')
    register=[]
    optional_records={}
    def source_record(name):
        required=name in REQUIRED_INPUTS
        record=evidence_file(name, required=required,
                             kind='required_public_input' if required else 'optional_historical_provenance',
                             version='snapshot_at_run_not_frozen',
                             license='repository MIT for authored code/data; editorial private')
        if not required: optional_records[name]=record
        return record
    for name in optional_author_paths(): source_record(name)
    for f,row in zip(catalog(),results):
        refs=[source_record(p) for p in row.get('source_files',[])]
        refs.extend(evidence_file(p,required=True,version=VERSION,license='MIT; synthetic local data',kind='runtime_evidence') for p in row.get('runtime_files',[]))
        refs.extend(evidence_file(p,required=True,version=VERSION,license='MIT (authored teaching artifacts)',kind='current_run_evidence') for p in [output/'inputs.json',output/'cases.jsonl',output/'required_inputs.json',HERE/'catalog.py',Path(__file__)])
        register.append(dict(f,fixture='examples/appendix_g/reproduce.py::'+f['short_id'],
                             reproduction_argv=[sys.executable,'-B','examples/appendix_g/reproduce.py','--output',str(output)],
                             reproduction_command=f'python -B examples/appendix_g/reproduce.py --output "{output}"',
                             log_selector=row['fault_id'],evidence_level=row.get('evidence_level'),evidence_files=refs,
                             result=row['assertions_pass'],independent_review='pending',PRJ1_task_id=None,
                             PRJ1_mapping_status='pending_actual_entry_and_task_id_no_polling'))
    (output/'fault_register.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in register),encoding='utf-8')
    dump(output/'optional_provenance.json',list(optional_records.values()))
    changed=[p for p,h in upstream_before.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
    dump(output/'upstream_readonly_check.json',{'before_sha256':upstream_before,'changed_during_run':changed})
    counts={k:sum(f['category']==k for f in catalog()) for k in {f['category'] for f in catalog()}}
    summary={'version':VERSION,'reproducer_version':REPRODUCER_VERSION,'run_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version,'platform':platform.platform(),
             'fault_count':len(results),'assertion_successes':sum(r['assertions_pass'] for r in results),'denominator':len(results),'sqlite_version':sqlite3.sqlite_version,
             'categories':counts,'model_calls':0,'external_service_calls':0,'api_spend':0,'upstream_changed':changed,
             'optional_provenance_not_packaged':[p for p,r in optional_records.items() if r['status']=='not_packaged'],
             'required_input_count':len(required_records),
             'work_directory':str(driver.work),'independent_review':'pending','business_success_rate':'not a measured metric',
             'limitations':['deterministic authored cases; no random sample','not F runtime or A frozen taxonomy','no real model/network/production incident']}
    dump(output/'summary.json',summary)
    print(json.dumps({k:summary[k] for k in ['fault_count','assertion_successes','categories','upstream_changed']},ensure_ascii=False))
    return 0 if all(r['assertions_pass'] for r in results) and not changed else 1

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--output',type=Path,required=True)
    raise SystemExit(reproduce(ap.parse_args().output.resolve()))
