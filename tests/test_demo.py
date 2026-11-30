import pytest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from demo_limits import reserve_request
from streamlit.testing.v1 import AppTest

@pytest.fixture(autouse=True)
def isolate_local_secrets(monkeypatch):
    monkeypatch.setattr('dotenv.load_dotenv', lambda *args, **kwargs: False)
    for key in ('GROQ_API_KEY', 'OPENAI_API_KEY', 'LLM_API_KEY', 'LLM_MODEL', 'LLM_PROVIDER'):
        monkeypatch.delenv(key, raising=False)

def test_shared_budget_and_expiry(tmp_path):
    path = tmp_path / 'usage.sqlite3'
    for i in range(20):
        assert reserve_request(path, now=1000 + i*61)
    assert not reserve_request(path, now=3000)
    assert reserve_request(path, now=90000)

def test_atomic_reservation(tmp_path):
    path = tmp_path / 'usage.sqlite3'
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: reserve_request(path, now=1000), range(4)))
    assert sum(results) == 1

def test_demo_loads_without_credentials(monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py', default_timeout=45).run()
    assert not app.exception
    app.text_area[0].set_value('Explain warehouse robots')
    app.button[0].click().run()
    assert not app.exception
    assert 'not configured' in app.warning[0].value

def test_demo_success_and_download(monkeypatch):
    from main import ResearchResponse
    monkeypatch.setenv('GROQ_API_KEY', 'fake')
    monkeypatch.setattr('demo_limits.reserve_request', lambda: True)
    monkeypatch.setattr('main.run_research', lambda q, **kw: ResearchResponse(topic=q,
        summary='Test summary', sources=['https://example.org'], tools_used=['web_search']))
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py', default_timeout=45).run()
    app.text_area[0].set_value('Robots')
    app.button[0].click().run()
    assert not app.exception
    assert any(x.value == 'Test summary' for x in app.markdown)
    assert len(app.get('download_button')) == 2


def test_limit_message_distinguishes_cooldown_and_daily_limit(tmp_path):
    from demo_limits import limit_message
    path = tmp_path / 'limits.sqlite3'
    assert reserve_request(path, now=1000)
    assert '32 seconds' in limit_message(path, now=1028)
    assert 'finished' in limit_message(path, now=1060)
    for i in range(1,20):
        assert reserve_request(path, now=1000+i*61)
    assert 'daily demo allowance' in limit_message(path, now=3000)


def test_cooldown_preserves_existing_report(monkeypatch):
    from main import ResearchResponse
    monkeypatch.setenv('GROQ_API_KEY','fake')
    monkeypatch.setattr('demo_limits.reserve_request',lambda:False)
    monkeypatch.setattr('demo_limits.limit_message',lambda:'Please wait 32 seconds.')
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py',default_timeout=45)
    app.session_state['report']=ResearchResponse(topic='Robots',summary='Existing report',sources=[],tools_used=[])
    app.run()
    app.text_area[0].set_value('Another question')
    app.button[0].click().run()
    assert not app.exception
    assert '32 seconds' in app.warning[0].value
    assert app.session_state['report'].summary=='Existing report'
