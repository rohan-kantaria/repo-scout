# Phase 2: AI Layer — Implementation Plan

> **To implement:** Run `/execute .agents/plans/phase-2-ai-layer.md` to implement this plan step-by-step.

**Goal:** Integrate the Groq SDK to generate a README summary and AI-powered qualitative insights, then wire both into the Streamlit report card.
**Depends on:** Phase 1 — Foundation (GitHub client, URL parser, Streamlit skeleton must exist)
**Total steps:** 4

---

## Known Risks

- **README token overflow:** Large READMEs can exceed Llama 3.3's context window. Truncate README to ~12,000 characters before sending to the LLM.
- **Missing GROQ_API_KEY:** If `.env` is misconfigured, all LLM calls fail silently. Check for the key at startup and surface a clear error.
- **Empty/garbage README:** Some repos have binary content or very short READMEs. Guard with a minimum-length check and return a fallback message rather than sending junk to the LLM.
- **Ordering dependency:** The insights prompt uses repo metadata (stars, forks, last pushed). Ensure metadata is fetched before LLM calls; pass it explicitly rather than re-fetching.
- **LLM hallucination:** Insights are AI-generated — display a clear disclaimer in the UI so users know they are not ground truth.

---

## Step 1: Groq client module

**What:** Implement `src/groq_client.py` with a single `chat()` helper that wraps the Groq SDK, loads the API key from the environment, and raises a clear error if the key is missing.
**Files:**
- Create: `src/groq_client.py`
- Create: `tests/test_groq_client.py`

- [ ] Write the failing tests:
```python
# tests/test_groq_client.py
import os
import pytest
from unittest.mock import MagicMock, patch


def test_chat_returns_string_response():
    mock_message = MagicMock()
    mock_message.content = "This is an AI response."
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_completion = MagicMock()
    mock_completion.choices = [mock_choice]

    with patch("src.groq_client.Groq") as mock_groq_cls:
        mock_groq_cls.return_value.chat.completions.create.return_value = mock_completion
        with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_test"}):
            from src.groq_client import chat
            result = chat(system="You are helpful.", user="Say hello.")

    assert result == "This is an AI response."


def test_chat_raises_when_api_key_missing():
    with patch.dict(os.environ, {}, clear=True):
        # Remove GROQ_API_KEY if present
        os.environ.pop("GROQ_API_KEY", None)
        # Re-import to pick up env state
        import importlib
        import src.groq_client
        importlib.reload(src.groq_client)
        from src.groq_client import chat
        with pytest.raises(EnvironmentError, match="GROQ_API_KEY"):
            chat(system="test", user="test")
```

- [ ] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_groq_client.py -v
```
Expected: FAIL — `ImportError: cannot import name 'chat' from 'src.groq_client'`

- [ ] Implement:
```python
# src/groq_client.py
import os
from groq import Groq

MODEL = "llama-3.3-70b-versatile"
MAX_TOKENS = 1024


def chat(system: str, user: str, model: str = MODEL, max_tokens: int = MAX_TOKENS) -> str:
    """Send a chat completion request to Groq and return the response text.

    Raises EnvironmentError if GROQ_API_KEY is not set.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY is not set. Add it to your .env file."
        )

    client = Groq(api_key=api_key)
    completion = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return completion.choices[0].message.content
```

- [ ] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_groq_client.py -v
```
Expected: PASS (2/2)

- [ ] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [ ] Commit:
```bash
git add src/groq_client.py tests/test_groq_client.py
git commit -m "feat: add Groq chat client with API key validation"
```

---

## Step 2: README summarization

**What:** Implement `summarize_readme()` in `src/summarizer.py`. Truncates long READMEs to 12,000 characters, then calls the Groq client to produce a 3-5 sentence plain-English summary. Returns a fallback string if the README is empty or too short to summarize.
**Files:**
- Create: `src/summarizer.py`
- Create: `tests/test_summarizer.py`

- [ ] Write the failing tests:
```python
# tests/test_summarizer.py
import pytest
from unittest.mock import patch
from src.summarizer import summarize_readme

SAMPLE_README = """
# Requests: HTTP for Humans

Requests is a simple, yet elegant, HTTP library. It allows you to send HTTP/1.1 requests
extremely easily. Requests allows you to send HTTP/1.1 requests extremely easily.
There's no need to manually add query strings to your URLs, or to form-encode your POST data.

