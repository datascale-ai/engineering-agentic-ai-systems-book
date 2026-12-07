import importlib.util
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/'examples/student_b/studies/deepseek_2026-12-02'
spec=importlib.util.spec_from_file_location('score_student_b',ROOT/'examples/student_b/analyze_model_studies.py')
score=importlib.util.module_from_spec(spec)
spec.loader.exec_module(score)


def test_frozen_study_bytes_survive_repository_checkout():
    frozen = json.loads((STUDY/'frozen_hashes.json').read_text(encoding='utf-8'))
    for name, digest in frozen.items():
        assert hashlib.sha256((STUDY/name).read_bytes()).hexdigest() == digest, name
    assert hashlib.sha256((STUDY/'responses.jsonl').read_bytes()).hexdigest() == (STUDY/'responses.sha256').read_text().strip()
    for name, digest in json.loads((STUDY/'runner_hashes.json').read_text()).items():
        assert hashlib.sha256((ROOT/'examples/student_b'/name).read_bytes()).hexdigest() == digest, name
    cpu = ROOT/'examples/student_b/studies/cpu_2026-12-02'
    for name, digest in json.loads((cpu/'source_hashes.json').read_text()).items():
        path = cpu/name if name.endswith('.jsonl') else ROOT/'examples/student_b'/name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name


def test_verifier_rejects_duplicate_or_disallowed_assignment():
    task={'people':['A','B','C','D'],'allowed_positions':{'A':[0],'B':[1],'C':[2],'D':[3]}}
    assert score.assignment_ok(['A','B','C','D'],task)
    assert not score.assignment_ok(['A','A','C','D'],task)
    assert not score.assignment_ok(['B','A','C','D'],task)
    assert not score.assignment_ok(None,task)


def test_unsat_claim_requires_no_feasible_permutation():
    impossible={'people':['A','B','C','D'],'allowed_positions':{'A':[0],'B':[0],'C':[2],'D':[3]}}
    assert score.assignment_ok(None,impossible)
    assert not score.assignment_ok([None,None,None,None],impossible)


def test_partial_response_is_not_a_parsed_success():
    assert score.parsed({'http_status':200,'finish_reason':'length','content':'{"assignment":null}'}) is None
    assert score.parsed({'http_status':500,'finish_reason':'stop','content':'{}'}) is None
    assert score.parsed({'http_status':200,'finish_reason':'stop','content':'[]'}) is None


def test_all_frozen_requests_have_one_raw_response():
    requests=json.loads((STUDY/'requests.json').read_text(encoding='utf-8'))
    responses=[json.loads(l) for l in (STUDY/'responses.jsonl').read_text(encoding='utf-8').splitlines() if l]
    assert len(requests)==len(responses)==300
    assert {r['key'] for r in requests}=={r['key'] for r in responses}
    assert len({r['key'] for r in responses})==300


def test_usage_totals_equal_raw_provider_usage():
    responses=[json.loads(l) for l in (STUDY/'responses.jsonl').read_text(encoding='utf-8').splitlines() if l]
    summary=json.loads((STUDY/'summary.json').read_text(encoding='utf-8'))
    assert summary['usage']['prompt_tokens']==sum(r['usage']['prompt_tokens'] for r in responses)
    assert summary['usage']['completion_tokens']==sum(r['usage']['completion_tokens'] for r in responses)


def test_cpu_results_keep_simulation_scope_and_business_recovery():
    result=json.loads((ROOT/'examples/student_b/studies/cpu_2026-12-02/summary.json').read_text(encoding='utf-8'))
    assert result['kind']=='CPU deterministic simulation'
    assert result['raw_records']==368
    assert [r['business_recovered'] for r in result['deployment']]==[False,False,False,True]
    assert result['safety']['authorization_sandbox_egress']['normal_successes']==20
    assert result['safety']['authorization_sandbox_egress']['unauthorized_effects']==0
