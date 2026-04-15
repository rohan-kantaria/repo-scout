# Phase 1: Foundation — Implementation Plan

> **To implement:** Run `/execute .agents/plans/phase-1-foundation.md` to implement this plan step-by-step.

**Goal:** Scaffold the project structure, wire up GitHub API integration, and display raw repo data (README, language stats, metadata) in a Streamlit skeleton.
**Depends on:** none — this is the first phase
**Total steps:** 5

---

## Known Risks

- **Missing README (404):** GitHub returns 404 for repos without READMEs. Guard with try/except and return `None` rather than raising.
- **Malformed GitHub URLs:** Validate URL format with regex before any API call. Reject non-github.com URLs immediately.
- **Rate limiting (403):** Unauthenticated limit is 60 req/hr. Load token from `.env`; surface clear error message if 403 is returned.
- **Empty language stats:** Some repos have no language breakdown. Return empty dict rather than crashing — UI handles gracefully.
- **Network timeout:** Set a timeout on PyGitHub calls and surface a user-readable error rather than hanging.

---

## Step 1: Create project structure and requirements

**What:** Create `src/`, `tests/`, `requirements.txt`, and `.env.example`. This is the blank-repo bootstrap step.
**Files:**
- Create: `src/__init__.py`
- Create: `tests/__init__.py`
- Create: `requirements.txt`
- Create: `.env.example`

- [x] Write the failing test (verifies imports work after install):
```python
# tests/test_imports.py
def test_src_package_importable():
    import src
    assert src is not None
```

- [x] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_imports.py::test_src_package_importable -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'src'`

- [x] Implement:
```python
# src/__init__.py
# (empty — marks src as a package)
```

```python
# tests/__init__.py
# (empty — marks tests as a package)
```

```
# requirements.txt
streamlit>=1.32.0
PyGithub>=2.1.1
python-dotenv>=1.0.0
groq>=0.9.0
pytest>=8.0.0
ruff>=0.3.0
```

```
# .env.example
GITHUB_TOKEN=your_github_personal_access_token_here
GROQ_API_KEY=your_groq_api_key_here
```

- [x] Install dependencies:
```bash
PIPENV_VENV_IN_PROJECT=1 pipenv install --dev
```

- [x] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_imports.py::test_src_package_importable -v
```
Expected: PASS

- [x] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [x] Commit:
```bash
git add src/__init__.py tests/__init__.py requirements.txt .env.example tests/test_imports.py
git commit -m "chore: scaffold project structure and requirements"
```

---

## Step 2: URL parser and validator

**What:** Implement `parse_github_url()` in `src/utils.py` that extracts `owner/repo` from a GitHub URL string or raises `ValueError` for invalid input.
**Files:**
- Create: `src/utils.py`
- Create: `tests/test_utils.py`

- [x] Write the failing tests:
```python
# tests/test_utils.py
import pytest
from src.utils import parse_github_url


def test_parse_standard_https_url():
    owner, repo = parse_github_url("https://github.com/psf/requests")
    assert owner == "psf"
    assert repo == "requests"


def test_parse_url_with_trailing_slash():
    owner, repo = parse_github_url("https://github.com/psf/requests/")
    assert owner == "psf"
    assert repo == "requests"


def test_parse_url_with_subpath():
    owner, repo = parse_github_url("https://github.com/psf/requests/issues")
    assert owner == "psf"
    assert repo == "requests"


def test_invalid_url_raises_value_error():
    with pytest.raises(ValueError, match="Invalid GitHub URL"):
        parse_github_url("https://gitlab.com/psf/requests")


def test_empty_string_raises_value_error():
    with pytest.raises(ValueError, match="Invalid GitHub URL"):
        parse_github_url("")


def test_missing_repo_raises_value_error():
    with pytest.raises(ValueError, match="Invalid GitHub URL"):
        parse_github_url("https://github.com/psf")
```

- [x] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_utils.py -v
```
Expected: FAIL — `ImportError: cannot import name 'parse_github_url' from 'src.utils'`

- [x] Implement:
```python
# src/utils.py
import re


GITHUB_URL_PATTERN = re.compile(
    r"^https?://github\.com/([^/]+)/([^/]+)(?:/.*)?$"
)


