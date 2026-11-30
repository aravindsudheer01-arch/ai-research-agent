"""A simple interface around run_research()."""
import os
import streamlit as st
from dotenv import load_dotenv
from main import run_research
from providers import ModelSettings
from documents import report_markdown, report_pdf
from demo_limits import reserve_request, limit_message
from errors import research_error_message

load_dotenv()
st.set_page_config(page_title='Research Desk', page_icon='🔎')
# Local development uses .env; hosted Streamlit uses server-side secrets.
try:
    for key in ('GROQ_API_KEY', 'OPENAI_API_KEY', 'LLM_API_KEY', 'LLM_PROVIDER', 'LLM_MODEL', 'LLM_BASE_URL'):
        if key in st.secrets:
            os.environ[key] = str(st.secrets[key])
except FileNotFoundError:
    pass

st.title('Research Desk')
st.caption('A simple AI research agent by Aravind Sudheer')
st.write('Ask a question. The agent searches the web, follows up if needed, and writes a report.')
with st.form('research'):
    query = st.text_area('What would you like to research?', max_chars=500,
                         placeholder='What are the benefits and drawbacks of warehouse robots?')
    submitted = st.form_submit_button('Research', type='primary')
st.caption('Uses search snippets. Questions go to the AI provider and search service.')

if submitted:
    if not query.strip():
        st.warning('Enter a research question first.')
    else:
        try:
            ModelSettings.from_env()
        except ValueError:
            st.warning('Live research is not configured. Add your API key on the server.')
        else:
            if not reserve_request():
                st.warning(limit_message())
            else:
                st.session_state.pop('report', None)
                try:
                    with st.spinner('Researching and writing your report…'):
                        st.session_state.report = run_research(query)
                except Exception as exc:
                    st.error(research_error_message(exc))

if 'report' in st.session_state:
    report = st.session_state.report
    st.divider()
    st.markdown(report.summary)
    with st.expander('Sources retrieved'):
        for url in report.sources:
            st.write(url)
    left, right = st.columns(2)
    left.download_button('Download Markdown', report_markdown(report),
                         file_name='research-report.md', mime='text/markdown')
    right.download_button('Download PDF', report_pdf(report),
                          file_name='research-report.pdf', mime='application/pdf')
    st.caption('Source retrieval does not verify every claim. Check important findings against the originals.')
