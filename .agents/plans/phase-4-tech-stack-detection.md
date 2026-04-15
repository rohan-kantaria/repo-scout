# Phase 4: Tech Stack Detection — Implementation Plan

> **To implement:** Run `/execute .agents/plans/phase-4-tech-stack-detection.md` to implement this plan step-by-step.

**Goal:** Complete PRD Feature 2 by scanning a repo's file tree for known config files and mapping them to framework/tool names, then displaying detected tools alongside existing language stats in the report card.
**Depends on:** Phase 3 — UI Polish (fetch_repo_data, error_handler, and styled report card must exist)
**Total steps:** 4

---

## Known Risks

- **Rate limit explosion from recursive directory traversal:** `get_contents()` on large repos triggers one API call per directory, easily exhausting 60 unauthenticated requests/hour. **Mitigation:** Use `get_git_tree(sha, recursive=True)` — fetches the entire file tree in a single API call. GitHub truncates the response at ~100KB (roughly 10,000 files); add a truncation guard.
- **Monorepos / massive repos with thousands of config files:** A repo with hundreds of `package.json` files (one per service) would produce noisy, useless output. **Mitigation:** Scan only files at root depth (no `/` in the path) and one level deep (`services/*/package.json`); exclude paths containing `node_modules`, `dist`, `.git`, `vendor`.
- **Empty repos or no recognized config files:** Must return an empty list gracefully — not None — so callers don't need to guard against None. **Mitigation:** Always return `list[str]`, return `[]` when nothing is found.
- **GithubException from get_git_tree:** If the repo has no commits (freshly created empty repo), `get_git_tree` raises. **Mitigation:** Catch `GithubException` and return `[]` — non-fatal, same as no config files found.
- **Ordering dependency:** Config file scan must run after `fetch_repo_data()` returns the repo's default branch SHA. **Mitigation:** Accept the already-fetched `repo` object (or owner/repo strings) and fetch the tree independently; do not modify `fetch_repo_data()` internals.

---

## Step 1: Config file scanner

**What:** Implement `scan_config_files(owner, repo, token)` in `src/github_client.py`. Uses `get_git_tree()` to fetch the full file tree in one API call, filters for known config filenames at root or shallow depth, and returns a sorted list of unique tool/framework name strings.
**Files:**
- Modify: `src/github_client.py`
- Create: `tests/test_config_scanner.py`

- [ ] Write the failing tests:
```python
# tests/test_config_scanner.py
from unittest.mock import MagicMock, patch
from src.github_client import scan_config_files


def _make_tree_element(path: str) -> MagicMock:
    el = MagicMock()
    el.path = path
    return el


def _make_mock_tree(paths: list[str]) -> MagicMock:
    tree = MagicMock()
    tree.tree = [_make_tree_element(p) for p in paths]
    tree.truncated = False
    return tree


def _make_mock_repo(tree_paths: list[str]) -> MagicMock:
    repo = MagicMock()
    commit = MagicMock()
    commit.commit.tree.sha = "abc123"
    repo.get_commits.return_value = [commit]
    repo.get_git_tree.return_value = _make_mock_tree(tree_paths)
    return repo


def test_detects_dockerfile():
    with patch("src.github_client._get_github_client") as mock_client:
        mock_client.return_value.get_repo.return_value = _make_mock_repo(["Dockerfile", "README.md"])
        result = scan_config_files("owner", "repo")
    assert "Docker" in result


def test_detects_package_json():
    with patch("src.github_client._get_github_client") as mock_client:
        mock_client.return_value.get_repo.return_value = _make_mock_repo(["package.json", "src/index.js"])
        result = scan_config_files("owner", "repo")
    assert "Node.js / npm" in result


def test_detects_requirements_txt():
    with patch("src.github_client._get_github_client") as mock_client:
        mock_client.return_value.get_repo.return_value = _make_mock_repo(["requirements.txt", "app.py"])
        result = scan_config_files("owner", "repo")
    assert "Python / pip" in result


def test_returns_empty_list_when_no_known_files():
    with patch("src.github_client._get_github_client") as mock_client:
        mock_client.return_value.get_repo.return_value = _make_mock_repo(["README.md", "LICENSE"])
        result = scan_config_files("owner", "repo")
    assert result == []


def test_excludes_node_modules():
    with patch("src.github_client._get_github_client") as mock_client:
        mock_client.return_value.get_repo.return_value = _make_mock_repo(
            ["node_modules/lodash/package.json", "package.json"]
        )
        result = scan_config_files("owner", "repo")
    # Should detect Node.js once (from root package.json), not twice
    assert result.count("Node.js / npm") == 1


def test_returns_empty_list_on_github_exception():
    from github import GithubException
    with patch("src.github_client._get_github_client") as mock_client:
        mock_client.return_value.get_repo.side_effect = GithubException(404, "not found", None)
        result = scan_config_files("owner", "repo")
    assert result == []
```