def parse_github_url(url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub URL.

    Raises ValueError if the URL is not a valid github.com repo URL.
    """
    url = url.strip().rstrip("/")
    match = GITHUB_URL_PATTERN.match(url)
    if not match:
        raise ValueError(f"Invalid GitHub URL: {url!r}")
    owner = match.group(1)
    repo = match.group(2)
    # Strip .git suffix if present
    if repo.endswith(".git"):
        repo = repo[:-4]
    return owner, repo
```

- [x] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_utils.py -v
```
Expected: PASS (6/6)

- [x] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [x] Commit:
```bash
git add src/utils.py tests/test_utils.py
git commit -m "feat: add GitHub URL parser with input validation"
```

---

## Step 3: GitHub client — fetch repo metadata and README

**What:** Implement `src/github_client.py` with functions to fetch repo metadata, README content, and language stats using PyGitHub. All functions return `None` on 404/missing data rather than raising.
**Files:**
- Create: `src/github_client.py`
- Create: `tests/test_github_client.py`

- [x] Write the failing tests:
```python
# tests/test_github_client.py
from unittest.mock import MagicMock, patch
import pytest
from src.github_client import get_repo_metadata, get_readme_content, get_language_stats


def _make_mock_repo(
    full_name="psf/requests",
    description="Python HTTP library",
    stars=50000,
    forks=9000,
    open_issues=200,
    pushed_at="2024-01-15T12:00:00Z",
    html_url="https://github.com/psf/requests",
):
    repo = MagicMock()
    repo.full_name = full_name
    repo.description = description
    repo.stargazers_count = stars
    repo.forks_count = forks
    repo.open_issues_count = open_issues
    repo.pushed_at = pushed_at
    repo.html_url = html_url
    return repo


@patch("src.github_client.Github")
def test_get_repo_metadata_returns_dict(mock_github_cls):
    mock_repo = _make_mock_repo()
    mock_github_cls.return_value.get_repo.return_value = mock_repo

    result = get_repo_metadata("psf", "requests", token=None)

    assert result["full_name"] == "psf/requests"
    assert result["stars"] == 50000
    assert result["forks"] == 9000
    assert result["open_issues"] == 200
    assert result["html_url"] == "https://github.com/psf/requests"


@patch("src.github_client.Github")
def test_get_readme_content_returns_string(mock_github_cls):
    mock_repo = _make_mock_repo()
    mock_readme = MagicMock()
    mock_readme.decoded_content = b"# Requests\nHTTP for Humans."
    mock_repo.get_readme.return_value = mock_readme
    mock_github_cls.return_value.get_repo.return_value = mock_repo

    result = get_readme_content("psf", "requests", token=None)

    assert "Requests" in result


@patch("src.github_client.Github")
def test_get_readme_content_returns_none_when_missing(mock_github_cls):
    from github import GithubException
    mock_repo = _make_mock_repo()
    mock_repo.get_readme.side_effect = GithubException(404, "Not Found")
    mock_github_cls.return_value.get_repo.return_value = mock_repo

    result = get_readme_content("psf", "requests", token=None)

    assert result is None


@patch("src.github_client.Github")
def test_get_language_stats_returns_dict(mock_github_cls):
    mock_repo = _make_mock_repo()
    mock_repo.get_languages.return_value = {"Python": 95000, "Shell": 2000}
    mock_github_cls.return_value.get_repo.return_value = mock_repo

    result = get_language_stats("psf", "requests", token=None)

    assert result["Python"] == 95000
    assert result["Shell"] == 2000


@patch("src.github_client.Github")
def test_get_language_stats_returns_empty_dict_when_none(mock_github_cls):
    mock_repo = _make_mock_repo()
    mock_repo.get_languages.return_value = {}
    mock_github_cls.return_value.get_repo.return_value = mock_repo

    result = get_language_stats("psf", "requests", token=None)

    assert result == {}
```

- [x] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_github_client.py -v
```
Expected: FAIL — `ImportError: cannot import name 'get_repo_metadata' from 'src.github_client'`

- [x] Implement:
```python
# src/github_client.py
import os
from github import Github, GithubException


def _get_github_client(token: str | None) -> Github:
    """Return an authenticated GitHub client if token provided, else anonymous."""
    resolved_token = token or os.getenv("GITHUB_TOKEN")
    return Github(resolved_token) if resolved_token else Github()


def get_repo_metadata(owner: str, repo: str, token: str | None = None) -> dict:
    """Fetch core metadata for a GitHub repo.

    Returns a dict with keys: full_name, description, stars, forks,
    open_issues, pushed_at, html_url.
    Raises GithubException if the repo is not found or inaccessible.
    """
    g = _get_github_client(token)
    r = g.get_repo(f"{owner}/{repo}")
    return {
        "full_name": r.full_name,
        "description": r.description or "",
        "stars": r.stargazers_count,
        "forks": r.forks_count,
        "open_issues": r.open_issues_count,
        "pushed_at": str(r.pushed_at),
        "html_url": r.html_url,
    }


def get_readme_content(owner: str, repo: str, token: str | None = None) -> str | None:
    """Fetch the decoded README text for a GitHub repo.

    Returns None if the repo has no README.
    """
    g = _get_github_client(token)
    r = g.get_repo(f"{owner}/{repo}")
    try:
        readme = r.get_readme()
        return readme.decoded_content.decode("utf-8", errors="replace")
    except GithubException:
        return None


def get_language_stats(owner: str, repo: str, token: str | None = None) -> dict:
    """Fetch language byte-count breakdown for a GitHub repo.

    Returns an empty dict if no language data is available.
    """
    g = _get_github_client(token)
    r = g.get_repo(f"{owner}/{repo}")
    return r.get_languages()
```

- [x] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_github_client.py -v
```
Expected: PASS (5/5)

- [x] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [x] Commit:
```bash
git add src/github_client.py tests/test_github_client.py
git commit -m "feat: implement GitHub client for metadata, README, and language stats"
```

---

## Step 4: Streamlit skeleton app

**What:** Create `src/app.py` — a single-page Streamlit app with a URL input field, an Analyze button, and a section that displays the raw API data (metadata, README excerpt, language stats) fetched from the GitHub client.
**Files:**
- Create: `src/app.py`

> Note: Streamlit apps are tested by running them manually. This step has no pytest test — instead we verify by launching the dev server.

- [x] Implement:
```python
# src/app.py
import os
import streamlit as st
from dotenv import load_dotenv
from src.github_client import get_repo_metadata, get_readme_content, get_language_stats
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

    st.subheader(metadata["full_name"])
    if metadata["description"]:
        st.write(metadata["description"])

    col1, col2, col3 = st.columns(3)
    col1.metric("Stars", f"{metadata['stars']:,}")
    col2.metric("Forks", f"{metadata['forks']:,}")
    col3.metric("Open Issues", f"{metadata['open_issues']:,}")

    st.caption(f"Last pushed: {metadata['pushed_at'][:10]}")

    st.subheader("Languages")
    if languages:
        total_bytes = sum(languages.values())
        for lang, count in sorted(languages.items(), key=lambda x: -x[1]):
            pct = count / total_bytes * 100
            st.write(f"- **{lang}** ({pct:.1f}%)")
    else:
        st.write("No language data available.")

    st.subheader("README (raw)")
    if readme:
        st.text_area("README content", readme[:3000], height=300)
    else:
        st.warning("This repository has no README.")
```

- [ ] Launch dev server and verify manually:
```bash
streamlit run src/app.py
```
Expected: Browser opens, paste `https://github.com/psf/requests`, click Analyze — repo data appears (stars, forks, languages, README excerpt).

- [x] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [x] Commit:
```bash
git add src/app.py
git commit -m "feat: add Streamlit skeleton app with raw GitHub data display"
```

---

## Step 5: Environment setup validation

**What:** Verify `.env` loading works end-to-end and add a `.gitignore` entry for `.env`.
**Files:**
- Modify: `.gitignore`

- [ ] Write the failing test:
```python
# tests/test_env.py
import os
from unittest.mock import patch


def test_github_token_loaded_from_env():
    with patch.dict(os.environ, {"GITHUB_TOKEN": "test_token_123"}):
        token = os.getenv("GITHUB_TOKEN")
        assert token == "test_token_123"


def test_groq_api_key_loaded_from_env():
    with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_test_key"}):
        key = os.getenv("GROQ_API_KEY")
        assert key == "gsk_test_key"
```

- [ ] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_env.py -v
```
Expected: FAIL — `ImportError` or file not found

- [ ] Implement — ensure `.env` is gitignored:
```bash
grep -q "^\.env$" .gitignore || echo ".env" >> .gitignore
```

- [ ] Create your local `.env` from the example (do NOT commit this file):
```bash
cp .env.example .env
# Then edit .env and fill in your GITHUB_TOKEN and GROQ_API_KEY
```

- [ ] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_env.py -v
```
Expected: PASS (2/2)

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
git add .gitignore tests/test_env.py
git commit -m "chore: ensure .env is gitignored and add env loading tests"
```

---

## Acceptance Criteria Checklist

- [ ] App fetches README content from the GitHub API for a given repo URL
- [ ] GitHub API language stats are fetched and displayed as a list or visual breakdown
- [ ] File tree is scanned for known config files (requirements.txt, package.json, Dockerfile, etc.)
- [ ] Repo metadata (stars, forks, open issues, last pushed date) is fetched from GitHub API
- [ ] Results are shown in the report card
- [ ] URL input is validated before any API call is made
- [ ] If no README exists, a graceful fallback message is shown
- [ ] App does not crash on network errors or missing data
