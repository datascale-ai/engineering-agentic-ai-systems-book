"""Run from repository root: python -m examples.prj1.cli demo --output PATH."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys
import tempfile

from . import VERSION
from .adapters import versions
from .assistant import run

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def environment():
    import pytest
    import yaml
    return dict(python=sys.version, executable=sys.executable, platform=platform.platform(),
                pytest=pytest.__version__, pyyaml=yaml.__version__, version=VERSION,
                recorded_at=datetime.now(timezone.utc).isoformat(), source_sha256=versions())


def execute_case(case, work):
    request = case['request']
    host = read(HERE / 'fixtures/host.json')
    config = read(HERE / 'config.json')
    variant = case.get('host_variant', 'normal')
    if variant == 'unauthorized':
        host['scopes'].remove('ticket:write')
    elif variant == 'missing_approval':
        host['approvals'] = {}
    elif variant == 'wrong_approval':
        for approval in host['approvals'].values():
            approval['fingerprint'] = '0' * 64
    elif variant == 'expired_approval':
        for approval in host['approvals'].values():
            approval['expires_at'] = '2026-01-01T00:00:00+00:00'
    if case.get('remaining_budget') is not None:
        config['remaining_budget'] = case['remaining_budget']
    reports = []
    for _ in range(case.get('deliveries', 1)):
        reports.append(run(deepcopy(request), host, work / 'business.sqlite', config,
                           fault=case.get('fault', 'none')))
    write(work / 'reports.json', reports)
    (work / 'events.jsonl').write_text(''.join(json.dumps({'delivery': i+1, **event}, ensure_ascii=False) + '\n'
        for i, report in enumerate(reports) for event in report['events']), encoding='utf-8')
    write(work / 'input.json', case)
    return reports


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('command', choices=['setup', 'demo', 'regression', 'run'])
    parser.add_argument('--output', type=Path, default=Path('editorial/author-c/PRJ-1/runs'))
    parser.add_argument('--request', type=Path)
    parser.add_argument('--host', type=Path, default=HERE / 'fixtures/host.json')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f'{args.command}-', dir=args.output))
    write(work / 'environment.json', environment())
    if args.command == 'setup':
        print(json.dumps({'work': str(work.resolve()), 'status': 'dependencies_available'}))
        return 0
    if args.command in {'demo', 'run'}:
        request = read(args.request or HERE / 'fixtures/demo_request.json')
        result = run(request, read(args.host), work / 'business.sqlite', read(HERE / 'config.json'))
        write(work / 'report.json', result)
        print(json.dumps({'work': str(work.resolve()), 'verdict': result['verdict'],
                          'reason': result['reason'], 'counts': result['counts']}))
        return {'pass': 0, 'fail': 1, 'unknown': 2}[result['verdict']]
    oracle = read(HERE / 'fixtures/oracle.json')  # regression harness only; agent never reads this
    rows = []
    cases = read(HERE / 'fixtures/cases.json')
    for case in cases:
        case_dir = work / case['case_id']
        case_dir.mkdir()
        reports = execute_case(case, case_dir)
        actual = [r['verdict'] for r in reports]
        expected = oracle[case['case_id']]['verdicts']
        expected_tickets = oracle[case['case_id']]['tickets']
        expected_reason = oracle[case['case_id']]['reason']
        tickets = reports[-1]['audit_snapshot']['tenant_ticket_count']
        reason = reports[-1]['reason']
        rows.append(dict(case_id=case['case_id'], expected=expected, actual=actual,
                         matched=(actual == expected and tickets == expected_tickets and reason == expected_reason),
                         counts=[r['counts'] for r in reports], reason=reason, expected_reason=expected_reason,
                         tenant_ticket_count=tickets, expected_ticket_count=expected_tickets))
    summary = dict(evidence_level='deterministic_mock_and_real_local_sqlite',
                   case_count=len(rows), delivery_count=sum(len(r['actual']) for r in rows),
                   matched=sum(r['matched'] for r in rows), rows=rows)
    write(work / 'summary.json', summary)
    print(json.dumps({'work': str(work.resolve()), 'case_count': len(rows),
                      'matched': summary['matched'], 'delivery_count': summary['delivery_count']}))
    return 0 if all(r['matched'] for r in rows) else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
