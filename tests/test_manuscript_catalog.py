"""Check reader-facing cross references and generated whole-book material."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def catalog_module():
    path = ROOT / 'scripts/book_catalog.py'
    assert path.exists(), 'whole-book catalog checker is missing'
    spec = importlib.util.spec_from_file_location('book_catalog', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_catalog_covers_every_chapter_and_matches_generated_pages():
    book = catalog_module()
    records = book.collect(ROOT)
    assert [item['number'] for item in records] == list(range(1, 40))
    assert all(item['references'] for item in records)
    assert all(item['figures'] for item in records)
    assert all(item['tables'] for item in records)
    assert book.validate(ROOT, records) == []
    assert book.check_generated(ROOT, records) == []


def test_broken_citation_is_reported_instead_of_silently_omitted():
    book = catalog_module()
    assert any('ref-8-99' in error for error in book.citation_errors(
        '第8章', '[99](#ref-8-99)\n<a id="ref-8-1"></a>\n[8-1] Known source'))


def test_nonbibliographic_footnote_and_code_are_not_treated_as_references():
    book = catalog_module()
    source = '正文[^note]\n\n[^note]: 一般解释\n\n```text\n[8-99](#ref-8-99)\n```\n'
    assert book.citation_errors('说明页', source) == []


def test_missing_chapter_fails_loudly(tmp_path):
    book = catalog_module()
    (tmp_path / 'docs/zh').mkdir(parents=True)
    with pytest.raises(ValueError, match='39'):
        book.collect(tmp_path)


def test_new_public_materials_are_substantive_and_have_no_placeholder():
    for filename in ('reader_guide.md', 'abbreviations.md', 'appendix_e_config.md', 'appendix_f_security.md'):
        text = (ROOT / 'docs/zh' / filename).read_text()
        assert '写作占位' not in text
        assert '占位页' not in text
        assert len(text) > 1200


def test_interface_registry_matches_source_schema_declarations():
    import json
    registry = json.loads((ROOT / 'manuscript_metadata/interfaces.json').read_text())
    assert len(registry['interfaces']) == 6
    for item in registry['interfaces']:
        schema = json.loads((ROOT / item['source']).read_text())
        assert item['title'] == schema.get('title')
        assert item['schema_id'] == schema.get('$id')
        assert item['required'] == schema.get('required', [])
        assert item['version_constraint'] == schema.get('properties', {}).get('schema_version')


def test_appendix_event_example_is_valid_against_its_declared_schema():
    import json
    import re
    import jsonschema
    appendix = (ROOT / 'docs/zh/appendix_c_schemas.md').read_text()
    sample = json.loads(re.search(r'```json\n(.*?)\n```', appendix, re.S)[1])
    schema = json.loads((ROOT / 'examples/ch23/event_schema.json').read_text())
    jsonschema.validate(sample, schema)
    invalid = dict(sample, schema_version='invented-v99')
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(invalid, schema)


def test_generated_page_drift_is_reported(tmp_path):
    book = catalog_module()
    records = book.collect(ROOT)
    for filename, content in book.generated(records).items():
        path = tmp_path / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    assert book.check_generated(tmp_path, records) == []
    (tmp_path / 'docs/zh/figures_tables.md').write_text('# Stale index\n')
    assert len(book.check_generated(tmp_path, records)) == 1
    assert 'figures_tables.md' in book.check_generated(tmp_path, records)[0]


def test_relocated_caption_links_keep_the_original_asset_target():
    book = catalog_module()
    source = '[数据](../../images/ch09/Tab-09-01.csv) 与 [来源](#ref-9-1)'
    assert book.relocated_links(source, 'part3/ch09_task_decomposition_planning.md') == (
        '[数据](../images/ch09/Tab-09-01.csv) 与 '
        '[来源](part3/ch09_task_decomposition_planning.md#ref-9-1)')


def test_chapters_have_only_one_reader_caption_per_exhibit():
    import re
    book = catalog_module()
    for chapter in book.collect(ROOT):
        source = book.without_code((ROOT / chapter['file']).read_text())
        assert not re.search(r'^\*{1,2}[图表]\d+-\d+[ ：:]', source, re.M), chapter['file']
        assert not re.search(r'[图表]\d+-0\d', source), chapter['file']


def test_svg_internal_figure_numbers_match_the_reader_caption():
    import re
    from xml.etree import ElementTree
    book = catalog_module()
    for chapter in book.collect(ROOT):
        for figure in chapter['figures']:
            path = ROOT / figure['asset']
            if path.suffix != '.svg':
                continue
            visible = ' '.join(ElementTree.parse(path).getroot().itertext())
            for ch, n in re.findall(r'(?:Fig[-. ]*|图)(\d+)[-.](\d+)', visible):
                assert (int(ch), int(n)) == tuple(map(int, figure['id'].split('-')[1:])), str(path)


def test_citation_conversion_does_not_turn_code_arrays_into_links():
    book = catalog_module()
    bad = '`[31-4](#ref-31-4)`\n<a id="ref-31-4"></a>'
    assert 'inline code' in book.citation_errors('case', bad)[0]
    text = (ROOT / 'docs/zh/part8/ch31_software_knowledge_work.md').read_text()
    assert '`[31-4](#ref-31-4)`' not in text



def test_machine_catalog_is_optional_for_public_page_checks(tmp_path):
    book = catalog_module()
    records = book.collect(ROOT)
    outputs = book.generated(records)
    assert 'manuscript_metadata/catalog.json' not in outputs
    for filename, content in outputs.items():
        path = tmp_path / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    assert book.check_generated(tmp_path, records) == []


def test_reader_citations_restart_at_one_in_each_chapter():
    import re
    for path in (ROOT / 'docs/zh').glob('part*/ch*.md'):
        body, references = path.read_text().split('## 参考文献', 1)
        labels = re.findall(r'^\[(\d+)\] ', references, re.M)
        assert labels == [str(n) for n in range(1, len(labels) + 1)] and labels, path
        assert not re.search(r'\[\d+-\d+\]\(#ref-', body), path


def test_first_eight_parts_have_no_examples_repository_dependency():
    import re

    for part in range(1, 9):
        for path in (ROOT / f'docs/zh/part{part}').glob('*.md'):
            # The OpenAI Cookbook places its public reference under /examples/.
            # Keep rejecting paths into this book's examples, including its GitHub URL.
            prose = re.sub(r'https://cookbook\.openai\.com/[^\s)>]+', '', path.read_text())
            assert 'examples/' not in prose, path


def test_sample_caption_styles_keep_all_exhibits_and_stable_anchors():
    book = catalog_module()
    records = {item['number']: item for item in book.collect(ROOT)}
    for number, counts in ((1, (3, 9)), (16, (3, 8)), (22, (2, 8))):
        entry = records[number]
        assert (len(entry['figures']), len(entry['tables'])) == counts
        for key, prefix, label in (('figures', 'fig', '图'), ('tables', 'tab', '表')):
            for index, item in enumerate(entry[key], 1):
                assert item['id'] == f'{prefix}-{number}-{index}'
                assert item['label'] == f'{label}{number}.{index}'
                assert not item['title'].endswith(('。', '.'))
    # Verify migrated chapters without freezing the next batch in legacy format.
    for number in range(1, 14):
        for key, prefix, label in (('figures', 'fig', '图'), ('tables', 'tab', '表')):
            items = records[number][key]
            assert items
            for index, item in enumerate(items, 1):
                assert item['id'] == f'{prefix}-{number}-{index}'
                assert item['label'] == f'{label}{number}.{index}'


def test_part7_chinese_chapters_use_chinese_source_figures():
    import re
    from xml.etree import ElementTree
    expected = {
        28: 2,
        29: 2,
        30: 2,
    }
    for chapter, count in expected.items():
        path = next((ROOT / f'docs/zh/part7').glob(f'ch{chapter}_*.md'))
        source = path.read_text(encoding='utf-8')
        assert 'images/student_b_en/' not in source
        assets = re.findall(r'!\[[^\]]*\]\(([^)]+\.svg)\)', source)
        assert len(assets) == count
        for asset in assets:
            image = (path.parent / asset).resolve()
            root = ElementTree.parse(image).getroot()
            assert root.find('{http://www.w3.org/2000/svg}title') is not None
            visible = ' '.join(root.itertext())
            assert any('\u4e00' <= char <= '\u9fff' for char in visible)


def test_each_chapter_reference_is_cited_in_prose():
    import re

    for chapter in (ROOT / 'docs/zh').glob('part*/ch*.md'):
        body, refs = chapter.read_text(encoding='utf-8').split('## 参考文献', 1)
        body = re.sub(r'^```.*?^```[ \t]*$|`[^`\n]+`', '', body, flags=re.M | re.S)
        cited = set(re.findall(r'\[\d+\]\(#(ref-\d+-\d+)\)', body))
        listed = set(re.findall(r'<a id="(ref-\d+-\d+)"></a>', refs))
        assert cited == listed, (chapter.name, listed - cited, cited - listed)


def test_cross_chapter_catalog_links_resolve():
    import re

    root = ROOT / 'docs/zh'
    sources = {p.resolve(): p.read_text(encoding='utf-8') for p in root.rglob('*.md')}
    targets = {p: set(re.findall(r'<a id="([^"]+)"></a>', s)) for p, s in sources.items()}
    for path, source in sources.items():
        for rel, anchor in re.findall(r'\]\(([^()#\s]*?)#((?:ref|tab|fig|met)-[\d-]+)\)', source):
            target = (path.parent / rel).resolve() if rel else path
            assert anchor in targets.get(target, set()), (path.name, rel, anchor)
