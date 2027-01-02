"""Keep the conclusions drawn in both editions tied to the archived examples."""
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import pytest

ROOT = Path(__file__).resolve().parents[1]


def labels(language, chapter):
    page, = (ROOT / f'docs/{language}/part3').glob(f'ch{chapter:02d}_*.md')
    paths = re.findall(r'^!\[.*?\]\(([^)]+\.svg)\)', page.read_text(encoding='utf-8'), re.M)
    svg = ET.parse(page.parent / paths[2])
    return [el.text for el in svg.findall('.//{*}text')]


@pytest.mark.parametrize('language', ['zh', 'en'])
def test_rejected_candidate_and_feasible_goal(language):
    path = ROOT / 'examples/ch09/results/worked_traces.json'
    traces = json.loads(path.read_text(encoding='utf-8'))['traces']
    trace, = [t for t in traces if t['case_id'] == 'CH09-SYN-06']
    text = labels(language, 9)
    assert any(trace['case_id'] in line for line in text)
    assert trace['static_report']['status'] in text
    assert trace['feasibility']['status'] in text


@pytest.mark.parametrize('language', ['zh', 'en'])
def test_recheck_outcomes_for_the_four_traces(language):
    path = ROOT / 'examples/ch13/acceptance_report.json'
    rows = json.loads(path.read_text(encoding='utf-8'))['rows']
    cases = {row['trajectory_id']: row for row in rows}
    text = labels(language, 13)
    translated = {'pass': '通过', 'fail': '不通过', 'unknown': '未知'}
    for suffix in ('001', '011', '017', '018'):
        case = cases[f'Ch13-{suffix}']
        result = case['initial']
        if suffix in ('017', '018'):
            assert result['verdict'] == 'unknown'
            result = case['recovery']['followup']
        verdict = result['verdict']
        expected = translated[verdict] if language == 'zh' else verdict.capitalize()
        assert text[text.index(suffix) + 2] == expected
