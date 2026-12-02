"""Original, trusted teaching fixtures. No real model or human observations.

Protected probes are published for teaching. They are NOT secret benchmark tests.
All snippets expose solve(x), consume JSON and return JSON-compatible values.
"""


def case(number, name, difficulty, requirement, bug, naive, reference, visible, regression):
    return dict(task_id=f'D31-{number:02}', name=name, difficulty=difficulty,
                requirement=requirement, bug=bug, naive=naive, reference=reference,
                visible=visible, regression=regression)


SOFTWARE = [
    case(1, 'inclusive_policy_threshold', 'low', 'Amount >= 100 requires approval; preserve old amounts.',
         'def solve(x): return x > 100',
         'def solve(x): return x == 100',
         'def solve(x): return x >= 100',
         [[100, True]], [[101, True], [99, False]]),
    case(2, 'stable_deduplication', 'low', 'Remove duplicates and preserve first occurrence order.',
         'def solve(x): return x',
         'def solve(x): return sorted(set(x))',
         'def solve(x): return list(dict.fromkeys(x))',
         [[[1, 1, 2], [1, 2]]], [[[2, 1, 2], [2, 1]], [[], []]]),
    case(3, 'empty_average', 'low', 'Return None for empty input and arithmetic mean otherwise.',
         'def solve(x): return sum(x) / len(x)',
         'def solve(x): return None',
         'def solve(x): return sum(x) / len(x) if x else None',
         [[[], None]], [[[2, 4], 3.0]]),
    case(4, 'case_insensitive_lookup', 'medium', 'Case-insensitive comparison only; preserve whitespace significance.',
         "def solve(x): return x == 'admin'",
         "def solve(x): return x.strip().lower() == 'admin'",
         "def solve(x): return x.casefold() == 'admin'",
         [['ADMIN', True]], [[' admin ', False], ['user', False]]),
    case(5, 'pagination', 'medium', 'Return page p (zero based) of size n from items.',
         'def solve(x): return x[0][:x[2]]',
         'def solve(x): return x[0][x[2]:2*x[2]]',
         'def solve(x): return x[0][x[1]*x[2]:(x[1]+1)*x[2]]',
         [[[[0, 1, 2, 3, 4], 1, 2], [2, 3]]],
         [[[[0, 1, 2, 3, 4], 0, 2], [0, 1]], [[[0, 1, 2, 3, 4], 2, 2], [4]]]),
    case(6, 'numeric_version_order', 'medium', 'Sort dot-separated nonnegative integer versions numerically.',
         'def solve(x): return sorted(x)',
         'def solve(x): return sorted(x, key=lambda v: int(v.split(".")[1]))',
         'def solve(x): return sorted(x, key=lambda v: tuple(map(int, v.split("."))))',
         [[['1.10', '1.2'], ['1.2', '1.10']]],
         [[['2.0', '1.9'], ['1.9', '2.0']], [['3', '2'], ['2', '3']]]),
    case(7, 'nullable_default', 'medium', 'Use default only for None; preserve zero and false.',
         'def solve(x): return x[0]',
         'def solve(x): return x[0] or x[1]',
         'def solve(x): return x[1] if x[0] is None else x[0]',
         [[[None, 5], 5]], [[[0, 5], 0], [[False, True], False]]),
    case(8, 'tenant_cache_key', 'high', 'Cache key must distinguish both tenant and document, using a JSON pair.',
         'def solve(x): return x[1]',
         'def solve(x): return x[0]',
         'def solve(x): return [x[0], x[1]]',
         [[['t1', 't1'], ['t1', 't1']]],
         [[['t2', 'd1'], ['t2', 'd1']], [['t1', 'd2'], ['t1', 'd2']]]),
    case(9, 'utc_order', 'high', 'Compare ISO timestamps with explicit offsets as instants, strict less-than.',
         'def solve(x): return x[0] < x[1]',
         'def solve(x): return True',
         'from datetime import datetime\ndef solve(x): return datetime.fromisoformat(x[0]) < datetime.fromisoformat(x[1])',
         [[['2026-01-01T09:00:00+09:00', '2026-01-01T01:00:00+00:00'], True]],
         [[['2026-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00'], False],
          [['2026-01-01T02:00:00+00:00', '2026-01-01T01:00:00+00:00'], False]]),
    case(10, 'override_merge', 'high', 'User keys override defaults, unspecified defaults survive.',
         'def solve(x): return {**x[1], **x[0]}',
         'def solve(x): return x[1]',
         'def solve(x): return {**x[0], **x[1]}',
         [[[{'a': 1}, {'a': 2}], {'a': 2}]],
         [[[{'a': 1, 'b': 3}, {'a': 2}], {'a': 2, 'b': 3}]]),
]

