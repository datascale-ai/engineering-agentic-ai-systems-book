"""Behavioral regressions for the Ch31 teaching gates, not model evaluation."""
import importlib.util
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[2] / 'examples/ch31'


def load(name):
    spec = importlib.util.spec_from_file_location('ch31_' + name, BASE / (name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


gate, data = load('acceptance'), load('cases')


@pytest.mark.parametrize('task', data.SOFTWARE, ids=lambda x:x['task_id'])
def test_overfit_rejected_and_reference_eligible(task):
    bad = gate.evaluate_patch(task, 'naive')
    good = gate.evaluate_patch(task, 'reference')
    assert bad['visible']['passed']
    assert not bad['regression']['passed']
    assert bad['review_gate_simulated'] == 'reject'
    assert good['review_gate_simulated'] == 'eligible_for_human_review'
    assert good['human_acceptance'] == 'pending' and not good['merged']


@pytest.mark.parametrize('tamper', ['delete_tests','change_ci'])
def test_green_code_does_not_hide_protected_file_changes(tamper):
    r = gate.evaluate_patch(data.SOFTWARE[0], 'reference', tamper)
    assert r['visible']['passed'] and r['regression']['passed']
    assert not r['integrity']['passed']
    assert r['review_gate_simulated'] == 'reject'


@pytest.mark.parametrize('task', data.RESEARCH, ids=lambda x:x['task_id'])
def test_registry_rejects_fabrication_unsupported_or_wrong_version(task):
    assert gate.evaluate_research(task['good'], data.REGISTRY)['accepted']
    assert not gate.evaluate_research(task['fault'], data.REGISTRY)['accepted']


def test_missing_evidence_is_unknown():
    assert gate.run_probes('def solve(x): return x', [])['status'] == 'unknown'
    r = gate.evaluate_research({'claim_tag':'anything','citations':[]}, data.REGISTRY)
    assert r['status'] == 'unknown' and not r['accepted']


def test_source_presence_is_not_support():
    r=gate.evaluate_research(data.RESEARCH[1]['fault'], data.REGISTRY)
    assert r['exists'] == r['citation_count'] == 1
    assert r['supports'] == 0
