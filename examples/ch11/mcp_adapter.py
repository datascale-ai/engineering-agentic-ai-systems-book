"""In-memory MCP 2025-06-18 message-shape demo, NOT a full MCP transport/SDK."""
from copy import deepcopy
import json
from .gateway import Rejected

VERSION = '2025-06-18'


class MemoryServer:
    def __init__(self, gateway, context):
        self.gateway, self.context = gateway, context
        self.initialized = False
        self.negotiated = False
        self.messages = []
        self.bindings = {k.replace('.', '_'): k for k in gateway._tools}

    def rpc(self, message):
        self.messages.append(deepcopy(message))
        method = message['method']
        envelope = {'jsonrpc': '2.0', 'id': message.get('id')}
        if method == 'initialize':
            self.negotiated = True
            return {**envelope, 'result': {'protocolVersion': VERSION,
                    'serverInfo': {'name': 'ch11-memory-demo', 'version': '0.1'},
                    'capabilities': {'tools': {}}}}
        if method == 'notifications/initialized' and self.negotiated:
            self.initialized = True
            return None
        if not self.initialized:
            return {**envelope, 'error': {'code': -32600, 'message': 'Not initialized'}}
        if method == 'tools/list':
            return {**envelope, 'result': {'tools': [
                {'name': name, 'description': self.gateway._tools[tid]['description'],
                 'inputSchema': self.gateway._tools[tid]['input_schema'],
                 'outputSchema': self.gateway._tools[tid]['output_schema']}
                for name, tid in self.bindings.items()
                if self.gateway._tools[tid]['status'] == 'active']}}
        if method == 'tools/call':
            params = message['params']
            tid = self.bindings.get(params['name'])
            if tid is None:
                return {**envelope, 'error': {'code': -32602, 'message': 'Unknown tool'}}
            tool = self.gateway._tools[tid]
            outcome = self.gateway.call({'call_id': str(message['id']), 'tool_ref': tid,
                'tool_version': tool['version'], 'registry_version': self.gateway.registry_version,
                'arguments': params.get('arguments')}, self.context)
            if outcome['code'] in {'INVALID_PARAMS', 'DISABLED', 'STALE_SCHEMA'}:
                return {**envelope, 'error': {'code': -32602, 'message': outcome['code']}}
            # DENIED mapping is this local teaching server's policy; no HTTP OAuth claim.
            return {**envelope, 'result': {'isError': outcome['code'] != 'OK',
                    'content': [{'type': 'text', 'text': json.dumps(outcome['result'], ensure_ascii=False)
                                 if outcome['code'] == 'OK' else outcome['code']}],
                    **({'structuredContent': outcome['result']} if outcome['code'] == 'OK' else {})}}
        return {**envelope, 'error': {'code': -32601, 'message': 'Method not found'}}


class Adapter:
    def __init__(self, server):
        self.server, self.ready = server, False
        self.catalog = {}

    def connect(self):
        reply = self.server.rpc({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
            'params': {'protocolVersion': VERSION, 'capabilities': {},
                       'clientInfo': {'name': 'ch11-client', 'version': '0.1'}}})
        result = reply.get('result', {})
        if result.get('protocolVersion') != VERSION or 'tools' not in result.get('capabilities', {}):
            raise Rejected('PROTOCOL_ERROR', 'Unsupported version or missing tools capability')
        self.server.rpc({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        listing = self.server.rpc({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'})
        self.catalog = {t['name']: t for t in listing['result']['tools']}
        self.ready = True

    def call(self, name, arguments):
        if not self.ready:
            raise Rejected('PROTOCOL_ERROR', 'Connect first')
        if name not in self.catalog:
            raise Rejected('NOT_FOUND', 'Not in bound catalog')
        return self.server.rpc({'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call',
                               'params': {'name': name, 'arguments': arguments}})
