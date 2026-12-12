"""Build deterministic whole-book lists from the Chinese manuscript.

Run with --write after editing chapters; --check is used by tests and CI.
The machine-readable catalog.json is an ignored local output, not a CI input.
Bibliographic text is preserved. This checks local structure, not source truth
or permissions, and deliberately does not infer licenses from the repo license.
"""
from __future__ import annotations

import argparse
import json
import posixpath
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def without_code(source: str) -> str:
    lines, fence = [], None
    for line in source.splitlines():
        match = re.match(r'^\s*(`{3,}|~{3,})', line)
        if match:
            if fence is None:
                fence = match[1][0]
            elif match[1][0] == fence:
                fence = None
            lines.append('')
        else:
            lines.append(line if fence is None else '')
    return '\n'.join(lines)


def citation_errors(name: str, source: str) -> list[str]:
    clean = without_code(source)
    anchors = re.findall(r'<a id="([^"]+)"></a>', clean)
    errors = [f'{name}: citation markup inside inline code'
              for span in re.findall(r'`[^`\n]+`', clean) if re.search(r'\]\(#ref-', span)]
    errors += [f'{name}: duplicate anchor {a}' for a in set(anchors) if anchors.count(a) > 1]
    for label, target in re.findall(r'\[(\d+)\]\(#(ref-[^)]+)\)', clean):
        if target not in anchors or target.rsplit('-', 1)[-1] != label:
            errors.append(f'{name}: unresolved citation {label} -> {target}')
    if re.search(r'\[\d+-\d+\]\(#ref-', clean):
        errors.append(f'{name}: legacy chapter-prefixed citation label')
    return errors


def collect(root: Path) -> list[dict]:
    spec = root / 'manuscript_metadata/book.json'
    files = sorted((root / 'docs/zh').glob('part*/ch*.md'))
    if len(files) != 39 or not spec.is_file():
        raise ValueError('expected 39 chapters and manuscript_metadata/book.json')
    metadata = json.loads(spec.read_text(encoding='utf-8'))
    if [c['number'] for c in metadata['chapters']] != list(range(1, 40)):
        raise ValueError('expected 39 distinct chapter records in reading order')
    records = []
    for detail in metadata['chapters']:
        path = root / detail['file']
        text = path.read_text(encoding='utf-8')
        body = without_code(text).split('## 参考文献', 1)[0]
        entry = dict(detail)
        entry['figures'], entry['tables'] = [], []
        for kind, label, key in (('fig', '图', 'figures'), ('tab', '表', 'tables')):
            for match in re.finditer(r'^\*'+label+r'(\d+-\d+)　(.+)\*\s*$', body, re.M):
                ident, title = match.groups()
                item = {'id': f'{kind}-{ident}', 'label': label + ident, 'title': title}
                if kind == 'fig':
                    # Captions may precede or follow the image. Choose the nearest.
                    images = list(re.finditer(r'!\[[^\]]*\]\(([^)]+)\)', body))
                    if images:
                        image = min(images, key=lambda m: min(abs(m.end()-match.start()), abs(m.start()-match.end())))
                        item['asset'] = (path.parent / image[1]).resolve().relative_to(root.resolve()).as_posix()
                entry[key].append(item)
        reference_tail = text.split('## 参考文献', 1)[1]
        entry['reference_note'] = reference_tail.split('<a id=', 1)[0].strip()
        entry['references'] = [
            {'id': f'ref-{entry["number"]}-{ident}', 'label': ident, 'text': text}
            for ident, text in re.findall(r'^\[(\d+)\] (.+)$', text, re.M)
        ]
        records.append(entry)
    return records


