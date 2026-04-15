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
