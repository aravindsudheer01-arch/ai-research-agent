"""Exercise the real create_agent loop with a fake model HTTP service."""
import json
import httpx
import pytest
from langchain_openai import ChatOpenAI
import main


def install_model(monkeypatch, always_search=False):
    requests=[]
    def respond(request):
        payload=json.loads(request.content)
        requests.append(payload)
        assert payload.get('tool_choice') not in ('required','any')
        if len(requests)<=3 or always_search:
            message={'role':'assistant','content':None,'tool_calls':[{'id':f'call{len(requests)}','type':'function','function':{'name':'web_search','arguments':json.dumps({'query':f'robot angle {len(requests)}'})}}]}
            finish='tool_calls'
        else:
            assert any(m['role']=='tool' and 'Automation' in m['content'] for m in payload['messages'])
            message={'role':'assistant','content':'## Findings\n\nRobots support automation.'}
            finish='stop'
        return httpx.Response(200,json={'id':'test','object':'chat.completion','created':1,'model':'openai/gpt-oss-20b','choices':[{'index':0,'finish_reason':finish,'message':message}],'usage':{'prompt_tokens':10,'completion_tokens':10,'total_tokens':20}})
    model=ChatOpenAI(model='openai/gpt-oss-20b',api_key='fake',base_url='https://api.groq.com/openai/v1',http_client=httpx.Client(transport=httpx.MockTransport(respond)))
    monkeypatch.setattr(main,'create_model',lambda:model)
    monkeypatch.setattr('tools.DDGS',lambda **kw:type('Search',(),{'text':lambda self,*a,**k:[{'title':'Robots','href':'https://example.com','body':'Automation'}]})())
    return requests


def test_agent_can_search_again_then_write(monkeypatch):
    requests=install_model(monkeypatch)
    report=main.run_research('robotics')
    assert len(requests)==4
    assert report.sources==['https://example.com']
    assert 'Findings' in report.summary


def test_limit_stops_endless_search(monkeypatch):
    requests=install_model(monkeypatch,always_search=True)
    with pytest.raises(Exception,match='[Ll]imit'):
        main.run_research('robotics')
    assert len(requests)<=4