- [ ] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_config_scanner.py -v
```
Expected: FAIL — `ImportError: cannot import name 'scan_config_files' from 'src.github_client'`

- [ ] Implement — add to the bottom of `src/github_client.py`:
```python
# Config file → tool/framework display name mapping
_CONFIG_FILE_MAP: dict[str, str] = {
    "requirements.txt": "Python / pip",
    "pyproject.toml": "Python / pyproject",
    "Pipfile": "Python / pipenv",
    "setup.py": "Python / setuptools",
    "package.json": "Node.js / npm",
    "yarn.lock": "Node.js / yarn",
    "pnpm-lock.yaml": "Node.js / pnpm",
    "Dockerfile": "Docker",
    "docker-compose.yml": "Docker Compose",
    "docker-compose.yaml": "Docker Compose",
    ".github/workflows": "GitHub Actions",
    "go.mod": "Go modules",
    "Cargo.toml": "Rust / Cargo",
    "pom.xml": "Java / Maven",
    "build.gradle": "Java / Gradle",
    "build.gradle.kts": "Java / Gradle (Kotlin DSL)",
    "Gemfile": "Ruby / Bundler",
    "composer.json": "PHP / Composer",
    "mix.exs": "Elixir / Mix",
    "pubspec.yaml": "Dart / Flutter",
    "CMakeLists.txt": "C/C++ / CMake",
}

_EXCLUDED_PATH_SEGMENTS = {"node_modules", "dist", ".git", "vendor", "__pycache__"}


def scan_config_files(owner: str, repo: str, token: str | None = None) -> list[str]:
    """Scan a repo's file tree for known config files and return detected tool names.

    Uses get_git_tree(recursive=True) for a single-call full tree fetch.
    Returns an empty list if the repo is empty, inaccessible, or has no
    recognized config files. Never raises — all exceptions return [].
    """
    try:
        g = _get_github_client(token)
        r = g.get_repo(f"{owner}/{repo}")
        commits = r.get_commits()
        sha = commits[0].commit.tree.sha
        tree = r.get_git_tree(sha, recursive=True)

        detected: set[str] = set()
        for element in tree.tree:
            path: str = element.path
            # Skip paths containing excluded segments
            parts = path.split("/")
            if any(seg in _EXCLUDED_PATH_SEGMENTS for seg in parts):
                continue
            # Match on filename (last path component)
            filename = parts[-1]
            if filename in _CONFIG_FILE_MAP:
                detected.add(_CONFIG_FILE_MAP[filename])
            # Match on partial path (e.g. ".github/workflows")
            for pattern, name in _CONFIG_FILE_MAP.items():
                if "/" in pattern and path.startswith(pattern):
                    detected.add(name)

        return sorted(detected)
    except Exception:
        return []
```

- [ ] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_config_scanner.py -v
```
Expected: PASS (6/6)

- [ ] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [ ] Commit:
```bash
git add src/github_client.py tests/test_config_scanner.py
git commit -m "feat: add config file scanner with single-call git tree fetch"
```

---

## Step 2: Wire config scan into fetch_repo_data

**What:** Add a `"frameworks"` key to the dict returned by `fetch_repo_data()`, populated by calling `scan_config_files()` on the already-fetched repo object. This keeps the single-session API pattern intact.
**Files:**
- Modify: `src/github_client.py`
- Modify: `tests/test_github_client.py`

