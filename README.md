# Research Desk — a small AI research agent

A beginner-friendly Python project using **LangChain, Groq and Streamlit**. Ask a question, let the agent search and follow up, and download its report as Markdown or PDF.

## Example run

![Research Desk with a robotics research question](docs/images/research-desk.jpg)

![The generated predictive-maintenance report](docs/images/research-report.jpg)

Actual Streamlit screenshots from a live Groq/search run on 30 November 2026. The report is AI-generated from search snippets, not independently fact-checked. Markdown and PDF downloads are available in the app.

## The core idea

```
Question → model chooses a search → Python runs the tool
                   ↑                       ↓
                   └──── search results ───┘
                   ↓ when ready
             Markdown report → download
```

`create_agent()` manages this loop. The model decides what to search and whether another search is useful. Python supplies the tool, executes it, and enforces limits. This is one agent with one tool, not a multi-agent system.

Start reading **main.py**:

1. `SYSTEM_PROMPT` describes the research task.
2. `build_agent()` connects the model, `web_search` and built-in call limits.
3. `run_research()` sends the question and gets the final answer. It collects actual search URLs for the source list.

The final answer is Markdown, so there is no extra JSON-formatting call or forced report tool. `ResearchResponse` simply packages the answer for the UI; it does not validate factual accuracy.

## Run

Use Python 3.12:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Edit .env and add GROQ_API_KEY. Never commit your key.
streamlit run app.py
```

In the existing development checkout:

```bash
.venv312/bin/python -m streamlit run app.py
```

For terminal-only use, run `python main.py`. It saves `outputs/research-report.md`.

## Small file guide

| File | Responsibility |
|---|---|
| main.py | Define and invoke the LangChain agent |
| tools.py | The web search function |
| providers.py | Configure Groq or another provider |
| app.py | Question box, report display and download buttons |
| documents.py | Markdown and basic PDF exports |
| demo_limits.py | Shared demo request allowance |
| errors.py | Safe, readable error messages |

`reporting.py` and `storage.py` are retained utilities from the original version; the simplified app does not need them.

## Provider settings

Groq is the default, using `openai/gpt-oss-20b` on Groq's endpoint. This uses your Groq key, not OpenAI credits.

| Provider | Environment settings |
|---|---|
| Groq | LLM_PROVIDER=groq, GROQ_API_KEY, LLM_MODEL |
| OpenAI | LLM_PROVIDER=openai, OPENAI_API_KEY, LLM_MODEL |
| Other compatible API | LLM_PROVIDER=compatible, LLM_API_KEY, LLM_MODEL, LLM_BASE_URL |

When switching, change the provider **and** model. The endpoint must support OpenAI-style chat completions and tool calling. No automatic paid fallback is configured.

## Limits and honest limitations

- At most 4 model calls and 2 search-tool calls per research run, enforced by LangChain middleware. Further search requests receive a tool-limit message so the model can finish its report. Search itself retries once after a failure.
- Each model response is capped at 2,048 tokens; calls time out after 45 seconds, with no automatic model retries.
- Search returns at most 3 snippets per call, each capped at 1,200 characters. The agent does not read full webpages.
- The Streamlit demo allows one request per minute and 20 per rolling day using local SQLite. This is for one deployment with shared local storage; redeploys may reset it. CLI runs do not use this allowance.
- These limits reduce usage but cannot guarantee a free-tier request will succeed. Account token quotas still apply. A limit or provider failure displays an error; no partial-report recovery or custom pacing is included.
- The source list contains URLs actually retrieved. It does not validate claims or guarantee all links within model-written prose are correct.
- PDF export supports basic headings and plain text, not full Markdown layout. English reports work best.
- The app sends your question to the model and search provider. Keys stay on the server; do not include confidential information in questions.

## Test and publish

```bash
python -m pip install pytest
python -m pytest -q
```

Tests cover the actual LangChain loop with mocked HTTP responses, follow-up searches, stopping limits, source collection, provider switching, exports and Streamlit interactions. They do not replace a live provider test.

To publish later, deploy `app.py` on Streamlit Community Cloud using Python 3.12, add your provider settings as server-side secrets, and link the app from your portfolio. GitHub Pages cannot run this Python backend. Keep `.env` and `.streamlit/secrets.toml` out of Git.

For an interview: “The model chooses search queries; LangChain runs the tool loop; my Python code supplies the tool, limits and report interface.”