def validate(root: Path, records: list[dict]) -> list[str]:
    import yaml
    errors = []
    config = yaml.safe_load((root / 'mkdocs.yml').read_text(encoding='utf-8'))
    zh_nav = config['plugins'][-1]['i18n']['languages'][0]['nav']
    labels = {}
    def walk(value):
        if isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, dict):
            for key, child in value.items():
                if isinstance(child, str):
                    labels[child] = key
                else:
                    walk(child)
    walk(zh_nav)
    for entry in records:
        path = root / entry['file']
        source = path.read_text(encoding='utf-8')
        number = entry['number']
        if not source.startswith(f'# 第{number}章 {entry["title"]}\n'):
            errors.append(f'{path}: noncanonical chapter title')
        navpath = path.relative_to(root / 'docs/zh').as_posix()
        if labels.get(navpath) != f'第{number}章：{entry["title"]}':
            errors.append(f'{path}: navigation title differs')
        errors.extend(citation_errors(str(path), source))
        for key in ('figures', 'tables', 'references'):
            prefix = {'figures': 'fig', 'tables': 'tab', 'references': 'ref'}[key]
            expected = [f'{prefix}-{number}-{i}' for i in range(1, len(entry[key])+1)]
            if [item['id'] for item in entry[key]] != expected:
                errors.append(f'{path}: nonconsecutive {key}')
            for item in entry[key]:
                if f'id="{item["id"]}"' not in source:
                    errors.append(f'{path}: missing {item["id"]}')
        for item in entry['figures']:
            if not item.get('asset') or not (root / item['asset']).is_file():
                errors.append(f'{path}: missing image for {item["id"]}')
        images = re.findall(r'!\[[^\]]*\]\(([^)]+)\)', without_code(source).split('## 参考文献')[0])
        if len(images) != len(entry['figures']):
            errors.append(f'{path}: {len(images)} images but {len(entry["figures"])} captions')
        table_count = len(re.findall(r'^[ \t]*\|[^\n]+\n[ \t]*\|[ \t]*:?-{3,}', without_code(source).split('## 参考文献')[0], re.M))
        if table_count != len(entry['tables']):
            errors.append(f'{path}: {table_count} tables but {len(entry["tables"])} captions')
    return errors


def relocated_links(text: str, chapter: str) -> str:
    """Keep links relative to docs/zh when quoting a chapter in a shared index."""
    def replace(match):
        target = match[1]
        if target.startswith(('http:', 'https:', 'mailto:', '/', 'data:')):
            return match[0]
        if target.startswith('#'):
            destination = chapter + target
        else:
            path, mark, fragment = target.partition('#')
            destination = posixpath.normpath(posixpath.join(posixpath.dirname(chapter), path))
            if mark:
                destination += '#' + fragment
        return '](' + destination + ')'
    return re.sub(r'\]\(([^)]+)\)', replace, text)


def generated(records: list[dict]) -> dict[str, str]:
    figure_lines = ['# 图表目录', '', '本目录按正文阅读顺序汇总九篇39章的现用图与表。编号链接返回正文位置；出版页码由最终排版生成。图表的数据、适用条件和来源说明随正文保留，素材许可按具体资产核对，不能由仓库代码许可推定。', '']
    ref_lines = ['# 全书参考文献索引', '', '本索引合并39章的章末书目，按章节保留引用编号、版本、访问日期与支持范围说明。同一来源可能服务于不同章节，因而保留多个使用位置；不同论文版本不自动合并。跨篇选读见[附录H](appendix_h_reading.md)。', '', '书目与原始链接的存在不代表结论已获独立复验。历史访问或核验日期沿用原记录，本次合并不改写为新的访问日期。', '']
    for entry in records:
        n = entry['number']
        target = entry['file'].removeprefix('docs/zh/')
        heading = f'## 第{n}章 {entry["title"]}'
        figure_lines += [heading, '', '| 编号 | 图题或表题 |', '| --- | --- |']
        for key in ('figures', 'tables'):
            for item in entry[key]:
                title = relocated_links(item['title'], target).replace('|', '／')
                figure_lines.append(f'| [{item["label"]}]({target}#{item["id"]}) | {title} |')
        figure_lines += ['']
        ref_lines += [heading, '', f'[返回本章]({target})。', '']
        if entry.get('reference_note'):
            ref_lines += [relocated_links(entry['reference_note'], target), '']
        for item in entry['references']:
            # Local anchors in bibliographic annotations are relative to their chapter.
            text = relocated_links(item['text'], target)
            ref_lines += [f'**[{item["label"]}]({target}#{item["id"]})** {text}', '']
    return {
        'docs/zh/figures_tables.md': '\n'.join(figure_lines).rstrip()+'\n',
        'docs/zh/reference_index.md': '\n'.join(ref_lines).rstrip()+'\n',
        'docs/zh/name_index.md': names_index(records),
    }