- [ ] Write the failing test:
```python
# Add to tests/test_github_client.py

def test_fetch_repo_data_includes_frameworks_key():
    """fetch_repo_data must return a 'frameworks' key with a list."""
    mock_repo = MagicMock()
    mock_repo.full_name = "psf/requests"
    mock_repo.description = "Python HTTP for Humans."
    mock_repo.stargazers_count = 50000
    mock_repo.forks_count = 9000
    mock_repo.open_issues_count = 200
    mock_repo.pushed_at = "2024-01-15"
    mock_repo.html_url = "https://github.com/psf/requests"
    mock_readme = MagicMock()
    mock_readme.decoded_content = b"# Requests"
    mock_repo.get_readme.return_value = mock_readme
    mock_repo.get_languages.return_value = {"Python": 1000}
    # Simulate git tree for scan_config_files
    commit = MagicMock()
    commit.commit.tree.sha = "abc123"
    mock_repo.get_commits.return_value = [commit]
    tree = MagicMock()
    tree.tree = []
    mock_repo.get_git_tree.return_value = tree

    with patch("src.github_client._get_github_client") as mock_client:
        mock_client.return_value.get_repo.return_value = mock_repo
        data = fetch_repo_data("psf", "requests")

    assert "frameworks" in data
    assert isinstance(data["frameworks"], list)
```

- [ ] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_github_client.py::test_fetch_repo_data_includes_frameworks_key -v
```
Expected: FAIL — `AssertionError: assert 'frameworks' in {...}`

- [ ] Implement — update `fetch_repo_data()` in `src/github_client.py` to call `scan_config_files` after building metadata:
```python
def fetch_repo_data(owner: str, repo: str, token: str | None = None) -> dict:
    """Fetch metadata, README, language stats, and detected frameworks in one repo lookup.

    Makes a single get_repo() call and reuses the repo object. Returns a dict with keys:
        metadata, readme (str | None), languages (dict[str, int]), frameworks (list[str])
    Raises GithubException if the repo is not found or inaccessible.
    """
    g = _get_github_client(token)
    r = g.get_repo(f"{owner}/{repo}")

    metadata = {
        "full_name": r.full_name,
        "description": r.description or "",
        "stars": r.stargazers_count,
        "forks": r.forks_count,
        "open_issues": r.open_issues_count,
        "pushed_at": str(r.pushed_at),
        "html_url": r.html_url,
    }

    try:
        readme_file = r.get_readme()
        readme = readme_file.decoded_content.decode("utf-8", errors="replace")
    except GithubException:
        readme = None

    raw_langs = r.get_languages()
    languages = {
        lang: int(count)
        for lang, count in raw_langs.items()
        if isinstance(count, int)
    }

    frameworks = scan_config_files(owner, repo, token=token)

    return {"metadata": metadata, "readme": readme, "languages": languages, "frameworks": frameworks}
```

- [ ] Run test — confirm it passes:
```bash
pipenv run pytest tests/test_github_client.py -v
```
Expected: All github_client tests pass

- [ ] Run lint:
```bash
pipenv run ruff check . --fix
```
Expected: no errors

- [ ] Commit:
```bash
git add src/github_client.py tests/test_github_client.py
git commit -m "feat: wire config file scan into fetch_repo_data as frameworks key"
```

---

## Step 3: Display detected frameworks in the report card

**What:** Update `src/app.py` to read the `frameworks` list from `fetch_repo_data()` output and render it inside the Tech Stack section of the report card, grouped below the language breakdown.
**Files:**
- Modify: `src/app.py`

> Note: Streamlit UI changes are validated by running the dev server manually.

- [ ] Implement — replace the Tech Stack section in `src/app.py` (inside the `with st.container()` block) with:
```python
        # Tech Stack
        st.markdown("**🛠 Tech Stack**")
        if languages:
            total_bytes = sum(languages.values())
            for lang, count in sorted(languages.items(), key=lambda x: -x[1]):
                pct = count / total_bytes * 100
                st.write(f"- **{lang}** ({pct:.1f}%)")
        else:
            st.warning("No language breakdown available.")

        if frameworks:
            st.markdown("**Detected tools & frameworks:**")
            for tool in frameworks:
                st.write(f"  - {tool}")
        elif not languages:
            pass  # already showed warning above
        else:
            st.caption("No configuration files detected.")
