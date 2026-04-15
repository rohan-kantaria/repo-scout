# Phase 3: UI Polish — Implementation Plan

> **To implement:** Run `/execute .agents/plans/phase-3-ui-polish.md` to implement this plan step-by-step.

**Goal:** Add styled report card layout, loading spinners with button disable, and comprehensive error handling for all failure modes (invalid URL, private repos, missing README, API rate limits).
**Depends on:** Phase 2 — AI Layer (summarizer, insights, and wired Streamlit app must exist)
**Total steps:** 4

---

## Known Risks

- **Invalid URL edge cases:** Users may paste github.com/user (no repo), github.com/user/repo/issues (subpaths), or URLs without `https://`. All must be caught at parse time — existing `parse_github_url()` handles this but needs a test for the subpath case.
- **Private vs. non-existent repos:** Both return 404 from GitHub. Error message should mention that private repos are not supported, not just "repo not found."
- **Concurrent partial failures:** README fetch may succeed while language stats times out. The app must not show a partial report silently — surface per-section fallbacks.
- **Duplicate Analyze clicks:** Without disabling the button, users can trigger multiple simultaneous requests. Use `st.session_state` to track in-progress state.
- **Rate limit UX:** GitHub returns 403 on rate limit; error message must distinguish this from a 401 auth failure and tell the user when they can retry.

---

## Step 1: Error classification helper

**What:** Implement `src/error_handler.py` with `classify_github_error()` that inspects a `GithubException` and returns a human-readable message string. This keeps error logic out of `app.py`.
**Files:**
- Create: `src/error_handler.py`
- Create: `tests/test_error_handler.py`

- [x] Write the failing tests:
```python
# tests/test_error_handler.py
from unittest.mock import MagicMock
from src.error_handler import classify_github_error


def _make_exc(status: int, data: str = "") -> MagicMock:
    exc = MagicMock()
    exc.status = status
    exc.data = data
    return exc


def test_404_returns_not_found_message():
    result = classify_github_error(_make_exc(404))
    assert "not found" in result.lower() or "private" in result.lower()


def test_403_returns_rate_limit_message():
    result = classify_github_error(_make_exc(403))
    assert "rate limit" in result.lower() or "forbidden" in result.lower()


def test_401_returns_auth_message():
    result = classify_github_error(_make_exc(401))
    assert "token" in result.lower() or "authentication" in result.lower() or "unauthorized" in result.lower()


def test_unknown_status_returns_generic_message():
    result = classify_github_error(_make_exc(500))
    assert isinstance(result, str)
    assert len(result) > 0


def test_value_error_returns_url_message():
    from src.error_handler import classify_value_error
    result = classify_value_error(ValueError("Invalid GitHub URL: 'bad'"))
    assert "url" in result.lower() or "invalid" in result.lower()
```

- [x] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_error_handler.py -v
```
Expected: FAIL — `ImportError: cannot import name 'classify_github_error' from 'src.error_handler'`

- [x] Implement:
```python
# src/error_handler.py
from github import GithubException


def classify_github_error(exc: GithubException) -> str:
    """Return a human-readable error message for a GithubException."""
    status = getattr(exc, "status", None)

    if status == 404:
        return (
            "Repository not found. Check the URL is correct and the repo is public. "
            "Private repositories are not supported."
        )
    if status == 403:
        return (
            "GitHub API rate limit exceeded or access forbidden. "
            "Set a GITHUB_TOKEN in your .env file to increase your rate limit (5,000 req/hr). "
            "If you already have a token, wait 60 minutes and try again."
        )
    if status == 401:
        return (
            "GitHub authentication failed. Your GITHUB_TOKEN may be invalid or expired. "
            "Check your .env file."
        )
    return f"GitHub API error (HTTP {status}): {exc}"


def classify_value_error(exc: ValueError) -> str:
    """Return a human-readable error message for a URL ValueError."""
    return (
        f"Invalid GitHub URL. Please paste a URL like: https://github.com/owner/repo\n"
        f"Detail: {exc}"
    )
```

- [x] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_error_handler.py -v
```
Expected: PASS (5/5)

- [x] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [x] Commit:
```bash
git add src/error_handler.py tests/test_error_handler.py
git commit -m "feat: add GitHub error classification helper with rate limit and auth messages"
```

---

