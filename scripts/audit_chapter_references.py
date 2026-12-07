"""Audit registered sources for chapters 5–8 and 28–30; write local reports.

This source register covers those seven chapters, not the whole book.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'editorial/chapter_references'


def main():
    metadata = json.loads((ROOT / 'manuscript_metadata/chapter_references.json').read_text(encoding='utf-8'))
    OUT.mkdir(parents=True, exist_ok=True)
    by_url = {v['url']: (k, v) for k, v in metadata.items()}
    registers, used, errors = [], {}, []
    for n in [5, 6, 7, 8, 28, 29, 30]:
        path = next((ROOT / 'docs/zh').glob(f'part*/ch{n:02d}_*.md'))
        source = path.read_text(encoding='utf-8')
        body, refs = source.split('## 参考文献', 1)
        anchors = re.findall(r'<a id="ref-(\d+-\d+)"></a>', refs)
        citations = re.findall(r'\[(\d+)\]\(#ref-(\d+-\d+)\)', body)
        ref_lines = dict(re.findall(r'^\[(\d+)\] (.+)$', refs, re.M))
        for a, b in citations:
            if f'{n}-{a}' != b or b not in anchors:
                errors.append(f'{path.name}: unresolved citation {a}/{b}')
        for ident, entry in ref_lines.items():
            if ident not in {a for a, _ in citations}:
                errors.append(f'{path.name}: uncited reference {ident}')
            title, url = re.search(r'\[([^\]]+)\]\((https?://[^)]+)\)', entry).groups()
            if url not in by_url:
                errors.append(f'{path.name}: missing source metadata {url}')
                continue
            key, detail = by_url[url]
            used[key] = detail
            positions = [i for i, line in enumerate(body.splitlines(), 1) if f'[{ident}](#ref-{n}-{ident})' in line]
            registers.append({'chapter': n, 'id': ident, 'source_key': key, 'file': str(path.relative_to(ROOT)),
                              'citation_lines': positions, 'reference': entry, **detail})
        if set(anchors) != {f'{n}-{label}' for label in ref_lines}:
            errors.append(f'{path.name}: reference anchors and entries differ')
    (OUT / 'reference_register.json').write_text(json.dumps(registers, ensure_ascii=False, indent=2), encoding='utf-8')
    report = ['# 参考文献核查与使用范围', '', '核查日期逐项记录。文献与正文引用逐条关联；动态文档保留实际引用日期，不以访问年份代替出版年。', '',
              f'共{len(registers)}项章节引用，去重后{len(used)}项来源。', '',
              'OpenReview部分论坛出现浏览器验证，使用作者预印本、期刊PDF或会议论文页交叉核对；ACL论文的DOI页面访问受限时使用ACL官方条目。Chaos Engineering按2016年期刊发表信息著录，2017年为预印本上传时间。', '',
              '作者构造的案例、给定时间线与成本数字不归为文献实测结果。参考来源支持范围列在每条记录中。', '']
    bib = []
    for key, detail in sorted(used.items()):
        report += [f'## {detail["title"]}', '', f'- 作者：{detail["author"]}；年份：{detail["year"]}。',
                   f'- 主地址：{detail["url"]}', f'- 支持范围：{detail["scope"]}',
                   f'- 核查日期：{detail["checked_at"]}', f'- 核查：{detail["verification"]}', '']
        if detail.get('alternate'):
            report += [f'开放获取备选：{detail["alternate"]}', '']
        author = ' and '.join(detail['author'].split(', ')) if ',' in detail['author'] else '{' + detail['author'] + '}'
        fields = {'author': author, 'title': detail['title'], 'url': detail['url'], 'note': detail.get('venue', detail['kind'])}
        if not any(kind in detail['kind'] for kind in ('论文', '专著', '框架', '法规')):
            fields['urldate'] = detail['checked_at']
        if detail['year'].isdigit():
            fields['year'] = detail['year']
        bib.append('@misc{' + key + ',\n' + ',\n'.join('  ' + k + ' = {' + v + '}' for k, v in fields.items()) + '\n}')
    report += ['## 机器检查', '', '正文编号、引用锚点、参考条目与来源元数据逐项核对。' if not errors else '\n'.join(errors), '']
    (OUT / 'references_checked.md').write_text('\n'.join(report), encoding='utf-8')
    (OUT / 'chapter_references.bib').write_text('\n\n'.join(bib) + '\n', encoding='utf-8')
    print(json.dumps({'chapter_entries': len(registers), 'unique_sources': len(used), 'errors': errors}, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