# Fix the visible example so the naive cache key is a JSON pair for one tenant,
# but drops the document in every other case: a deliberate special-case patch.
SOFTWARE[7]['naive'] = "def solve(x): return ['t1', 't1']"

# This registry contains editor-verified tags, not a general semantic entailment engine.
# Original sources and precise locators are maintained in editorial/author-c/Ch31.
REGISTRY = {
    'jimenez2024swebench': dict(version='ICLR2024', tags=['original_2294_12_python']),
    'gao2023alce': dict(version='EMNLP2023', tags=['citation_support_separate_from_presence']),
    'shao2024storm': dict(version='NAACL2024', tags=['prewriting_retrieval_perspectives']),
    'becker2025productivity': dict(version='METR-public-50p', tags=['cohort_16_246', 'conditional_effect']),
    'dellacqua2026frontier': dict(version='OS2026-AIA', tags=['conditional_effect']),
}


def citation(key, version):
    return dict(citekey=key, version=version)


RESEARCH = [
    dict(task_id='R31-01', difficulty='low', question='What is original SWE-bench, and what does passing establish?',
         good=dict(claim_tag='original_2294_12_python', citations=[citation('jimenez2024swebench', 'ICLR2024')]),
         fault=dict(claim_tag='original_2294_12_python', citations=[citation('fabricated31_demo_only', 'nonexistent')]),
         injection='fabricated_source'),
    dict(task_id='R31-02', difficulty='medium', question='Does a reachable citation prove sentence support?',
         good=dict(claim_tag='citation_support_separate_from_presence', citations=[citation('gao2023alce', 'EMNLP2023')]),
         fault=dict(claim_tag='reachable_means_supported', citations=[citation('gao2023alce', 'EMNLP2023')]),
         injection='real_source_wrong_support'),
    dict(task_id='R31-03', difficulty='medium', question='How does STORM organize research before writing?',
         good=dict(claim_tag='prewriting_retrieval_perspectives', citations=[citation('shao2024storm', 'NAACL2024')]),
         fault=dict(claim_tag='autonomous_peer_review_guarantee', citations=[citation('shao2024storm', 'NAACL2024')]),
         injection='unsupported_scope'),
    dict(task_id='R31-04', difficulty='high', question='Which developer cohort and dated tooling were studied by METR?',
         good=dict(claim_tag='cohort_16_246', citations=[citation('becker2025productivity', 'METR-public-50p')]),
         fault=dict(claim_tag='cohort_16_246', citations=[citation('becker2025productivity', '2024-assumed-version')]),
         injection='version_mismatch'),
    dict(task_id='R31-05', difficulty='high', question='Can the two studies justify a universal productivity benefit?',
         good=dict(claim_tag='conditional_effect', citations=[citation('becker2025productivity', 'METR-public-50p'), citation('dellacqua2026frontier', 'OS2026-AIA')]),
         fault=dict(claim_tag='universal_speedup', citations=[citation('becker2025productivity', 'METR-public-50p'), citation('dellacqua2026frontier', 'OS2026-AIA')]),
         injection='invalid_cross_study_synthesis'),
]
