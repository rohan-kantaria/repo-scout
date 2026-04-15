---
name: Testing Style Preferences
description: How tests should be written for this project
type: user
---

## Framework
pytest

## Test Command
```bash
pytest tests/ -v --tb=short
```

## File Naming
- Test files: `tests/test_<module_name>.py`
- Test functions: `test_<what_it_does>_<condition>` (e.g., `test_fetch_readme_returns_content_for_valid_repo`)

## TDD Rules
1. Write the test FIRST — run it to confirm it fails before implementing
2. Write the MINIMUM implementation to make the test pass
3. Only refactor after tests are green
4. Never modify a test to make it pass — fix the implementation instead
5. Every new behavior needs a test; every bug fix needs a regression test

## What to Test
- Happy path: the expected successful case
- One failure case: what happens when input is wrong or missing
- Boundary: edge values (empty string, None, invalid URL format)

## What NOT to Test
- Private implementation details (internals that could change)
- GitHub API or Groq SDK behavior (third-party)
- Streamlit rendering logic

## Fixture Patterns
Use pytest fixtures for shared setup (e.g., mock GitHub API responses, mock Groq client).
Prefer `monkeypatch` or `unittest.mock.patch` to mock external API calls — never make real API calls in tests.