## Installation
pip install requests
"""


def test_summarize_readme_returns_string():
    with patch("src.summarizer.chat", return_value="Requests is a Python HTTP library."):
        result = summarize_readme(SAMPLE_README)
    assert isinstance(result, str)
    assert len(result) > 0


def test_summarize_readme_truncates_long_content():
    long_readme = "x" * 20_000
    captured = {}

    def fake_chat(system, user, **kwargs):
        captured["user"] = user
        return "Summary of truncated readme."

    with patch("src.summarizer.chat", side_effect=fake_chat):
        summarize_readme(long_readme)

    assert len(captured["user"]) < 15_000


def test_summarize_readme_returns_fallback_for_empty():
    result = summarize_readme(None)
    assert "no readme" in result.lower() or "not available" in result.lower()


def test_summarize_readme_returns_fallback_for_short_content():
    result = summarize_readme("Hi")
    assert isinstance(result, str)
    assert len(result) > 0
```

- [ ] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_summarizer.py -v
```
Expected: FAIL — `ImportError: cannot import name 'summarize_readme' from 'src.summarizer'`

- [ ] Implement:
```python
# src/summarizer.py
from src.groq_client import chat

MAX_README_CHARS = 12_000
MIN_README_CHARS = 50

SYSTEM_PROMPT = (
    "You are a technical documentation expert. Your job is to summarize GitHub "
    "README files in clear, plain English for software developers. Be concise and accurate."
)

SUMMARIZE_TEMPLATE = """Please summarize the following GitHub repository README in 3-5 sentences.
Focus on: what the project does, who it is for, and any notable features.
Do not invent information that is not in the README.

README:
{readme}
"""


def summarize_readme(readme: str | None) -> str:
    """Generate a 3-5 sentence summary of a repo's README using Groq/Llama.

    Returns a fallback message if the README is missing or too short.
    """
    if not readme or len(readme.strip()) < MIN_README_CHARS:
        return "No README available for this repository — summary cannot be generated."

    truncated = readme[:MAX_README_CHARS]
    user_message = SUMMARIZE_TEMPLATE.format(readme=truncated)
    return chat(system=SYSTEM_PROMPT, user=user_message)
```

- [ ] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_summarizer.py -v
```
Expected: PASS (4/4)

- [ ] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [ ] Commit:
```bash
git add src/summarizer.py tests/test_summarizer.py
git commit -m "feat: implement README summarization with Groq/Llama and truncation guard"
```

---

## Step 3: AI-generated qualitative insights

**What:** Implement `generate_insights()` in `src/insights.py`. Combines repo metadata and README excerpt to prompt the LLM for 2-4 qualitative bullet points about the repo's quality and character.
**Files:**
- Create: `src/insights.py`
- Create: `tests/test_insights.py`

- [ ] Write the failing tests:
```python
# tests/test_insights.py
import pytest
from unittest.mock import patch
from src.insights import generate_insights

SAMPLE_METADATA = {
    "full_name": "psf/requests",
    "description": "Python HTTP for Humans.",
    "stars": 50000,
    "forks": 9000,
    "open_issues": 200,
    "pushed_at": "2024-01-15 12:00:00",
    "html_url": "https://github.com/psf/requests",
}

SAMPLE_README = "# Requests\nRequests is a simple, yet elegant, HTTP library."


def test_generate_insights_returns_list_of_strings():
    fake_response = "- Well-maintained project\n- Widely adopted\n- Beginner-friendly"
    with patch("src.insights.chat", return_value=fake_response):
        result = generate_insights(SAMPLE_METADATA, SAMPLE_README)
    assert isinstance(result, list)
    assert all(isinstance(item, str) for item in result)
    assert len(result) >= 1


def test_generate_insights_handles_empty_readme():
    fake_response = "- Active community\n- Good documentation"
    with patch("src.insights.chat", return_value=fake_response):
        result = generate_insights(SAMPLE_METADATA, None)
    assert isinstance(result, list)


def test_generate_insights_parses_bullet_lines():
    fake_response = "- First insight\n- Second insight\n- Third insight"
    with patch("src.insights.chat", return_value=fake_response):
        result = generate_insights(SAMPLE_METADATA, SAMPLE_README)
    assert len(result) == 3
    assert result[0] == "First insight"
```

- [ ] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_insights.py -v
```
Expected: FAIL — `ImportError: cannot import name 'generate_insights' from 'src.insights'`

- [ ] Implement:
```python
# src/insights.py
from src.groq_client import chat

MAX_README_CHARS = 4_000

SYSTEM_PROMPT = (
    "You are an expert software engineer evaluating GitHub repositories. "
    "Generate concise, accurate qualitative insights based on the data provided. "
    "Do not invent statistics. Respond with exactly 2-4 bullet points starting with '- '."
)

INSIGHTS_TEMPLATE = """Analyze this GitHub repository and provide 2-4 qualitative insight bullets.
Consider: activity level, community health, documentation quality, and likely use cases.

Repository: {full_name}
Description: {description}
Stars: {stars:,} | Forks: {forks:,} | Open Issues: {open_issues:,}
Last pushed: {pushed_at}

README excerpt:
{readme_excerpt}

