"""Small exact-topic retriever, deliberately not a model/RAG benchmark."""
import json
from pathlib import Path


class PolicyError(ValueError):
    pass


def retrieve(root: Path, topic: str, on_date: str):
    docs = [json.loads(p.read_text(encoding='utf-8'))
            for p in sorted(root.glob('*.json'))]
    matches = [d for d in docs if d['topic'] == topic]
    if not matches:
        raise PolicyError('no_answer')
    active = [d for d in matches if d['valid_from'] <= on_date <= d['valid_until']]
    if not active:
        raise PolicyError('stale_policy')
    # No ranking trick hides competing current policy versions.
    if len(active) != 1:
        raise PolicyError('conflicting_policy')
    return active[0]
