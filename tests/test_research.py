from unittest.mock import Mock
import pytest
from langchain_core.messages import AIMessage, ToolMessage
import main


def test_report_uses_actual_sources(monkeypatch):
    messages = [ToolMessage(content='[{"href":"https://example.com"}]',name='web_search',tool_call_id='1'), AIMessage(content='## Findings\nEvidence-based report')]
    agent=Mock(invoke=Mock(return_value={'messages':messages}))
    monkeypatch.setattr(main,'build_agent',lambda:agent)
    report=main.run_research('Robots')
    assert report.sources==['https://example.com']
    assert report.summary.startswith('## Findings')


@pytest.mark.parametrize('query',['',' ','x'*501])
def test_invalid_query_never_builds_agent(monkeypatch,query):
    build=Mock()
    monkeypatch.setattr(main,'build_agent',build)
    with pytest.raises(ValueError): main.run_research(query)
    build.assert_not_called()


def test_no_evidence_does_not_become_researched_report(monkeypatch):
    monkeypatch.setattr(main,'build_agent',lambda:Mock(invoke=Mock(return_value={'messages':[AIMessage(content='An unsupported answer')]})))
    with pytest.raises(RuntimeError,match='No web evidence'): main.run_research('Robots')


def test_downloads():
    from documents import report_markdown, report_pdf
    r=main.ResearchResponse(topic='Robots',summary='## Findings\n\nRobots & tools.',sources=['https://example.com'],tools_used=['web_search'])
    assert 'https://example.com' in report_markdown(r)
    assert report_pdf(r).startswith(b'%PDF')
