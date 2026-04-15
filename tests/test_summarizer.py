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