```

- [ ] Launch dev server and verify:
```bash
streamlit run src/app.py
```
Expected:
  - `https://github.com/psf/requests` → Tech Stack shows Python language %, then "Detected tools & frameworks: Python / pip, Python / pyproject" (or similar based on repo contents)
  - `https://github.com/vercel/next.js` → shows JavaScript/TypeScript %, then "Node.js / npm" under frameworks
  - `https://github.com/docker/compose` → shows "Docker Compose" in frameworks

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
git commit -m "feat: display detected frameworks in Tech Stack section of report card"
```

---

## Step 4: Update insights prompt with framework context

**What:** Update `src/insights.py` to include the detected frameworks list in the LLM prompt context, so insights can reference the actual tools in use (e.g., "Uses Docker for containerization").
**Files:**
- Modify: `src/insights.py`
- Modify: `tests/test_insights.py`

- [ ] Write the failing test:
```python
# Add to tests/test_insights.py

def test_generate_insights_accepts_frameworks_list():
    """generate_insights must accept an optional frameworks parameter."""
    fake_response = "- Well-maintained project\n- Uses Docker for containerization"
    with patch("src.insights.chat", return_value=fake_response):
        result = generate_insights(
            SAMPLE_METADATA,
            SAMPLE_README,
            frameworks=["Docker", "Python / pip"],
        )
    assert isinstance(result, list)
    assert len(result) >= 1


def test_generate_insights_works_without_frameworks():
    """frameworks parameter should be optional — existing call signature must still work."""
    fake_response = "- Active community\n- Good documentation"
    with patch("src.insights.chat", return_value=fake_response):
        result = generate_insights(SAMPLE_METADATA, SAMPLE_README)
    assert isinstance(result, list)
```

- [ ] Run test — confirm it fails:
```bash
pipenv run pytest tests/test_insights.py::test_generate_insights_accepts_frameworks_list tests/test_insights.py::test_generate_insights_works_without_frameworks -v
```
Expected: FAIL — `TypeError: generate_insights() got an unexpected keyword argument 'frameworks'`

- [ ] Implement — update `src/insights.py`:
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
Detected tools & frameworks: {frameworks}

README excerpt:
{readme_excerpt}

Respond with 2-4 bullet points starting with '- '. Be specific and grounded in the data above.
"""


def generate_insights(
    metadata: dict,
    readme: str | None,
    frameworks: list[str] | None = None,
) -> list[str]:
    """Generate 2-4 qualitative insight bullets about a GitHub repo.

    Returns a list of insight strings (without the leading '- ').
    """
    readme_excerpt = (readme or "")[:MAX_README_CHARS]
    frameworks_str = ", ".join(frameworks) if frameworks else "None detected"

    user_message = INSIGHTS_TEMPLATE.format(
        full_name=metadata["full_name"],
        description=metadata.get("description") or "No description provided.",
        stars=metadata["stars"],
        forks=metadata["forks"],
        open_issues=metadata["open_issues"],
        pushed_at=str(metadata["pushed_at"])[:10],
        frameworks=frameworks_str,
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
Expected: All insights tests pass (5/5)

- [ ] Update `src/app.py` to pass frameworks to generate_insights — replace the AI generation spinner block:
```python
    with st.spinner("Generating AI summary and insights (this may take a few seconds)..."):
        try:
            summary = summarize_readme(readme)
            insights = generate_insights(metadata, readme, frameworks=frameworks)
        except EnvironmentError as exc:
            st.session_state.analyzing = False
            st.error(str(exc))
            st.stop()
        except Exception as exc:
            st.session_state.analyzing = False
            st.error(f"AI generation error: {exc}")
            st.stop()
```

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
git add src/insights.py tests/test_insights.py src/app.py
git commit -m "feat: include detected frameworks in AI insights prompt context"
```

---

## Acceptance Criteria Checklist

- [ ] File tree is scanned for known config files (requirements.txt, package.json, Dockerfile, go.mod, Cargo.toml, pyproject.toml, etc.)
- [ ] Detected tools/frameworks are listed alongside languages in the Tech Stack section of the report card
- [ ] Config file scan uses a single API call (get_git_tree recursive) — no per-directory traversal
- [ ] paths inside node_modules, dist, vendor, and .git are excluded from detection
- [ ] If no config files are detected, a "None detected" caption is shown rather than a blank section
- [ ] If git tree fetch fails (empty repo, API error), scan returns [] gracefully without crashing the app
- [ ] Detected frameworks are passed as context to the AI insights prompt
- [ ] All existing tests continue to pass