Respond with 2-4 bullet points starting with '- '. Be specific and grounded in the data above.
"""


def generate_insights(metadata: dict, readme: str | None) -> list[str]:
    """Generate 2-4 qualitative insight bullets about a GitHub repo.

    Returns a list of insight strings (without the leading '- ').
    """
    readme_excerpt = (readme or "")[:MAX_README_CHARS]

    user_message = INSIGHTS_TEMPLATE.format(
        full_name=metadata["full_name"],
        description=metadata.get("description") or "No description provided.",
        stars=metadata["stars"],
        forks=metadata["forks"],
        open_issues=metadata["open_issues"],
        pushed_at=str(metadata["pushed_at"])[:10],
        readme_excerpt=readme_excerpt or "No README available.",
    )

    response = chat(system=SYSTEM_PROMPT, user=user_message)

    # Parse bullet lines — strip leading "- " or "* "
    bullets = []
    for line in response.splitlines():
        line = line.strip()
        if line.startswith("- "):
            bullets.append(line[2:].strip())
        elif line.startswith("* "):
            bullets.append(line[2:].strip())
        elif line and bullets:
            # continuation of previous bullet
            bullets[-1] += " " + line

    return bullets if bullets else [response.strip()]
```

- [ ] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_insights.py -v
```
Expected: PASS (3/3)

- [ ] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [ ] Commit:
```bash
git add src/insights.py tests/test_insights.py
git commit -m "feat: implement AI-generated qualitative insights with metadata context"
```

---

## Step 4: Wire AI results into Streamlit report card

**What:** Update `src/app.py` to call `summarize_readme()` and `generate_insights()` after fetching GitHub data, and display results in a structured report card with an AI disclaimer.
**Files:**
- Modify: `src/app.py`

> Note: Streamlit UI changes are validated by running the dev server manually.

- [ ] Implement — replace `src/app.py` with the AI-wired version:
```python
# src/app.py
import os
import streamlit as st
from dotenv import load_dotenv
from src.github_client import get_repo_metadata, get_readme_content, get_language_stats
from src.summarizer import summarize_readme
from src.insights import generate_insights
from src.utils import parse_github_url

load_dotenv()

st.set_page_config(page_title="RepoScout", page_icon="🔭", layout="centered")

st.title("🔭 RepoScout")
st.caption("Instant AI-powered insights on any public GitHub repository.")

url_input = st.text_input(
    "GitHub Repository URL",
    placeholder="https://github.com/owner/repo",
)

analyze_clicked = st.button("Analyze", type="primary")

if analyze_clicked:
    if not url_input.strip():
        st.error("Please enter a GitHub repository URL.")
        st.stop()

    try:
        owner, repo = parse_github_url(url_input)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    token = os.getenv("GITHUB_TOKEN")

    with st.spinner("Fetching repository data..."):
        try:
            metadata = get_repo_metadata(owner, repo, token=token)
            readme = get_readme_content(owner, repo, token=token)
            languages = get_language_stats(owner, repo, token=token)
        except Exception as exc:
            st.error(f"GitHub API error: {exc}")
            st.stop()

    with st.spinner("Generating AI summary and insights..."):
        try:
            summary = summarize_readme(readme)
            insights = generate_insights(metadata, readme)
        except EnvironmentError as exc:
            st.error(str(exc))
            st.stop()
        except Exception as exc:
            st.error(f"AI generation error: {exc}")
            st.stop()

    # --- Report Card ---
    st.subheader(metadata["full_name"])
    if metadata["description"]:
        st.write(metadata["description"])

    col1, col2, col3 = st.columns(3)
    col1.metric("Stars", f"{metadata['stars']:,}")
    col2.metric("Forks", f"{metadata['forks']:,}")
    col3.metric("Open Issues", f"{metadata['open_issues']:,}")
    st.caption(f"Last pushed: {str(metadata['pushed_at'])[:10]}")

    st.divider()

    st.subheader("Summary")
    st.write(summary)

    st.divider()

    st.subheader("Tech Stack")
    if languages:
        total_bytes = sum(languages.values())
        for lang, count in sorted(languages.items(), key=lambda x: -x[1]):
            pct = count / total_bytes * 100
            st.write(f"- **{lang}** ({pct:.1f}%)")
    else:
        st.write("No language data available.")

    st.divider()

    st.subheader("AI Insights")
    for bullet in insights:
        st.markdown(f"- {bullet}")
    st.caption("⚠️ AI-generated insights may not be fully accurate. Verify important claims independently.")
```

- [ ] Launch dev server and verify manually:
```bash
streamlit run src/app.py
```
Expected: Paste `https://github.com/psf/requests` → click Analyze → report card shows Summary section, Tech Stack with percentages, and AI Insights bullets.

- [ ] Run full test suite:
```bash
pipenv run pytest tests/ -v --tb=short
```
Expected: All tests pass

- [ ] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [ ] Commit:
```bash
git add src/app.py
git commit -m "feat: wire AI summary and insights into Streamlit report card"
```

---

## Acceptance Criteria Checklist

- [ ] LLM generates a 3-5 sentence summary of the README
- [ ] Summary is displayed in the UI within the report card
- [ ] If no README exists, a graceful fallback message is shown
- [ ] LLM generates 2-4 insight bullets (e.g., "Well-maintained — last commit 3 days ago", "Beginner-friendly based on README tone")
- [ ] Insights are displayed in the report card alongside summary and tech stack
- [ ] Repo metadata (stars, forks, open issues, last pushed date) is used in the insights prompt
- [ ] App surfaces a clear error when GROQ_API_KEY is missing
- [ ] README is truncated before being sent to the LLM (no token overflow)
