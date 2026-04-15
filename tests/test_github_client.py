from unittest.mock import MagicMock, patch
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
