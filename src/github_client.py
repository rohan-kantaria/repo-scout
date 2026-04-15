import os
from github import Github, GithubException


def _get_github_client(token: str | None) -> Github:
    """Return an authenticated GitHub client if token provided, else anonymous."""
    resolved_token = token or os.getenv("GITHUB_TOKEN")
    return Github(resolved_token) if resolved_token else Github()


def fetch_repo_data(owner: str, repo: str, token: str | None = None) -> dict:
    """Fetch metadata, README, and language stats in one repo lookup.

    Makes a single get_repo() call and reuses the repo object, reducing
    API calls from 6 to 3. Returns a dict with keys:
        metadata, readme (str | None), languages (dict[str, int])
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

    return {"metadata": metadata, "readme": readme, "languages": languages}


def get_repo_metadata(owner: str, repo: str, token: str | None = None) -> dict:
    """Fetch core metadata for a GitHub repo."""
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
    raw = r.get_languages()
    return {lang: int(count) for lang, count in raw.items() if isinstance(count, int)}
