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
