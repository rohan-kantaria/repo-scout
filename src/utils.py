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