## Step 2: Session state and button disable

**What:** Update `src/app.py` to use `st.session_state` to disable the Analyze button while a request is in progress, preventing duplicate submissions.
**Files:**
- Modify: `src/app.py`

> Note: Streamlit UI state is validated manually by running the dev server.

- [x] Implement — update the top of `src/app.py` to add session state initialization and disabled button logic:
```python
# src/app.py
import os
import streamlit as st
from dotenv import load_dotenv
from github import GithubException
from src.github_client import get_repo_metadata, get_readme_content, get_language_stats
from src.summarizer import summarize_readme
from src.insights import generate_insights
from src.utils import parse_github_url
from src.error_handler import classify_github_error, classify_value_error

load_dotenv()

st.set_page_config(page_title="RepoScout", page_icon="🔭", layout="centered")

st.title("🔭 RepoScout")
st.caption("Instant AI-powered insights on any public GitHub repository.")

# Session state: track whether analysis is in progress
if "analyzing" not in st.session_state:
    st.session_state.analyzing = False

url_input = st.text_input(
    "GitHub Repository URL",
    placeholder="https://github.com/owner/repo",
    disabled=st.session_state.analyzing,
)

analyze_clicked = st.button(
    "Analyzing..." if st.session_state.analyzing else "Analyze",
    type="primary",
    disabled=st.session_state.analyzing,
)

if analyze_clicked and not st.session_state.analyzing:
    st.session_state.analyzing = True
    st.rerun()

if st.session_state.analyzing:
    if not url_input.strip():
        st.session_state.analyzing = False
        st.error("Please enter a GitHub repository URL.")
        st.stop()

    try:
        owner, repo = parse_github_url(url_input)
    except ValueError as exc:
        st.session_state.analyzing = False
        st.error(classify_value_error(exc))
        st.stop()

    token = os.getenv("GITHUB_TOKEN")

    with st.spinner("Fetching repository data from GitHub..."):
        try:
            metadata = get_repo_metadata(owner, repo, token=token)
        except GithubException as exc:
            st.session_state.analyzing = False
            st.error(classify_github_error(exc))
            st.stop()
        except Exception as exc:
            st.session_state.analyzing = False
            st.error(f"Unexpected error fetching metadata: {exc}")
            st.stop()

        try:
            readme = get_readme_content(owner, repo, token=token)
        except GithubException:
            readme = None  # Non-fatal: show warning, continue

        try:
            languages = get_language_stats(owner, repo, token=token)
        except GithubException:
            languages = {}  # Non-fatal: show warning, continue

    with st.spinner("Generating AI summary and insights (this may take a few seconds)..."):
        try:
            summary = summarize_readme(readme)
            insights = generate_insights(metadata, readme)
        except EnvironmentError as exc:
            st.session_state.analyzing = False
            st.error(str(exc))
            st.stop()
        except Exception as exc:
            st.session_state.analyzing = False
            st.error(f"AI generation error: {exc}")
            st.stop()

    st.session_state.analyzing = False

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
        st.warning("No language breakdown available for this repository.")

    if readme is None:
        st.info("This repository has no README — summary is based on metadata only.")

    st.divider()

    st.subheader("AI Insights")
    for bullet in insights:
        st.markdown(f"- {bullet}")
    st.caption(
        "⚠️ AI-generated insights may not be fully accurate. "
        "Verify important claims independently."
    )
```

- [x] Launch dev server and verify:
```bash
streamlit run src/app.py
```
Expected:
  - Button shows "Analyzing..." and is disabled while request is in progress
  - Pasting `https://github.com/psf/requests` → full report card appears
  - Pasting `https://gitlab.com/foo/bar` → clear URL error message
  - Pasting `https://github.com/this-user-does-not-exist-xyz/repo` → clear "not found / private repo" message

- [x] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [x] Commit:
```bash
git add src/app.py
git commit -m "feat: add session state button disable and per-section error handling"
```

---

## Step 3: Styled report card layout

**What:** Add a styled container and custom CSS to give the report card a polished appearance — card background, section headers with icons, and a link to the original repo.
**Files:**
- Modify: `src/app.py`

> Note: Styling is validated manually via the dev server.

