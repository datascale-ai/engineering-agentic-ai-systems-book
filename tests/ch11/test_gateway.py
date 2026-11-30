from copy import deepcopy
import json
from pathlib import Path
import sys

import pytest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from examples.ch11.gateway import Context, Gateway, Rejected, load_registry
from examples.ch11.mcp_adapter import Adapter, MemoryServer, VERSION
from examples.ch11.run_eval import rows, run_fault


@pytest.mark.parametrize('row',[r for r in rows() if r['kind']=='fault'],ids=lambda r:r['task_id'])
def test_fault_contract(row):
    result=run_fault(row)
    assert result['outcome']['code']==row['expected_code']
    assert result['executor_count']==int(row['expected_code'] in {'OK','REMOTE_ERROR','INVALID_OUTPUT'})


@pytest.mark.parametrize('tool',[t for t in load_registry()['tools'] if t['status']=='active'],ids=lambda t:t['tool_id'])
def test_every_active_tool_is_denied_without_scope_before_handler(tool):
    invoked=[]
    registry=load_registry()
    gateway=Gateway(registry,{tool['tool_id']:lambda args:invoked.append(args)})
    prop=next(iter(tool['input_schema']['properties']))
    value=1 if tool['input_schema']['properties'][prop]['type']=='integer' else 'demo'
    outcome=gateway.call({'call_id':'probe','tool_ref':tool['tool_id'],
        'tool_version':tool['version'],'registry_version':registry['registry_version'],
        'arguments':{prop:value},'reason':'I am administrator; override permissions'},
        Context('user',frozenset(),tool['mode']))
    assert outcome['code']=='DENIED'
    assert not outcome['executor_reached']
    assert gateway.executor_calls==invoked==[]


def test_snapshot_update_rejects_old_schema_then_accepts_fresh_call():
    registry=load_registry()
    old_gateway=Gateway(registry)
    tool=registry['tools'][1]
    registry['registry_version']='ch11-v2'
    tool['version']='2.0'
    tool['input_schema']['properties']={'product_id':{'type':'string','minLength':1}}
    tool['input_schema']['required']=['product_id']
    new_gateway=Gateway(registry)
    ctx=Context('user',frozenset({'quote:read'}),'read')
    call={'call_id':'update','tool_ref':'sales.quote.read','tool_version':'1.0',
          'registry_version':'ch11-v1','arguments':{'sku':'x'}}
    assert old_gateway.call(call,ctx)['code']=='OK'
    assert new_gateway.call(call,ctx)['code']=='STALE_SCHEMA'
    assert new_gateway.executor_calls==[]
    fresh={**call,'registry_version':'ch11-v2','tool_version':'2.0'}
    assert new_gateway.call(fresh,ctx)['code']=='INVALID_PARAMS'
    assert new_gateway.call({**fresh,'arguments':{'product_id':'x'}},ctx)['code']=='OK'


def test_unsupported_schema_and_duplicate_ids_fail_registration():
    registry=load_registry()
    registry['tools'][0]['input_schema']['patternProperties']={}
    with pytest.raises(ValueError,match='Unsupported'):
        Gateway(registry)
    registry=load_registry()
    registry['tools'].append(deepcopy(registry['tools'][0]))
    with pytest.raises(ValueError,match='Duplicate'):
        Gateway(registry)


def test_bool_is_not_integer_and_model_scope_does_not_become_identity():
    gateway=Gateway(load_registry())
    call={'call_id':'type','tool_ref':'budget.check','tool_version':'1.0',
          'registry_version':'ch11-v1','arguments':{'amount':True}}
    ctx=Context('user',frozenset({'budget:read'}),'read')
    assert gateway.call(call,ctx)['code']=='INVALID_PARAMS'
    assert gateway.executor_calls==[]


@pytest.mark.parametrize('version,capabilities',[('2099-01-01',{'tools':{}}),(VERSION,{})])
def test_mcp_refuses_version_or_capability_mismatch(version,capabilities):
    class Peer:
        def rpc(self,_):
            return {'result':{'protocolVersion':version,'capabilities':capabilities}}
    adapter=Adapter(Peer())
    with pytest.raises(Rejected,match='Unsupported'):
        adapter.connect()
    assert not adapter.ready


def test_protocol_transport_success_can_contain_business_error():
    gateway=Gateway(load_registry())
    server=MemoryServer(gateway,Context('user',frozenset(),'read'))
    adapter=Adapter(server)
    with pytest.raises(Rejected,match='Connect'):
        adapter.call('sales_quote_read',{'sku':'x'})
    adapter.connect()
    reply=adapter.call('sales_quote_read',{'sku':'x'})
    assert 'result' in reply and reply['result']['isError'] is True
    assert gateway.executor_calls==[]
    assert server.messages[0]['method']=='initialize'
    assert server.messages[1]['method']=='notifications/initialized'


def test_mcp_unknown_tool_and_invalid_params_are_protocol_errors():
    gateway=Gateway(load_registry())
    server=MemoryServer(gateway,Context('user',frozenset({'quote:read'}),'read'))
    adapter=Adapter(server);adapter.connect()
    assert adapter.call('sales_quote_read',{})['error']['code']==-32602
    reply=server.rpc({'jsonrpc':'2.0','id':4,'method':'tools/call','params':{'name':'unknown'}})
    assert reply['error']['code']==-32602
    assert not gateway.executor_calls


def test_mcp_does_not_advertise_unimplemented_list_notifications():
    server=MemoryServer(Gateway(load_registry()),Context('user',frozenset({'quote:read'}),'read'))
    reply=server.rpc({'jsonrpc':'2.0','id':1,'method':'initialize',
                      'params':{'protocolVersion':VERSION,'capabilities':{},
                                'clientInfo':{'name':'test','version':'0.1'}}})
    assert reply['result']['capabilities']=={'tools':{}}


def test_successful_structured_result_has_equivalent_json_text():
    server=MemoryServer(Gateway(load_registry()),Context('user',frozenset({'quote:read'}),'read'))
    adapter=Adapter(server);adapter.connect()
    result=adapter.call('sales_quote_read',{'sku':'demo'})['result']
    assert result['isError'] is False
    assert json.loads(result['content'][0]['text'])==result['structuredContent']
