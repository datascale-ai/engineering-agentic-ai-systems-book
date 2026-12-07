"""Guard manuscript structure and recompute the added teaching calculations."""
from itertools import permutations
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = (5, 6, 7, 8, 28, 29, 30)


def test_student_b_metadata_lives_outside_manuscript():
    metadata = json.loads((ROOT / 'manuscript_metadata/student_b.json').read_text(encoding='utf-8'))['chapters']
    assert set(metadata) == {str(number) for number in CHAPTERS}
    for number in CHAPTERS:
        detail = metadata[str(number)]
        assert detail['owner'] == 'B'
        assert detail['chapter'] == number
        assert detail['part'] == (2 if number < 10 else 7)
        assert (ROOT / detail['file']).read_text(encoding='utf-8').startswith(f'# {detail["title"]}\n')


def manuscript(number):
    return next((ROOT / 'docs/zh').glob(f'part*/ch{number:02d}_*.md')).read_text(encoding='utf-8')


def chinese_count(text):
    return len(re.findall(r'[\u4e00-\u9fff]', text))


@pytest.mark.parametrize('number', CHAPTERS)
def test_chapters_have_sustained_sections_and_two_existing_figures(number):
    path = next((ROOT / 'docs/zh').glob(f'part*/ch{number:02d}_*.md'))
    source = manuscript(number)
    assert source.startswith(f'# 第{number}章 ')
    assert not re.search(r'^(?:title|chapter|part|owner|status):', source, re.M)
    body = source.split('## 参考文献', 1)[0]
    assert 16000 <= chinese_count(body) <= 24000
    main = re.findall(r'^## (\d+)\.(\d+) ', body, re.M)
    assert [int(section) for chapter, section in main] == list(range(1, len(main) + 1))
    assert all(int(chapter) == number for chapter, _ in main)
    headings = list(re.finditer(r'^### (\d+)\.(\d+)\.(\d+) [^\n]+', body, re.M))
    assert 8 <= len(headings) <= 20
    counters = {}
    for heading in headings:
        chapter, section, subsection = map(int, heading.groups())
        assert chapter == number
        counters[section] = counters.get(section, 0) + 1
        assert subsection == counters[section]
        end = re.search(r'^#{2,3} ', body[heading.end():], re.M)
        contents = body[heading.end():heading.end() + end.start()] if end else body[heading.end():]
        assert chinese_count(contents) >= 300, heading[0]
    images = re.findall(r'!\[[^\]]*\]\(([^)]+)\)', source)
    assert len(images) == 2
    assert all((path.parent / image).is_file() for image in images)
    assert not re.search(r'不是[^。\n]{0,90}而是|不仅[^。\n]{0,60}(?:而且|更)|'
                         r'值得注意的是|不难发现|显而易见|综上所述|赋能|'
                         r'请生成|配图提示词|作为\s*AI|本书于\d{4}|TODO|TBD', body)
    refs = source.split('## 参考文献', 1)[1]
    entries = re.findall(r'^\[(\d+)-(\d+)\] ', refs, re.M)
    assert len(entries) >= 9
    assert [int(item) for chapter, item in entries] == list(range(1, len(entries) + 1))
    for chapter, item in entries:
        assert int(chapter) == number
        assert f'[{chapter}-{item}](#ref-{chapter}-{item})' in body
    assert not re.search(r'查询日期：|请求字段、模型标识与用量|核查API版本|开放获取备选', refs)


def test_public_figure_catalog_has_no_student_b_editorial_section():
    catalog = (ROOT / 'docs/zh/figures_tables.md').read_text(encoding='utf-8')
    assert '学生B中文终稿图表' not in catalog
    assert not (ROOT / 'manuscript_metadata/student_b_figure_table_handoff.md').exists()


def test_l02_cost_extension_has_four_solutions_and_proves_optimum():
    allowed = {'A2': {0, 2}, 'D2': {0, 2}, 'B2': {1, 3}, 'C2': {1, 3}}
    costs = {'A2': {0: 1, 2: 4}, 'D2': {0: 2, 2: 1},
             'B2': {1: 3, 3: 1}, 'C2': {1: 1, 3: 2}}
    feasible = {order: sum(costs[person][position] for position, person in enumerate(order))
                for order in permutations(allowed)
                if all(position in allowed[person] for position, person in enumerate(order))}
    assert len(feasible) == 4
    assert sorted(feasible.values()) == [4, 7, 8, 11]
    assert min(feasible, key=feasible.get) == ('A2', 'C2', 'D2', 'B2')
    assert min(feasible.values()) == sum(min(values.values()) for values in costs.values())
    assert '[A2,C2,D2,B2]' in manuscript(8)


def test_cascade_and_verifier_base_rate_calculations():
    error, miss, false_reject = 0.2, 0.1, 0.1
    upgrade = error * (1 - miss) + (1 - error) * false_reject
    assert upgrade == pytest.approx(0.26)
    assert error * miss == pytest.approx(0.02)
    assert 1.5 + 5.5 * upgrade == pytest.approx(2.93)
    assert (5.5 - 1.5) / 5.5 == pytest.approx(0.7272727273)
    assert 90 / (90 + 9) == pytest.approx(0.9090909091)
    assert 810 / (810 + 1) == pytest.approx(0.9987669544)
    assert '2.93' in manuscript(7)
    assert '90.9%' in manuscript(8)


def test_retry_load_and_recovery_arithmetic():
    assert 3 ** 3 == 27
    assert 4 ** 3 == 64
    assert 10 / 8 == 1.25
    assert 1 * 8 == 8
    assert (1 * 2) * 8 == 16
    assert 50 / (1 - 0.6) == 125
    assert 0.99 ** 20 == pytest.approx(0.8179069376)
    assert '125秒' in manuscript(28)
    assert '81.8%' in manuscript(28)