def names_index(records: list[dict]) -> str:
    """Index the printed leading author/organization; do not invent biographies."""
    organizations = ('National Institute of Standards and Technology',
                     'Cloud Native Computing Foundation', 'Beijing Academy of Artificial Intelligence',
                     'Open X-Embodiment', 'Temporal Technologies', 'DeepSeek-AI', 'Anthropic',
                     'OpenAI', 'Google', 'Microsoft', 'SQLite', 'OWASP', 'MITRE', 'NIST',
                     'ISO/IEC', 'IETF', 'W3C', 'CNCF', 'LiveKit', 'Pipecat', 'OpenTelemetry',
                     'Python Packaging Authority', 'Python Software Foundation', 'pytest',
                     'SLSA', 'LangChain', 'JSON Schema', 'DeepSeek API Documentation',
                     'WebRTC', 'W3C WebRTC', 'GitHub', 'AWS', 'Amazon', 'RFC Editor',
                     'OECD', 'UNESCO', 'World Health Organization', 'European Commission',
                     'Federal Reserve', 'WHO', 'Securities and Exchange Commission', 'SEC', 'Astral', 'coverage.py', 'Git',
                     'Hypothesis', 'Daily / Pipecat', 'etcd', 'Kubernetes', 'RabbitMQ',
                     'Farama Foundation', 'European Union', 'National Library of Medicine',
                     'PostgreSQL Global Development Group', 'Model Context Protocol contributors',
                     'Reactive Streams Initiative', 'DeepSeek')
    names = {}
    for chapter in records:
        target = chapter['file'].removeprefix('docs/zh/')
        for item in chapter['references']:
            text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', item['text']).lstrip('* ')
            lead = next((name for name in organizations if text.startswith(name)), None)
            if lead is None:
                comma_name = re.match(r"^([A-ZÀ-Ž][\w’'-]+),\s*((?:[A-Z]\.\s*)+|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)", text)
                initial_name = re.match(r"^([A-Z][A-Za-z’'-]+(?: [A-Z]){1,4})\.\s", text)
                if comma_name:
                    lead = comma_name[1]+' '+comma_name[2].strip().replace('.', '')
                elif initial_name:
                    lead = initial_name[1]
                else:
                    lead = re.split(r',|;|；|、|\s*[（(](?:19|20|无日期|n\.d\.)|\. \*|，', text, maxsplit=1)[0]
                lead = re.sub(r'\s+(?:与|and|&)\s+.*', '', lead).strip(' .:*')
                if len(lead) > 65:
                    lead = lead.split('. ', 1)[0]
                if len(lead) > 65:
                    raise ValueError(f'cannot identify leading author: {item["label"]}: {lead}')
            names.setdefault(lead, []).append((f'第{chapter["number"]}章，{item["label"]}', target+'#'+item['id']))
    lines = ['# 人名与机构索引', '',
             '本索引汇总九篇39章书目中的主要作者和机构，提供返回章末来源的入口。按原条目列首位作者或发布机构，不重复展开全部合作者；完整署名保留在[全书参考文献索引](reference_index.md)和原始来源中。收录不表示相关个人或机构参与、审核或认可本书。', '',
             '| 作者或机构（按书目列首位） | 章节引用入口 |', '| --- | --- |']
    for name, entries in sorted(names.items(), key=lambda item: item[0].casefold()):
        links = '、'.join(f'[{label}]({target})' for label, target in entries)
        lines.append(f'| {name} | {links} |')
    return '\n'.join(lines)+'\n'


def check_generated(root: Path, records: list[dict]) -> list[str]:
    return [f'{path}: stale or missing; run python scripts/book_catalog.py --write'
            for path, expected in generated(records).items()
            if not (root / path).is_file() or (root / path).read_text(encoding='utf-8') != expected]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    records = collect(ROOT)
    errors = validate(ROOT, records)
    if errors:
        raise SystemExit('\n'.join(errors))
    if args.write:
        (ROOT / 'manuscript_metadata/catalog.json').write_text(
            json.dumps({'chapters': records}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        for path, source in generated(records).items():
            (ROOT / path).write_text(source, encoding='utf-8')
    elif args.check:
        errors = check_generated(ROOT, records)
        if errors:
            raise SystemExit('\n'.join(errors))
    print(f'{len(records)} chapters; '+', '.join(f'{sum(len(c[k]) for c in records)} {k}' for k in ('figures', 'tables', 'references')))


if __name__ == '__main__':
    main()
