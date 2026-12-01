"""A distributable source package must run all faults without private reports."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('_appendix_g_packaging_test', ROOT/'examples/appendix_g/reproduce.py')
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


@pytest.fixture
def source_bundle(tmp_path):
    """Independent packaging rule: source/fixtures only; no generated results."""
    target = tmp_path/'clean-source'
    for chapter in ('ch09','ch10','ch11','ch12','ch13','ch31','ch32','appendix_g'):
        source = ROOT/'examples'/chapter
        for path in source.rglob('*'):
            relative = path.relative_to(source)
            if (not path.is_file() or path.suffix not in {'.py','.json','.jsonl','.yaml'}
                    or any(part.startswith('.') or part in {'results','branch_results','__pycache__'} for part in relative.parts)
                    or path.name == 'acceptance_report.json'):
                continue
            dest = target/'examples'/chapter/relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
    # Run the existing behavioral tests in the packaged checkout too, avoiding a
    # recursive invocation of this packaging regression module.
    tests = target/'tests/appendix_g'
    tests.mkdir(parents=True)
    shutil.copyfile(ROOT/'tests/appendix_g/test_recovery_guards.py', tests/'test_recovery_guards.py')
    assert not (target/'editorial').exists()
    assert not (target/'private_materials').exists()
    assert not list(target.glob('examples/*/results'))
    return target


def run_in_bundle(source, argv, log, *, expected=0):
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
    completed = subprocess.run([sys.executable,'-B',*map(str,argv)], cwd=source, env=env,
                               capture_output=True, text=True, encoding='utf-8', timeout=60)
    log.with_suffix('.stdout.log').write_text(completed.stdout, encoding='utf-8')
    log.with_suffix('.stderr.log').write_text(completed.stderr, encoding='utf-8')
    assert completed.returncode == expected, completed.stdout + completed.stderr
    return completed


def test_clean_source_bundle_executes_all_faults_and_original_guards(source_bundle, tmp_path):
    # Deliberately outside ROOT to exercise Linux pytest's usual temp directory
    # placement, which the original relative_to(ROOT) could not accommodate.
    out = tmp_path/'outside-checkout-output'
    run_in_bundle(source_bundle, ['examples/appendix_g/reproduce.py','--output',out], tmp_path/'driver')
    rows = [json.loads(line) for line in (out/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
    assert {r['fault_id'] for r in rows} == {f['fault_id'] for f in driver.catalog()}
    assert len(rows) == 24 and all(r['checks'] and r['assertions_pass'] for r in rows)
    summary = json.loads((out/'summary.json').read_text(encoding='utf-8'))
    assert summary['assertion_successes'] == summary['denominator'] == 24
    assert summary['upstream_changed'] == []
    optional = json.loads((out/'optional_provenance.json').read_text(encoding='utf-8'))
    author_reports = [r for r in optional if r['path'].startswith('editorial/')]
    assert len(author_reports) == 23
    assert all(r['status']=='not_packaged' and r['sha256'] is None and not r['required']
               and r['verification']=='not_verified' for r in author_reports)
    # Historical public results were omitted too; current executed mechanisms
    # must not silently claim those earlier outputs were checked.
    assert any(r['path'].startswith('examples/') and r['status']=='not_packaged' for r in optional)
    register = [json.loads(line) for line in (out/'fault_register.jsonl').read_text(encoding='utf-8').splitlines()]
    for fault in register:
        assert fault['result'] is True
        for evidence in fault['evidence_files']:
            if evidence['status'] == 'not_packaged':
                assert not evidence['required'] and evidence['sha256'] is None
            else:
                path = Path(evidence['path'])
                if not path.is_absolute(): path = source_bundle/path
                assert hashlib.sha256(path.read_bytes()).hexdigest() == evidence['sha256']
                assert evidence['verification'] == 'bytes_only_not_semantic_validation'
    for row in rows:
        if row['fault_id'] in {'AG-S02','AG-S04'}:
            fault = next(f for f in register if f['fault_id']==row['fault_id'])
            assert any(r['kind']=='runtime_evidence' and r['path'].endswith('boundary_results.json')
                       and r['status']=='content_hashed' for r in fault['evidence_files'])
    junit = tmp_path/'original-guards.xml'
    run_in_bundle(source_bundle, ['-m','pytest','tests/appendix_g/test_recovery_guards.py','-q',
                            '-o',f'cache_dir={tmp_path / "nested-cache"}',
                            '--basetemp',tmp_path/'nested-pytest-tmp', '--junitxml',junit], tmp_path/'original-guards')
    cases = ElementTree.parse(junit).findall('.//testcase')
    assert len(cases) == 29
    assert all(case.find(tag) is None for case in cases for tag in ('failure','error','skipped'))
    assert not (source_bundle/'editorial').exists()


def test_missing_public_runtime_input_still_fails(source_bundle, tmp_path):
    # Remove only the freshly copied synthetic package's file.
    (source_bundle/'examples/ch11/tool_registry.yaml').unlink()
    out = tmp_path/'missing-input-output'
    completed = run_in_bundle(source_bundle, ['examples/appendix_g/reproduce.py','--output',out],
                              tmp_path/'missing-input', expected=1)
    assert 'Required reproduction inputs are missing: examples/ch11/tool_registry.yaml' in completed.stderr
    assert not (out/'summary.json').exists()
    assert ': PASS' not in completed.stdout


def test_clean_bundle_does_not_hide_a_failed_fault_assertion(source_bundle, tmp_path):
    path = source_bundle/'examples/ch13/mock_snapshots.json'
    snapshots = json.loads(path.read_text(encoding='utf-8'))
    # Remove the intended authorization fault. G04 must now FAIL rather than
    # skip or use an ignored historical report to fabricate the expected result.
    for obj in snapshots['Ch13-015']['initial']['objects']: obj['authorized'] = True
    path.write_text(json.dumps(snapshots), encoding='utf-8')
    out = tmp_path/'failed-assertion-output'
    run_in_bundle(source_bundle, ['examples/appendix_g/reproduce.py','--output',out],
                  tmp_path/'failed-assertion', expected=1)
    rows = [json.loads(line) for line in (out/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(rows)==24
    failed = next(r for r in rows if r['fault_id']=='AG-G04')
    assert failed['assertions_pass'] is False and failed['checks']
    assert any(not check['passed'] for check in failed['checks'])
    summary = json.loads((out/'summary.json').read_text(encoding='utf-8'))
    assert summary['denominator']==24 and summary['assertion_successes']==23


@pytest.mark.parametrize('present',[False,True])
def test_optional_report_is_honestly_labeled(tmp_path, present):
    path = tmp_path/'optional-report.md'
    if present: path.write_text('Unreviewed author claim, not verified by file existence.', encoding='utf-8')
    record = driver.evidence_file(path, required=False, kind='optional_historical_provenance',
                                  version='test', license='synthetic')
    assert record['status'] == ('content_hashed' if present else 'not_packaged')
    assert record['sha256'] == (hashlib.sha256(path.read_bytes()).hexdigest() if present else None)
    assert record['verification'] == ('bytes_only_not_semantic_validation' if present else 'not_verified')
    if not present:
        with pytest.raises(FileNotFoundError, match='Required reproduction input/evidence is missing'):
            driver.evidence_file(path, required=True, kind='required_public_input', version='test', license='synthetic')
