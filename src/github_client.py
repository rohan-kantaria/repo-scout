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
    return {lang: int(count) for lang, count in r.get_languages().items()}