- [x] Implement — insert custom CSS and wrap the report card in a styled container. Replace the report card section in `src/app.py` (after `st.session_state.analyzing = False`) with:
```python
    # --- Custom CSS ---
    st.markdown("""
    <style>
    .report-card {
        background-color: #f8f9fa;
        border-radius: 12px;
        padding: 1.5rem;
        margin-top: 1rem;
        border: 1px solid #e0e0e0;
    }
    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
        color: #1f2937;
    }
    .metric-label {
        font-size: 0.8rem;
        color: #6b7280;
    }
    </style>
    """, unsafe_allow_html=True)

    # --- Report Card ---
    with st.container():
        st.markdown('<div class="report-card">', unsafe_allow_html=True)

        # Header
        st.subheader(f"[{metadata['full_name']}]({metadata['html_url']})")
        if metadata["description"]:
            st.write(metadata["description"])

        col1, col2, col3 = st.columns(3)
        col1.metric("⭐ Stars", f"{metadata['stars']:,}")
        col2.metric("🍴 Forks", f"{metadata['forks']:,}")
        col3.metric("🐛 Open Issues", f"{metadata['open_issues']:,}")
        st.caption(f"Last pushed: {str(metadata['pushed_at'])[:10]}")

        st.divider()

        # Summary
        st.markdown("**📄 Summary**")
        st.write(summary)
        if readme is None:
            st.info("ℹ️ No README found — summary is based on metadata only.")

        st.divider()

        # Tech Stack
        st.markdown("**🛠 Tech Stack**")
        if languages:
            total_bytes = sum(languages.values())
            for lang, count in sorted(languages.items(), key=lambda x: -x[1]):
                pct = count / total_bytes * 100
                st.write(f"- **{lang}** ({pct:.1f}%)")
        else:
            st.warning("No language breakdown available.")

        st.divider()

        # AI Insights
        st.markdown("**🤖 AI Insights**")
        for bullet in insights:
            st.markdown(f"- {bullet}")
        st.caption(
            "⚠️ AI-generated. May not be fully accurate — verify independently."
        )

        st.markdown("</div>", unsafe_allow_html=True)
```

- [x] Launch dev server and verify:
```bash
streamlit run src/app.py
```
Expected: Report card has a light gray background with rounded corners; repo name is a clickable link; metrics show emoji icons; all three sections (Summary, Tech Stack, AI Insights) are clearly delineated.

- [x] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [x] Commit:
```bash
git add src/app.py
git commit -m "feat: add styled report card layout with custom CSS and emoji section headers"
```

---

## Step 4: Final test suite and acceptance verification

**What:** Run the complete test suite, fix any failures, and manually verify all acceptance criteria from the PRD are met end-to-end.
**Files:**
- No new files — this is a verification step

- [x] Run full test suite:
```bash
pipenv run pytest tests/ -v --tb=short
```
Expected: All tests pass with no failures

- [x] Run lint on entire codebase:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [x] Manual acceptance test — launch dev server:
```bash
streamlit run src/app.py
```

Verify each criterion:
  1. Paste `https://github.com/psf/requests` → full report appears in under 15 seconds
  2. Summary section shows 3-5 sentences describing the project
  3. Tech Stack shows language percentages
  4. AI Insights shows 2-4 bullet points
  5. Paste `https://gitlab.com/foo/bar` → clear "Invalid GitHub URL" error (does not crash)
  6. Paste `https://github.com/this-user-xyz-does-not-exist/norepo` → "Repository not found / private" message (does not crash)
  7. Clear the input and click Analyze → "Please enter a URL" error (does not crash)
  8. All three features render correctly

- [x] Commit:
```bash
git add .
git commit -m "test: verify full acceptance criteria pass across all three phases"
```

---

## Acceptance Criteria Checklist

- [ ] User can paste any valid public GitHub repo URL and receive a complete report in under 15 seconds
- [ ] All 3 features (summary, tech stack, insights) render correctly on the demo
- [ ] App handles invalid URLs gracefully without crashing
- [ ] App handles missing READMEs gracefully without crashing
- [ ] App shows a clear error for private or non-existent repos
- [ ] App shows a clear error when GitHub API rate limit is exceeded
- [ ] Analyze button is disabled while a request is in progress (no duplicate submissions)
- [ ] Report card is styled with a card background and clear section headers
- [ ] Repo name in the report card links to the original GitHub page
- [ ] AI insights include a disclaimer that they may not be fully accurate
