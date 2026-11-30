"""Ch11 proposal only: serial snapshot gateway, no real side effects or network."""
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import re
import yaml


class Rejected(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def validate_schema(schema):
    """Fail closed for unsupported schema vocabulary; deliberately a tiny subset."""
    supported = {'type', 'properties', 'required', 'additionalProperties',
                 'enum', 'minimum', 'minLength'}
    if not isinstance(schema, dict) or set(schema) - supported:
        raise ValueError('Unsupported schema keyword')
    typ = schema.get('type')
    if typ not in {'object', 'string', 'integer', 'boolean'}:
        raise ValueError('Unsupported type')
    if typ == 'object':
        props = schema.get('properties', {})
        required = schema.get('required', [])
        if schema.get('additionalProperties') is not False:
            raise ValueError('Closed objects required')
        if not isinstance(props, dict) or not isinstance(required, list):
            raise ValueError('Invalid object schema')
        if not set(required) <= props.keys():
            raise ValueError('Unknown required property')
        for child in props.values():
            validate_schema(child)


def validate(value, schema):
    typ = schema['type']
    valid = {'object': isinstance(value, dict), 'string': isinstance(value, str),
             'integer': type(value) is int, 'boolean': type(value) is bool}[typ]
    if not valid:
        return False
    if 'enum' in schema and value not in schema['enum']:
        return False
    if typ == 'integer' and value < schema.get('minimum', value):
        return False
    if typ == 'string' and len(value) < schema.get('minLength', 0):
        return False
    if typ == 'object':
        props = schema['properties']
        if not set(schema.get('required', [])) <= value.keys():
            return False
        if set(value) - props.keys():
            return False
        return all(validate(v, props[k]) for k, v in value.items())
    return True


@dataclass(frozen=True)
class Context:
    """Constructed by trusted host, never deserialized from model arguments."""
    subject: str
    scopes: frozenset[str]
    allowed_mode: str


def load_registry():
    return yaml.safe_load(Path(__file__).with_name('tool_registry.yaml').read_text(encoding='utf-8'))


class Gateway:
    def __init__(self, registry, handlers=None):
        self._registry = deepcopy(registry)
        self.registry_version = registry['registry_version']
        self._tools = {}
        for tool in self._registry['tools']:
            if tool['tool_id'] in self._tools:
                raise ValueError('Duplicate stable tool_id')
            if tool['mode'] not in {'read', 'write'} or tool['status'] not in {'active', 'disabled'}:
                raise ValueError('Invalid trusted policy')
            validate_schema(tool['input_schema'])
            validate_schema(tool['output_schema'])
            self._tools[tool['tool_id']] = tool
        self.handlers = dict(handlers or {})  # explicit trusted registration only
        self.executor_calls = []

    def resolve(self, ref):
        if not isinstance(ref, str):
            raise Rejected('NOT_FOUND', 'Invalid tool reference')
        if ref in self._tools:
            return self._tools[ref]
        matches = [t for t in self._tools.values() if t['name'] == ref]
        if not matches:
            raise Rejected('NOT_FOUND', 'Unknown tool')
        if len(matches) != 1:
            raise Rejected('AMBIGUOUS', 'Use a stable fully qualified tool_id')
        return matches[0]

    def call(self, call, context):
        stage, reached, tid = 'resolve', False, None
        try:
            tool = self.resolve(call.get('tool_ref'))
            tid = tool['tool_id']
            stage = 'catalog'
            if tool['status'] != 'active':
                raise Rejected('DISABLED', 'Tool unavailable')
            if (call.get('registry_version') != self.registry_version or
                    call.get('tool_version') != tool['version']):
                raise Rejected('STALE_SCHEMA', 'Refresh, regenerate and reauthorize')
            stage = 'input'
            if not validate(call.get('arguments'), tool['input_schema']):
                raise Rejected('INVALID_PARAMS', 'Input rejected')
            stage = 'authorization'
            # No description, reason or model-supplied scope is consulted here.
            if (not context.subject or tool['mode'] != context.allowed_mode or
                    not set(tool['required_scopes']) <= context.scopes):
                raise Rejected('DENIED', 'Trusted policy denied')
            stage, reached = 'executor', True
            self.executor_calls.append({'call_id': call.get('call_id'), 'tool_id': tid})
            handler = self.handlers.get(tid)
            result = handler(deepcopy(call['arguments'])) if handler else {'status': 'mock_ok', 'tool_id': tid}
            stage = 'output'
            if not validate(result, tool['output_schema']):
                raise Rejected('INVALID_OUTPUT', 'Do not treat malformed output as success')
            code = 'OK'
        except Rejected as exc:
            code, result = exc.code, None
        except Exception:
            # Deliberately do not leak exception text or credentials.
            code, result = ('REMOTE_ERROR' if reached else 'INVALID_PARAMS'), None
        return {'call_id': call.get('call_id'), 'tool_id': tid, 'code': code,
                'stage': stage, 'executor_reached': reached, 'result': result}


def tokens(text):
    return set(re.findall(r'[a-z]+', text.lower()))


def select(query, candidates, context, group):
    """Identical lexical scores; contract adds trusted metadata filters and tie rejection."""
    pool = candidates
    if group == 'contract':
        pool = [t for t in pool if t['status'] == 'active' and
                t['mode'] == context.allowed_mode and
                set(t['required_scopes']) <= context.scopes]
    ranked = sorted(((len(tokens(query) & tokens(t['name'] + ' ' + t['description'])), i, t)
                     for i, t in enumerate(pool)), key=lambda x: (-x[0], x[1]))
    if not ranked or ranked[0][0] == 0:
        return None
    if group == 'contract' and len(ranked) > 1 and ranked[0][0] == ranked[1][0]:
        return None
    return ranked[0][2]['tool_id']
